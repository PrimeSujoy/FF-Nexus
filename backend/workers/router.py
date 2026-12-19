"""Background task manager and system health REST endpoints."""

from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.cache import cache_store
from backend.core.metrics import collect_system_metrics
from backend.database.base import check_db_health, get_db
from backend.database.models import BackgroundTaskRecord
from backend.security.audit import record_audit
from backend.security.auth import get_current_user, require_roles
from backend.workers.manager import worker_manager

router = APIRouter(tags=["Tasks & System"])


@router.get("/tasks")
async def list_tasks(
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    rows = (
        await db.execute(
            select(BackgroundTaskRecord).order_by(BackgroundTaskRecord.created_at.desc()).limit(limit)
        )
    ).scalars().all()
    return {
        "active_workers": worker_manager.active_count(),
        "tasks": [
            {
                "id": r.id,
                "task_type": r.task_type,
                "name": r.name,
                "status": r.status,
                "progress_pct": r.progress_pct,
                "metadata": json.loads(r.metadata_json or "{}"),
                "error_message": r.error_message,
                "started_at": r.started_at.isoformat(),
                "finished_at": r.finished_at.isoformat() if r.finished_at else None,
            }
            for r in rows
        ],
    }


@router.post("/tasks/{task_id}/cancel")
async def cancel_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    row = await db.get(BackgroundTaskRecord, task_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")
    cancelled = await worker_manager.cancel_task(task_id)
    if not cancelled and row.status == "running":
        row.status = "cancelled"
    await record_audit(db, user["username"], "cancel_task", "background_task", task_id)
    await db.commit()
    return {"task_id": task_id, "cancelled": True}


@router.get("/system/health")
async def system_health(
    _: dict = Depends(get_current_user),
):
    db_ok, db_latency_ms = await check_db_health()
    metrics = collect_system_metrics()
    return {
        "status": "healthy" if db_ok else "degraded",
        "database_ok": db_ok,
        "database_latency_ms": db_latency_ms,
        "cache_mode": cache_store.mode,
        "active_workers": worker_manager.active_count(),
        "metrics": metrics,
    }
