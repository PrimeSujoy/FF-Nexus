"""Guild management, contribution analytics, and weekly evaluation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.base import get_db
from backend.database.models import Guild, GuildContribution, GuildMember
from backend.guilds.service import (
    compute_dynamic_guild_level,
    create_guild_record,
    serialize_guild,
)
from backend.providers.base import DataSource
from backend.providers.registry import get_provider
from backend.regions.catalog import normalize_region_code
from backend.security.audit import record_audit
from backend.security.auth import get_current_user, require_roles

router = APIRouter(prefix="/guilds", tags=["Guilds"])


class GuildCreateRequest(BaseModel):
    guild_uid: str = Field(..., pattern=r"^\d{6,16}$")
    name: str = Field(..., min_length=2, max_length=64)
    region: str = "SG"
    max_members: int = Field(30, ge=10, le=50)


class GuildMemberCreateRequest(BaseModel):
    player_uid: str = Field(..., pattern=r"^\d{6,16}$")
    nickname: str = Field(..., min_length=2, max_length=64)
    role: str = Field("member", pattern=r"^(leader|officer|member)$")
    is_veteran: bool = False


@router.get("")
async def list_guilds(
    region: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    stmt = select(Guild).order_by(Guild.glory_points.desc())
    if region:
        try:
            stmt = stmt.where(Guild.region_code == normalize_region_code(region))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    guilds = (await db.execute(stmt)).scalars().all()
    return {"guilds": [serialize_guild(g) for g in guilds]}


@router.get("/lookup")
async def lookup_guild(
    guild_uid: str = Query(..., pattern=r"^\d{6,16}$"),
    region: str = Query("SG"),
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    try:
        clean_region = normalize_region_code(region)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    provider = get_provider(db)
    res = await provider.lookup_guild(guild_uid, clean_region)
    if res.data is None or res.data_source == DataSource.UNAVAILABLE:
        return {
            "found": False,
            "guild_uid": guild_uid,
            "region": clean_region,
            "data_source": DataSource.UNAVAILABLE.value,
            "message": res.message,
        }
    return {"found": True, "data_source": res.data_source.value, "guild": res.data}


@router.post("", status_code=201)
async def create_guild(
    body: GuildCreateRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    try:
        guild = await create_guild_record(
            db, body.guild_uid, body.name, body.region, body.max_members
        )
        await record_audit(
            db, user["username"], "create_guild", "guild", guild.guild_uid, {"name": guild.name}
        )
        await db.commit()
        return {"guild": serialize_guild(guild)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{guild_id}")
async def get_guild_detail(
    guild_id: int,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    guild = await db.get(Guild, guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Guild not found")
    members = (
        await db.execute(
            select(GuildMember)
            .where(GuildMember.guild_id == guild_id, GuildMember.is_active.is_(True))
            .order_by(GuildMember.weekly_activity.desc())
        )
    ).scalars().all()
    contribs = (
        await db.execute(
            select(GuildContribution)
            .where(GuildContribution.guild_id == guild_id)
            .order_by(GuildContribution.recorded_at.desc())
            .limit(50)
        )
    ).scalars().all()
    return {
        "guild": serialize_guild(guild),
        "members": [
            {
                "id": m.id,
                "player_uid": m.player_uid,
                "nickname": m.nickname,
                "role": m.role,
                "is_veteran": m.is_veteran,
                "daily_activity": m.daily_activity,
                "weekly_activity": m.weekly_activity,
                "glory_contributed": m.glory_contributed,
                "personal_dog_tags": m.personal_dog_tags,
            }
            for m in members
        ],
        "contributions": [
            {
                "player_uid": c.player_uid,
                "period_type": c.period_type,
                "period_key": c.period_key,
                "activity_points": c.activity_points,
                "glory_points": c.glory_points,
                "guild_wars_points": c.guild_wars_points,
                "dog_tags": c.dog_tags,
                "matches_played": c.matches_played,
            }
            for c in contribs
        ],
    }


@router.post("/{guild_id}/members", status_code=201)
async def add_guild_member(
    guild_id: int,
    body: GuildMemberCreateRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    guild = await db.get(Guild, guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Guild not found")
    existing = (
        await db.execute(
            select(GuildMember).where(
                GuildMember.guild_id == guild_id, GuildMember.player_uid == body.player_uid
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=400, detail="Player is already in this guild")
    member = GuildMember(
        guild_id=guild_id,
        player_uid=body.player_uid,
        nickname=body.nickname,
        role=body.role,
        is_veteran=body.is_veteran,
    )
    db.add(member)
    await record_audit(
        db,
        user["username"],
        "add_guild_member",
        "guild",
        guild.guild_uid,
        {"player_uid": body.player_uid},
    )
    await db.commit()
    return {"member_id": member.id, "player_uid": member.player_uid, "role": member.role}


@router.delete("/{guild_id}/members/{player_uid}")
async def remove_guild_member(
    guild_id: int,
    player_uid: str,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    """Remove a member; per Guild Tournament rules, leaving wipes personal dog tags."""
    member = (
        await db.execute(
            select(GuildMember).where(
                GuildMember.guild_id == guild_id, GuildMember.player_uid == player_uid
            )
        )
    ).scalar_one_or_none()
    if member is None:
        raise HTTPException(status_code=404, detail="Guild member not found")
    wiped_tags = member.personal_dog_tags
    member.personal_dog_tags = 0
    member.is_active = False
    await record_audit(
        db,
        user["username"],
        "remove_guild_member",
        "guild_member",
        player_uid,
        {"wiped_personal_dog_tags": wiped_tags},
    )
    await db.commit()
    return {"removed": True, "wiped_personal_dog_tags": wiped_tags}


@router.post("/{guild_id}/weekly-evaluation")
async def trigger_weekly_evaluation(
    guild_id: int,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin")),
):
    """Simulate weekly Monday 04:00 evaluation adjusting dynamic Guild Level up or down."""
    guild = await db.get(Guild, guild_id)
    if guild is None:
        raise HTTPException(status_code=404, detail="Guild not found")
    prev_level = guild.level
    new_level = compute_dynamic_guild_level(guild.activity_points)
    guild.level = new_level
    guild.daily_glory_earned = 0
    await record_audit(
        db,
        user["username"],
        "weekly_guild_evaluation",
        "guild",
        guild.guild_uid,
        {"previous_level": prev_level, "new_level": new_level},
    )
    await db.commit()
    return {
        "guild": serialize_guild(guild),
        "previous_level": prev_level,
        "new_level": new_level,
        "direction": "upgraded" if new_level > prev_level else ("downgraded" if new_level < prev_level else "unchanged"),
    }
