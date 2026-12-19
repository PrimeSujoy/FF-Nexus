"""Player UID lookup, analytics, and EXP progression endpoints."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.cache import cache_store
from backend.database.base import get_db
from backend.database.models import Player, PlayerLikesHistory
from backend.players.progression import calculate_level_progress
from backend.providers.base import DataSource
from backend.providers.registry import get_provider
from backend.regions.catalog import normalize_region_code
from backend.security.audit import record_activity
from backend.security.auth import get_current_user

router = APIRouter(prefix="/players", tags=["Players"])
UID_PATTERN = re.compile(r"^\d{6,16}$")


def validate_uid(uid: str) -> str:
    cleaned = (uid or "").strip()
    if not UID_PATTERN.match(cleaned):
        raise HTTPException(status_code=422, detail="Player UID must be 6 to 16 numeric digits.")
    return cleaned


@router.get("")
async def list_tracked_players(
    region: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    stmt = select(Player).order_by(Player.current_likes.desc()).limit(limit)
    if region:
        try:
            stmt = stmt.where(Player.region_code == normalize_region_code(region))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    res = await db.execute(stmt)
    players = res.scalars().all()
    return {
        "players": [
            {
                "uid": p.uid,
                "region": p.region_code,
                "nickname": p.nickname,
                "level": p.level,
                "exp": p.exp,
                "progress": calculate_level_progress(p.level, p.exp),
                "current_likes": p.current_likes,
                "previous_likes": p.previous_likes,
                "likes_delta": p.current_likes - p.previous_likes,
                "guild_uid": p.guild_uid,
                "guild_name": p.guild_name,
                "data_source": p.data_source,
            }
            for p in players
        ]
    }


@router.get("/lookup")
async def lookup_player(
    uid: str = Query(..., description="Numeric Free Fire UID"),
    region: str = Query("SG", description="Region code"),
    persist: bool = Query(True, description="Store lookup snapshot in analytics cache/DB"),
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    """Look up player profile via configured provider with caching and explicit source labeling."""
    clean_uid = validate_uid(uid)
    try:
        clean_region = normalize_region_code(region)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    cache_key = f"player:{clean_region}:{clean_uid}"
    cached = await cache_store.get_json(cache_key)
    if cached:
        cached["cache_hit"] = True
        return cached

    provider = get_provider(db)
    result = await provider.lookup_player(clean_uid, clean_region)
    if result.data is None or result.data_source == DataSource.UNAVAILABLE:
        return {
            "found": False,
            "uid": clean_uid,
            "region": clean_region,
            "data_source": DataSource.UNAVAILABLE.value,
            "message": result.message,
            "cache_hit": False,
        }

    pdata = result.data
    if persist:
        res = await db.execute(
            select(Player).where(Player.uid == clean_uid, Player.region_code == clean_region)
        )
        row = res.scalar_one_or_none()
        if row is None:
            row = Player(
                uid=clean_uid,
                region_code=clean_region,
                nickname=pdata["nickname"],
                level=pdata["level"],
                exp=pdata["exp"],
                current_likes=pdata["current_likes"],
                previous_likes=pdata["previous_likes"],
                guild_uid=pdata.get("guild_uid"),
                guild_name=pdata.get("guild_name"),
                rank_br=pdata.get("rank_br", 0),
                rank_cs=pdata.get("rank_cs", 0),
                data_source=result.data_source.value,
            )
            db.add(row)
            await db.flush()
            db.add(
                PlayerLikesHistory(
                    player_id=row.id,
                    likes_count=row.current_likes,
                    delta=row.current_likes - row.previous_likes,
                    source=result.data_source.value,
                )
            )
        else:
            row.last_synced_at = datetime.now(timezone.utc)
        await record_activity(
            db,
            category="players",
            level="info",
            message=f"Player lookup {clean_uid} ({clean_region}) via {result.data_source.value}",
            context={"actor": user["username"]},
        )
        await db.commit()

    payload = {
        "found": True,
        "uid": clean_uid,
        "region": clean_region,
        "nickname": pdata["nickname"],
        "level": pdata["level"],
        "exp": pdata["exp"],
        "progress": calculate_level_progress(pdata["level"], pdata["exp"]),
        "current_likes": pdata["current_likes"],
        "previous_likes": pdata["previous_likes"],
        "likes_delta": pdata["current_likes"] - pdata["previous_likes"],
        "guild_uid": pdata.get("guild_uid"),
        "guild_name": pdata.get("guild_name"),
        "rank_br": pdata.get("rank_br", 0),
        "rank_cs": pdata.get("rank_cs", 0),
        "data_source": result.data_source.value,
        "message": result.message,
        "cache_hit": False,
    }
    await cache_store.set_json(cache_key, payload, ttl_seconds=60)
    return payload
