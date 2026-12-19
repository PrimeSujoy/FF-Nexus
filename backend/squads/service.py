"""Four-player guild squad formation, validation, and readiness management."""

from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.models import Guild, ManagedAccount, Squad, SquadMember


async def serialize_squad(session: AsyncSession, squad: Squad) -> Dict[str, Any]:
    members_res = await session.execute(
        select(SquadMember, ManagedAccount)
        .join(ManagedAccount, SquadMember.account_id == ManagedAccount.id)
        .where(SquadMember.squad_id == squad.id)
        .order_by(SquadMember.slot_number.asc())
    )
    members = [
        {
            "slot_number": sm.slot_number,
            "role": sm.role,
            "is_ready": sm.is_ready,
            "is_connected": sm.is_connected,
            "account_id": acc.id,
            "account_uid": acc.account_uid,
            "nickname": acc.nickname,
            "level": acc.level,
            "status": acc.status,
            "account_kind": acc.account_kind,
        }
        for sm, acc in members_res.all()
    ]
    return {
        "id": squad.id,
        "name": squad.name,
        "guild_id": squad.guild_id,
        "region": squad.region_code,
        "status": squad.status,
        "member_count": len(members),
        "members": members,
        "created_at": squad.created_at.isoformat(),
    }


async def create_four_player_squad(
    session: AsyncSession,
    name: str,
    guild_id: int,
    account_ids: List[int],
) -> Squad:
    """Create a 4-player squad where all 4 accounts belong to the same guild & region."""
    if len(account_ids) != 4 or len(set(account_ids)) != 4:
        raise ValueError("A squad requires exactly 4 distinct account IDs.")

    guild = await session.get(Guild, guild_id)
    if guild is None:
        raise ValueError("Guild not found.")

    accounts: List[ManagedAccount] = []
    for aid in account_ids:
        acc = await session.get(ManagedAccount, aid)
        if acc is None:
            raise ValueError(f"Account ID {aid} not found.")
        if acc.region_code != guild.region_code:
            raise ValueError(
                f"Account {acc.account_uid} ({acc.region_code}) does not match guild region ({guild.region_code})."
            )
        if acc.guild_id not in (None, guild.id):
            raise ValueError(f"Account {acc.account_uid} belongs to a different guild.")
        acc.guild_id = guild.id
        accounts.append(acc)

    squad = Squad(
        name=name.strip(),
        guild_id=guild.id,
        region_code=guild.region_code,
        status="IDLE",
    )
    session.add(squad)
    await session.flush()

    for idx, acc in enumerate(accounts, start=1):
        session.add(
            SquadMember(
                squad_id=squad.id,
                account_id=acc.id,
                slot_number=idx,
                role="leader" if idx == 1 else "member",
                is_ready=True,
                is_connected=True,
            )
        )
    await session.flush()
    return squad
