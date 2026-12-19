"""Regional server metadata API endpoints."""

from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.base import get_db
from backend.database.models import Guild, Player, Region
from backend.regions.catalog import normalize_region_code
from backend.security.auth import get_current_user

router = APIRouter(prefix="/regions", tags=["Regions"])


@router.get("")
async def list_regions(
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    """List all documented regional environments with current tracked counts."""
    res = await db.execute(select(Region).order_by(Region.cluster, Region.code))
    regions = res.scalars().all()
    out = []
    for reg in regions:
        p_res = await db.execute(select(Player.id).where(Player.region_code == reg.code))
        g_res = await db.execute(select(Guild.id).where(Guild.region_code == reg.code))
        out.append(
            {
                "code": reg.code,
                "name": reg.name,
                "cluster": reg.cluster,
                "status": reg.status,
                "supported_editions": json.loads(reg.supported_editions_json or "[]"),
                "shared_infra_with": reg.shared_infra_with,
                "isolation_policy": reg.isolation_policy,
                "notes": reg.notes,
                "tracked_players": len(p_res.all()),
                "tracked_guilds": len(g_res.all()),
            }
        )
    return {"regions": out, "official_public_api_available": False}


@router.get("/{region_code}/compatibility")
async def region_compatibility(
    region_code: str,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    """Return edition compatibility and cross-region isolation details for a region."""
    try:
        code = normalize_region_code(region_code)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    reg = await db.get(Region, code)
    if reg is None:
        raise HTTPException(status_code=404, detail="Region not found")
    return {
        "code": reg.code,
        "name": reg.name,
        "supported_editions": json.loads(reg.supported_editions_json or "[]"),
        "cross_region_matchmaking": False,
        "account_transfer_supported": False,
        "shared_infra_with": reg.shared_infra_with,
        "isolation_policy": reg.isolation_policy,
        "notes": reg.notes,
    }
