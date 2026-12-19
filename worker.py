"""Standalone lightweight background worker process for FF Nexus.

Use this process on platforms supporting dedicated background workers (VPS, Docker,
Railway, Render paid worker, Fly.io, Heroku worker dyno) when offloading long-running
simulations from Streamlit Community Cloud.
"""

from __future__ import annotations

import asyncio
import json
import signal
import sys
from datetime import datetime, timezone

from sqlalchemy import select

from config import CONFIG, validate_config
from backend.core.cache import cache_store
from backend.core.logging import logger
from backend.database.base import close_db, get_session_factory, init_db
from backend.database.models import BackgroundTaskRecord
from backend.database.seed import seed_database
from backend.simulator.engine import execute_simulation_cycle


async def process_pending_tasks(stop_event: asyncio.Event) -> None:
    """Poll for pending queued worker tasks with duplicate-claim prevention and graceful shutdown."""
    factory = get_session_factory()
    while not stop_event.is_set():
        try:
            async with factory() as session:
                res = await session.execute(
                    select(BackgroundTaskRecord)
                    .where(
                        BackgroundTaskRecord.status == "pending",
                        BackgroundTaskRecord.task_type == "match_simulation",
                    )
                    .order_by(BackgroundTaskRecord.created_at.asc())
                    .limit(CONFIG.MAX_CONCURRENT_WORKERS)
                )
                pending = res.scalars().all()
                for task in pending:
                    if stop_event.is_set():
                        break
                    # Claim atomically in DB so duplicate workers do not double-run
                    task.status = "running"
                    task.started_at = datetime.now(timezone.utc)
                    await session.commit()

                    meta = json.loads(task.metadata_json or "{}")
                    squad_id = int(meta.get("squad_id", 1))
                    cycles = int(meta.get("cycles_target", 1))
                    duration = float(meta.get("match_duration_sec", CONFIG.SIM_DEFAULT_MATCH_DURATION_SEC))

                    try:
                        for c in range(1, cycles + 1):
                            if stop_event.is_set():
                                break
                            # Refresh task status to honor pause/cancel requests
                            await session.refresh(task)
                            if task.status in ("cancelled", "paused"):
                                break
                            await execute_simulation_cycle(
                                session,
                                squad_id=squad_id,
                                cycle_number=c,
                                cycles_target=cycles,
                                match_duration_sec=duration,
                            )
                            task.progress_pct = round((c / max(1, cycles)) * 100.0, 1)
                            await session.commit()
                        if task.status == "running":
                            task.status = "completed"
                            task.progress_pct = 100.0
                            task.finished_at = datetime.now(timezone.utc)
                            await session.commit()
                    except Exception as exc:
                        task.status = "failed"
                        task.error_message = str(exc)
                        task.finished_at = datetime.now(timezone.utc)
                        await session.commit()
        except Exception as exc:
            logger.error(f"Worker poll error: {exc}")

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=CONFIG.WORKER_POLL_INTERVAL_SEC)
        except asyncio.TimeoutError:
            pass


async def main() -> None:
    warnings = validate_config(CONFIG)
    for w in warnings:
        logger.warning(w)

    await init_db()
    factory = get_session_factory()
    async with factory() as session:
        await seed_database(session)
    await cache_store.init()

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            pass

    logger.info("FF Nexus standalone worker started (press Ctrl+C to stop)")
    try:
        await process_pending_tasks(stop_event)
    finally:
        await cache_store.close()
        await close_db()
        logger.info("FF Nexus standalone worker shut down cleanly")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
