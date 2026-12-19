"""Profile likes analytics and isolated guest simulation API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.base import get_db
from backend.database.models import LikeSimulationRun, VirtualGuestAccount
from backend.likes.service import get_likes_analytics, record_likes_snapshot
from backend.likes.simulator import provision_virtual_guests, run_isolated_likes_simulation
from backend.players.router import validate_uid
from backend.regions.catalog import normalize_region_code
from backend.security.audit import record_audit
from backend.security.auth import get_current_user, require_roles

router = APIRouter(prefix="/likes", tags=["Profile Likes"])


class LikesSimulationRequest(BaseModel):
    target_uid: str = Field(..., pattern=r"^\d{6,16}$")
    region: str = "SG"
    requested_likes: int = Field(20, ge=1, le=500)
    concurrency: int = Field(10, ge=1, le=50)
    rate_limit_per_sec: int = Field(50, ge=1, le=500)
    failure_rate: float = Field(0.02, ge=0.0, le=0.5)
    allow_duplicate_attempts: int = Field(0, ge=0, le=50)


class LikesSnapshotRequest(BaseModel):
    uid: str = Field(..., pattern=r"^\d{6,16}$")
    region: str = "SG"
    likes_count: int | None = Field(default=None, ge=0)


@router.get("/analytics")
async def likes_analytics(
    uid: str = Query(...),
    region: str = Query("SG"),
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    clean_uid = validate_uid(uid)
    try:
        return await get_likes_analytics(db, clean_uid, region)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/snapshot")
async def create_snapshot(
    body: LikesSnapshotRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    try:
        res = await record_likes_snapshot(db, body.uid, body.region, body.likes_count)
        await record_audit(db, user["username"], "likes_snapshot", "player", body.uid, res)
        await db.commit()
        return res
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/simulate")
async def simulate_likes(
    body: LikesSimulationRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    """Run an isolated local virtual-guest likes simulation."""
    try:
        result = await run_isolated_likes_simulation(
            db,
            target_uid=body.target_uid,
            region_code=body.region,
            requested_likes=body.requested_likes,
            concurrency=body.concurrency,
            rate_limit_per_sec=body.rate_limit_per_sec,
            failure_rate=body.failure_rate,
            allow_duplicate_attempts=body.allow_duplicate_attempts,
        )
        await record_audit(
            db,
            user["username"],
            "run_likes_simulation",
            "player",
            body.target_uid,
            {"run_id": result["run_id"], "accepted": result["accepted_likes"]},
        )
        await db.commit()
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/simulations")
async def list_simulations(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    runs = (
        await db.execute(select(LikeSimulationRun).order_by(LikeSimulationRun.id.desc()).limit(limit))
    ).scalars().all()
    guest_count = (await db.execute(select(func.count(VirtualGuestAccount.id)))).scalar_one()
    return {
        "virtual_guest_pool_size": guest_count,
        "runs": [
            {
                "id": r.id,
                "target_uid": r.target_uid,
                "region": r.region_code,
                "requested_likes": r.requested_likes,
                "accepted_likes": r.accepted_likes,
                "duplicate_blocked": r.duplicate_blocked,
                "rate_limited_count": r.rate_limited_count,
                "failed_count": r.failed_count,
                "concurrency": r.concurrency,
                "status": r.status,
                "duration_ms": r.duration_ms,
                "created_at": r.created_at.isoformat(),
            }
            for r in runs
        ],
    }


@router.post("/guests/provision")
async def provision_guests_endpoint(
    region: str = Query("SG"),
    count: int = Query(10, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    try:
        clean_region = normalize_region_code(region)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    guests = await provision_virtual_guests(db, clean_region, count)
    await record_audit(
        db,
        user["username"],
        "provision_virtual_guests",
        "virtual_guest",
        clean_region,
        {"count": len(guests)},
    )
    await db.commit()
    return {
        "provisioned": len(guests),
        "region": clean_region,
        "guest_uids": [g.guest_uid for g in guests],
        "data_source": "simulated",
    }
