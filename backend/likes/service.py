"""Profile likes tracking, growth analytics, and daily/historical aggregation."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.cache import cache_store
from backend.database.models import Player, PlayerLikesHistory
from backend.providers.base import DataSource
from backend.providers.registry import get_provider
from backend.regions.catalog import normalize_region_code


async def record_likes_snapshot(
    session: AsyncSession,
    uid: str,
    region_code: str,
    new_likes: int | None = None,
) -> Dict[str, Any]:
    """Capture a likes snapshot for a player, updating previous/current counts and delta."""
    clean_region = normalize_region_code(region_code)
    res = await session.execute(
        select(Player).where(Player.uid == uid, Player.region_code == clean_region)
    )
    player = res.scalar_one_or_none()
    if player is None:
        provider = get_provider(session)
        fetched = await provider.lookup_player(uid, clean_region)
        if fetched.data is None:
            return {
                "uid": uid,
                "region": clean_region,
                "data_source": DataSource.UNAVAILABLE.value,
                "message": fetched.message,
            }
        d = fetched.data
        player = Player(
            uid=uid,
            region_code=clean_region,
            nickname=d["nickname"],
            level=d["level"],
            exp=d["exp"],
            current_likes=d["current_likes"],
            previous_likes=d["previous_likes"],
            guild_uid=d.get("guild_uid"),
            guild_name=d.get("guild_name"),
            data_source=fetched.data_source.value,
        )
        session.add(player)
        await session.flush()

    prev = player.current_likes
    curr = new_likes if new_likes is not None else prev
    delta = curr - prev
    player.previous_likes = prev
    player.current_likes = curr
    player.last_synced_at = datetime.now(timezone.utc)

    session.add(
        PlayerLikesHistory(
            player_id=player.id,
            likes_count=curr,
            delta=delta,
            source=player.data_source,
        )
    )
    await session.flush()
    await cache_store.delete(f"player:{clean_region}:{uid}")

    return {
        "uid": player.uid,
        "region": player.region_code,
        "nickname": player.nickname,
        "previous_likes": prev,
        "current_likes": curr,
        "growth_delta": delta,
        "data_source": player.data_source,
    }


async def get_likes_analytics(
    session: AsyncSession,
    uid: str,
    region_code: str,
) -> Dict[str, Any]:
    """Return historical snapshots and daily aggregated likes growth."""
    clean_region = normalize_region_code(region_code)
    res = await session.execute(
        select(Player).where(Player.uid == uid, Player.region_code == clean_region)
    )
    player = res.scalar_one_or_none()
    if player is None:
        return {
            "found": False,
            "uid": uid,
            "region": clean_region,
            "data_source": DataSource.UNAVAILABLE.value,
            "history": [],
            "daily_stats": [],
        }

    h_res = await session.execute(
        select(PlayerLikesHistory)
        .where(PlayerLikesHistory.player_id == player.id)
        .order_by(PlayerLikesHistory.recorded_at.asc())
    )
    rows = h_res.scalars().all()

    daily_map: Dict[str, Dict[str, int]] = defaultdict(lambda: {"delta": 0, "max_likes": 0, "events": 0})
    history: List[Dict[str, Any]] = []
    for r in rows:
        day_key = r.recorded_at.strftime("%Y-%m-%d")
        daily_map[day_key]["delta"] += r.delta
        daily_map[day_key]["max_likes"] = max(daily_map[day_key]["max_likes"], r.likes_count)
        daily_map[day_key]["events"] += 1
        history.append(
            {
                "likes_count": r.likes_count,
                "delta": r.delta,
                "source": r.source,
                "recorded_at": r.recorded_at.isoformat(),
            }
        )

    daily_stats = [
        {"date": day, **vals} for day, vals in sorted(daily_map.items(), key=lambda x: x[0])
    ]
    total_growth = sum(r.delta for r in rows) if rows else (player.current_likes - player.previous_likes)

    return {
        "found": True,
        "uid": player.uid,
        "region": player.region_code,
        "nickname": player.nickname,
        "current_likes": player.current_likes,
        "previous_likes": player.previous_likes,
        "growth_total": total_growth,
        "data_source": player.data_source,
        "daily_stats": daily_stats,
        "history": history,
    }
