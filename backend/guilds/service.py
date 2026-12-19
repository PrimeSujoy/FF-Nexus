"""Guild Glory, Activity Points, Dynamic Level, Guild Wars, and Dog Tags tracking."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.models import Guild, GuildContribution, GuildMember
from backend.regions.catalog import normalize_region_code

# Weekly Activity thresholds governing dynamic Guild Level upgrades/downgrades
GUILD_LEVEL_ACTIVITY_THRESHOLDS: Dict[int, int] = {
    1: 0,
    2: 3000,
    3: 7500,
    4: 13000,
    5: 20000,
    6: 30000,
}


def compute_dynamic_guild_level(weekly_activity_points: int) -> int:
    """Determine dynamic Guild Level from weekly accumulated Activity Points."""
    resolved = 1
    for lvl, threshold in sorted(GUILD_LEVEL_ACTIVITY_THRESHOLDS.items()):
        if weekly_activity_points >= threshold:
            resolved = lvl
    return resolved


def serialize_guild(g: Guild) -> Dict[str, Any]:
    next_lvl = min(6, g.level + 1)
    next_target = GUILD_LEVEL_ACTIVITY_THRESHOLDS.get(next_lvl, g.weekly_activity_target)
    return {
        "id": g.id,
        "guild_uid": g.guild_uid,
        "name": g.name,
        "region": g.region_code,
        "level": g.level,
        "activity_points": g.activity_points,
        "weekly_activity_target": next_target,
        "glory_points": g.glory_points,
        "daily_glory_cap": g.daily_glory_cap,
        "daily_glory_earned": g.daily_glory_earned,
        "guild_wars_points": g.guild_wars_points,
        "dog_tags_total": g.dog_tags_total,
        "max_members": g.max_members,
        "data_source": g.data_source,
        "mechanics_note": (
            "Activity Points determine weekly Guild Level upgrades/downgrades; "
            "Glory reflects long-term prestige subject to daily cap; "
            "Dog Tags track weekly Guild Tournament milestones."
        ),
        "created_at": g.created_at.isoformat(),
    }


async def apply_guild_match_rewards(
    session: AsyncSession,
    guild: Guild,
    participant_uids: List[str],
    activity_delta: int,
    glory_delta: int,
    guild_wars_delta: int,
    dog_tags_delta: int,
) -> Dict[str, Any]:
    """Apply squad match contributions to a guild with daily Glory cap enforcement."""
    capped_glory = max(0, min(glory_delta, max(0, guild.daily_glory_cap - guild.daily_glory_earned)))
    guild.activity_points += activity_delta
    guild.daily_glory_earned += capped_glory
    guild.glory_points += capped_glory
    guild.guild_wars_points += guild_wars_delta
    guild.dog_tags_total += dog_tags_delta

    # Evaluate dynamic level adjustment
    old_level = guild.level
    guild.level = compute_dynamic_guild_level(guild.activity_points)

    now = datetime.now(timezone.utc)
    day_key = now.strftime("%Y-%m-%d")
    week_key = now.strftime("%Y-W%W")
    per_member_act = max(1, activity_delta // max(1, len(participant_uids)))
    per_member_glory = capped_glory // max(1, len(participant_uids))
    per_member_tags = dog_tags_delta // max(1, len(participant_uids))

    for puid in participant_uids:
        m_res = await session.execute(
            select(GuildMember).where(GuildMember.guild_id == guild.id, GuildMember.player_uid == puid)
        )
        member = m_res.scalar_one_or_none()
        if member is not None:
            member.daily_activity += per_member_act
            member.weekly_activity += per_member_act
            member.glory_contributed += per_member_glory
            member.personal_dog_tags += per_member_tags

        for ptype, pkey in [("daily", day_key), ("weekly", week_key)]:
            c_res = await session.execute(
                select(GuildContribution).where(
                    GuildContribution.guild_id == guild.id,
                    GuildContribution.player_uid == puid,
                    GuildContribution.period_type == ptype,
                    GuildContribution.period_key == pkey,
                )
            )
            contrib = c_res.scalar_one_or_none()
            if contrib is None:
                contrib = GuildContribution(
                    guild_id=guild.id,
                    player_uid=puid,
                    period_type=ptype,
                    period_key=pkey,
                    activity_points=0,
                    glory_points=0,
                    guild_wars_points=0,
                    dog_tags=0,
                    matches_played=0,
                )
                session.add(contrib)
            contrib.activity_points += per_member_act
            contrib.glory_points += per_member_glory
            contrib.guild_wars_points += guild_wars_delta // max(1, len(participant_uids))
            contrib.dog_tags += per_member_tags
            contrib.matches_played += 1

    await session.flush()
    return {
        "old_level": old_level,
        "new_level": guild.level,
        "activity_added": activity_delta,
        "glory_added": capped_glory,
        "glory_capped": capped_glory < glory_delta,
        "guild_wars_added": guild_wars_delta,
        "dog_tags_added": dog_tags_delta,
    }


async def create_guild_record(
    session: AsyncSession,
    guild_uid: str,
    name: str,
    region_code: str,
    max_members: int = 30,
) -> Guild:
    clean_region = normalize_region_code(region_code)
    dup = await session.execute(select(Guild).where(Guild.guild_uid == guild_uid))
    if dup.scalar_one_or_none() is not None:
        raise ValueError(f"Guild {guild_uid} already exists")
    guild = Guild(
        guild_uid=guild_uid,
        name=name.strip(),
        region_code=clean_region,
        level=1,
        activity_points=0,
        weekly_activity_target=GUILD_LEVEL_ACTIVITY_THRESHOLDS[2],
        glory_points=0,
        daily_glory_cap=max_members * 80,
        daily_glory_earned=0,
        guild_wars_points=0,
        dog_tags_total=0,
        max_members=max_members,
        data_source="simulated",
    )
    session.add(guild)
    await session.flush()
    return guild
