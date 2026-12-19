"""Asyncio worker registry with cancellation, graceful shutdown, and auto-recovery."""

from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Dict, Optional

from sqlalchemy import select

from backend.core.logging import activity_buffer, logger
from backend.database.base import get_session_factory
from backend.database.models import BackgroundTaskRecord


class WorkerManager:
    """Manages background asyncio tasks and synchronizes status to database."""

    def __init__(self) -> None:
        self._tasks: Dict[str, asyncio.Task] = {}
        self._cancel_flags: Dict[str, asyncio.Event] = {}
        self._ws_broadcaster: Optional[Callable[[Dict[str, Any]], Awaitable[None]]] = None

    def set_broadcaster(self, fn: Callable[[Dict[str, Any]], Awaitable[None]]) -> None:
        self._ws_broadcaster = fn

    async def broadcast(self, event_type: str, payload: Dict[str, Any]) -> None:
        if self._ws_broadcaster is not None:
            try:
                await self._ws_broadcaster({"type": event_type, "payload": payload})
            except Exception:
                pass

    def get_cancel_event(self, task_id: str) -> asyncio.Event:
        if task_id not in self._cancel_flags:
            self._cancel_flags[task_id] = asyncio.Event()
        return self._cancel_flags[task_id]

    async def spawn(
        self,
        task_type: str,
        name: str,
        coro_factory: Callable[[str, asyncio.Event], Awaitable[None]],
        metadata: Optional[Dict[str, Any]] = None,
        max_retries: int = 1,
    ) -> str:
        """Register and launch a tracked background asyncio task with optional retry recovery."""
        task_id = uuid.uuid4().hex[:12]
        cancel_event = asyncio.Event()
        self._cancel_flags[task_id] = cancel_event

        factory = get_session_factory()
        async with factory() as session:
            session.add(
                BackgroundTaskRecord(
                    id=task_id,
                    task_type=task_type,
                    name=name,
                    status="running",
                    progress_pct=0.0,
                    metadata_json=json.dumps(metadata or {}),
                )
            )
            await session.commit()

        async def _runner() -> None:
            attempt = 0
            try:
                while attempt <= max_retries and not cancel_event.is_set():
                    try:
                        await coro_factory(task_id, cancel_event)
                        await self._finish_record(
                            task_id, "cancelled" if cancel_event.is_set() else "completed", 100.0
                        )
                        return
                    except asyncio.CancelledError:
                        await self._finish_record(task_id, "cancelled", 0.0)
                        raise
                    except Exception as exc:
                        attempt += 1
                        logger.error(f"Worker {task_id} attempt {attempt} failed: {exc}")
                        if attempt > max_retries:
                            await self._finish_record(task_id, "failed", 0.0, str(exc))
                            return
                        await asyncio.sleep(min(2.0 * attempt, 5.0))
            finally:
                self._tasks.pop(task_id, None)
                self._cancel_flags.pop(task_id, None)

        task = asyncio.create_task(_runner(), name=f"worker-{task_id}")
        self._tasks[task_id] = task
        activity_buffer.push("worker", "info", f"Started background task {name} ({task_id})")
        await self.broadcast("task_update", {"task_id": task_id, "status": "running", "name": name})
        return task_id

    async def update_progress(self, task_id: str, progress_pct: float, metadata: Optional[Dict[str, Any]] = None) -> None:
        factory = get_session_factory()
        async with factory() as session:
            row = await session.get(BackgroundTaskRecord, task_id)
            if row is not None:
                row.progress_pct = round(min(100.0, max(0.0, progress_pct)), 1)
                if metadata is not None:
                    row.metadata_json = json.dumps(metadata)
                await session.commit()
        await self.broadcast("task_update", {"task_id": task_id, "progress_pct": progress_pct})

    async def _finish_record(
        self, task_id: str, status: str, progress_pct: float, error_message: str = ""
    ) -> None:
        factory = get_session_factory()
        async with factory() as session:
            row = await session.get(BackgroundTaskRecord, task_id)
            if row is not None:
                row.status = status
                if progress_pct > 0:
                    row.progress_pct = progress_pct
                row.error_message = error_message
                row.finished_at = datetime.now(timezone.utc)
                await session.commit()
        await self.broadcast("task_update", {"task_id": task_id, "status": status})

    async def cancel_task(self, task_id: str) -> bool:
        ev = self._cancel_flags.get(task_id)
        if ev is not None:
            ev.set()
        task = self._tasks.get(task_id)
        if task is not None and not task.done():
            task.cancel()
            try:
                await asyncio.wait_for(task, timeout=2.0)
            except (asyncio.CancelledError, asyncio.TimeoutError, Exception):
                pass
            return True
        return False

    async def shutdown(self) -> None:
        """Gracefully cancel all active background tasks during server shutdown."""
        for ev in self._cancel_flags.values():
            ev.set()
        tasks = list(self._tasks.values())
        for t in tasks:
            if not t.done():
                t.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._tasks.clear()
        self._cancel_flags.clear()

    def active_count(self) -> int:
        return sum(1 for t in self._tasks.values() if not t.done())


worker_manager = WorkerManager()
