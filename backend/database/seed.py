"""Idempotent database seeding for regions, initial RBAC users, and local simulation fixtures."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import get_settings
from backend.database.models import (
    Guild,
    GuildContribution,
    GuildMember,
    ManagedAccount,
    Player,
    PlayerLikesHistory,
    Region,
    Squad,
    SquadMember,
    User,
)
from backend.regions.catalog import REGION_CATALOG
from backend.security.auth import hash_password
from backend.security.crypto import CredentialVault


async def seed_database(session: AsyncSession) -> None:
    """Populate baseline regions, users, and simulated analytics data if absent."""
    settings = get_settings()

    # 1. Regions
    for item in REGION_CATALOG:
        existing = await session.get(Region, item["code"])
        if existing is None:
            session.add(
                Region(
                    code=item["code"],
                    name=item["name"],
                    cluster=item["cluster"],
                    status=item["status"],
                    supported_editions_json=json.dumps(item["supported_editions"]),
                    shared_infra_with=item["shared_infra_with"],
                    isolation_policy=item["isolation_policy"],
                    notes=item["notes"],
                )
            )

    # 2. Bootstrap Users (admin + operator)
    for uname, pwd, role in [
        (settings.bootstrap_admin_username, settings.bootstrap_admin_password, "admin"),
        (settings.bootstrap_operator_username, settings.bootstrap_operator_password, "operator"),
    ]:
        res = await session.execute(select(User).where(User.username == uname))
        if res.scalar_one_or_none() is None:
            session.add(User(username=uname, password_hash=hash_password(pwd), role=role))

    await session.flush()

    # 3. Sample Simulated Guild + 4 Guild-Linked Accounts + Squad (only if guilds empty)
    guild_check = await session.execute(select(Guild).limit(1))
    if guild_check.scalar_one_or_none() is None:
        guild = Guild(
            guild_uid="3000100991",
            name="NEXUS_VANGUARD",
            region_code="SG",
            level=4,
            activity_points=14200,
            weekly_activity_target=18000,
            glory_points=128450,
            daily_glory_cap=2400,
            daily_glory_earned=640,
            guild_wars_points=4850,
            dog_tags_total=1240,
            max_members=35,
            data_source="simulated",
        )
        session.add(guild)
        await session.flush()

        vault = CredentialVault()
        now = datetime.now(timezone.utc)
        sample_players = [
            ("9001000001", "SG", "NexusLeader", 54, 920000, 14820, "leader", True),
            ("9001000002", "SG", "NexusStriker", 42, 412000, 9310, "officer", True),
            ("9001000003", "SG", "NexusScout", 28, 125000, 4120, "member", False),
            ("9001000004", "SG", "NexusSupport", 19, 48000, 1980, "member", False),
            ("9002000001", "IND", "BharatAce", 63, 1425000, 28940, None, False),
            ("9003000001", "ID", "GarudaOne", 49, 680000, 11250, None, False),
        ]

        created_accounts: list[ManagedAccount] = []
        for idx, (uid, reg, nick, lvl, exp, likes, g_role, veteran) in enumerate(sample_players):
            p = Player(
                uid=uid,
                region_code=reg,
                nickname=nick,
                level=lvl,
                exp=exp,
                current_likes=likes,
                previous_likes=max(0, likes - 125),
                guild_uid=guild.guild_uid if g_role else None,
                guild_name=guild.name if g_role else None,
                rank_br=310 + idx * 15,
                rank_cs=260 + idx * 10,
                data_source="simulated",
            )
            session.add(p)
            await session.flush()

            for day_offset in range(6, -1, -1):
                session.add(
                    PlayerLikesHistory(
                        player_id=p.id,
                        likes_count=max(0, likes - day_offset * 35),
                        delta=35,
                        source="simulated",
                        recorded_at=now - timedelta(days=day_offset),
                    )
                )

            if g_role is not None:
                session.add(
                    GuildMember(
                        guild_id=guild.id,
                        player_uid=uid,
                        nickname=nick,
                        role=g_role,
                        is_veteran=veteran,
                        daily_activity=180 + idx * 25,
                        weekly_activity=2400 + idx * 300,
                        glory_contributed=22000 + idx * 4500,
                        personal_dog_tags=280 + idx * 40,
                    )
                )
                session.add(
                    GuildContribution(
                        guild_id=guild.id,
                        player_uid=uid,
                        period_type="daily",
                        period_key=now.strftime("%Y-%m-%d"),
                        activity_points=180 + idx * 25,
                        glory_points=160,
                        guild_wars_points=120,
                        dog_tags=45,
                        matches_played=4,
                    )
                )
                acct = ManagedAccount(
                    account_uid=uid,
                    region_code=reg,
                    account_kind="simulated",
                    label=f"SimSlot-{idx + 1}",
                    nickname=nick,
                    level=lvl,
                    exp=exp,
                    status="active",
                    health_score=100,
                    encrypted_secret=vault.encrypt(f"sim-secret-{uid}"),
                    session_expires_at=now + timedelta(hours=12),
                    last_activity_at=now,
                    group_tag="vanguard-alpha",
                    guild_id=guild.id,
                )
                session.add(acct)
                created_accounts.append(acct)

        await session.flush()
        if len(created_accounts) == 4:
            squad = Squad(
                name="Vanguard Alpha Squad",
                guild_id=guild.id,
                region_code="SG",
                status="IDLE",
            )
            session.add(squad)
            await session.flush()
            for slot, acct in enumerate(created_accounts, start=1):
                session.add(
                    SquadMember(
                        squad_id=squad.id,
                        account_id=acct.id,
                        slot_number=slot,
                        role="leader" if slot == 1 else "member",
                        is_ready=True,
                        is_connected=True,
                    )
                )

    await session.commit()
