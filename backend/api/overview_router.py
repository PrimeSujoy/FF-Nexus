"""Overview metrics, activity/audit logs, and platform settings endpoints."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.cache import cache_store
from backend.core.config import get_settings
from backend.core.logging import activity_buffer
from backend.core.metrics import collect_system_metrics
from backend.database.base import get_db
from backend.database.models import (
    ActivityLog,
    AuditLog,
    Guild,
    LikeSimulationRun,
    ManagedAccount,
    MatchSimulation,
    Player,
    Region,
    Squad,
    VirtualGuestAccount,
)
from backend.security.auth import get_current_user, require_roles
from backend.workers.manager import worker_manager

router = APIRouter(tags=["Overview & Logs"])


@router.get("/overview")
async def get_overview(
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    players_cnt = (await db.execute(select(func.count(Player.id)))).scalar_one()
    guilds_cnt = (await db.execute(select(func.count(Guild.id)))).scalar_one()
    accounts_cnt = (await db.execute(select(func.count(ManagedAccount.id)))).scalar_one()
    guests_cnt = (await db.execute(select(func.count(VirtualGuestAccount.id)))).scalar_one()
    squads_cnt = (await db.execute(select(func.count(Squad.id)))).scalar_one()
    regions_cnt = (await db.execute(select(func.count(Region.code)))).scalar_one()
    match_sims_cnt = (await db.execute(select(func.count(MatchSimulation.id)))).scalar_one()
    like_runs_cnt = (await db.execute(select(func.count(LikeSimulationRun.id)))).scalar_one()
    total_glory = (await db.execute(select(func.coalesce(func.sum(Guild.glory_points), 0)))).scalar_one()
    total_exp_awarded = (
        await db.execute(select(func.coalesce(func.sum(MatchSimulation.exp_awarded), 0)))
    ).scalar_one()

    recent_logs = activity_buffer.list_recent(limit=25)
    return {
        "counts": {
            "regions": regions_cnt,
            "players": players_cnt,
            "guilds": guilds_cnt,
            "managed_accounts": accounts_cnt,
            "virtual_guest_pool": guests_cnt,
            "squads": squads_cnt,
            "match_simulations": match_sims_cnt,
            "like_simulations": like_runs_cnt,
            "active_workers": worker_manager.active_count(),
        },
        "aggregates": {
            "total_guild_glory": total_glory,
            "total_simulated_exp_awarded": total_exp_awarded,
        },
        "data_source_policy": {
            "provider_mode": get_settings().data_provider_mode,
            "official_public_api_available": False,
        },
        "system": collect_system_metrics(),
        "recent_activity": recent_logs,
    }


@router.get("/logs/activity")
async def get_activity_logs(
    category: Optional[str] = None,
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    stmt = select(ActivityLog).order_by(ActivityLog.id.desc()).limit(limit)
    if category:
        stmt = stmt.where(ActivityLog.category == category)
    rows = (await db.execute(stmt)).scalars().all()
    return {
        "logs": [
            {
                "id": r.id,
                "category": r.category,
                "level": r.level,
                "message": r.message,
                "context": json.loads(r.context_json or "{}"),
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/logs/audit")
async def get_audit_logs(
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_roles("admin", "operator")),
):
    rows = (
        await db.execute(select(AuditLog).order_by(AuditLog.id.desc()).limit(limit))
    ).scalars().all()
    return {
        "audit_logs": [
            {
                "id": r.id,
                "actor": r.actor_username,
                "action": r.action,
                "resource_type": r.resource_type,
                "resource_id": r.resource_id,
                "details": json.loads(r.details_json or "{}"),
                "ip_address": r.ip_address,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.get("/settings")
async def get_platform_settings(
    _: dict = Depends(require_roles("admin", "operator")),
):
    s = get_settings()
    return {
        "app_name": s.app_name,
        "app_env": s.app_env,
        "data_provider_mode": s.data_provider_mode,
        "authorized_api_configured": bool(s.authorized_api_base_url),
        "cache_mode": cache_store.mode,
        "rate_limit": {"requests": s.rate_limit_requests, "window_sec": s.rate_limit_window_sec},
        "telegram_bot_configured": bool(s.telegram_bot_token),
        "security": {
            "vault_encryption": "Fernet (AES-128-CBC + HMAC-SHA256)",
            "jwt_algorithm": "HS256",
            "jwt_expire_minutes": s.jwt_expire_minutes,
            "tls_verify_for_external": True,
        },
    }
