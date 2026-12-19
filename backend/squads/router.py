"""Squad management REST API endpoints."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.base import get_db
from backend.database.models import Squad, SquadMember
from backend.security.audit import record_audit
from backend.security.auth import get_current_user, require_roles
from backend.squads.service import create_four_player_squad, serialize_squad

router = APIRouter(prefix="/squads", tags=["Squads"])


class SquadCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=64)
    guild_id: int
    account_ids: List[int] = Field(..., min_length=4, max_length=4)


class MemberStatePatch(BaseModel):
    is_ready: bool | None = None
    is_connected: bool | None = None


@router.get("")
async def list_squads(
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    squads = (await db.execute(select(Squad).order_by(Squad.id.asc()))).scalars().all()
    return {"squads": [await serialize_squad(db, s) for s in squads]}


@router.post("", status_code=201)
async def create_squad(
    body: SquadCreateRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    try:
        squad = await create_four_player_squad(db, body.name, body.guild_id, body.account_ids)
        await record_audit(
            db,
            user["username"],
            "create_squad",
            "squad",
            str(squad.id),
            {"guild_id": body.guild_id, "account_ids": body.account_ids},
        )
        await db.commit()
        return {"squad": await serialize_squad(db, squad)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/{squad_id}/slots/{slot_number}")
async def update_squad_slot(
    squad_id: int,
    slot_number: int,
    body: MemberStatePatch,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    if slot_number < 1 or slot_number > 4:
        raise HTTPException(status_code=422, detail="slot_number must be between 1 and 4")
    member = (
        await db.execute(
            select(SquadMember).where(
                SquadMember.squad_id == squad_id, SquadMember.slot_number == slot_number
            )
        )
    ).scalar_one_or_none()
    if member is None:
        raise HTTPException(status_code=404, detail="Squad slot not found")
    if body.is_ready is not None:
        member.is_ready = body.is_ready
    if body.is_connected is not None:
        member.is_connected = body.is_connected
    await record_audit(
        db,
        user["username"],
        "update_squad_slot",
        "squad",
        f"{squad_id}:{slot_number}",
        body.model_dump(exclude_none=True),
    )
    await db.commit()
    squad = await db.get(Squad, squad_id)
    assert squad is not None
    return {"squad": await serialize_squad(db, squad)}
