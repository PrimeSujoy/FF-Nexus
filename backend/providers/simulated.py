"""Isolated local simulation provider backed by the FF Nexus database."""

from __future__ import annotations

import hashlib
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.models import Guild, Player
from backend.providers.base import DataSource, GameDataProvider, ProviderResult


class SimulatedDataProvider(GameDataProvider):
    """Returns persisted simulated players/guilds or deterministic synthetic previews."""

    name = "simulated"

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def lookup_player(self, uid: str, region: str) -> ProviderResult:
        res = await self._session.execute(
            select(Player).where(Player.uid == uid, Player.region_code == region)
        )
        player = res.scalar_one_or_none()
        if player is not None:
            return ProviderResult(
                data={
                    "uid": player.uid,
                    "region": player.region_code,
                    "nickname": player.nickname,
                    "level": player.level,
                    "exp": player.exp,
                    "current_likes": player.current_likes,
                    "previous_likes": player.previous_likes,
                    "guild_uid": player.guild_uid,
                    "guild_name": player.guild_name,
                    "rank_br": player.rank_br,
                    "rank_cs": player.rank_cs,
                },
                data_source=DataSource(player.data_source or DataSource.SIMULATED.value),
                message="Loaded from local FF Nexus analytics database",
            )

        # Deterministic synthetic profile for unseeded UIDs inside local simulation mode
        seed_int = int(hashlib.sha256(f"{region}:{uid}".encode()).hexdigest()[:8], 16)
        level = (seed_int % 68) + 3
        exp = level * level * 420 + (seed_int % 5000)
        likes = 120 + (seed_int % 18000)
        return ProviderResult(
            data={
                "uid": uid,
                "region": region,
                "nickname": f"Sim_{region}_{uid[-4:]}",
                "level": level,
                "exp": exp,
                "current_likes": likes,
                "previous_likes": max(0, likes - (seed_int % 90)),
                "guild_uid": None,
                "guild_name": None,
                "rank_br": 150 + (seed_int % 200),
                "rank_cs": 140 + (seed_int % 200),
            },
            data_source=DataSource.SIMULATED,
            message="Generated deterministic simulated profile (no live game server queried)",
        )

    async def lookup_guild(self, guild_uid: str, region: str) -> ProviderResult:
        res = await self._session.execute(
            select(Guild).where(Guild.guild_uid == guild_uid, Guild.region_code == region)
        )
        guild = res.scalar_one_or_none()
        if guild is None:
            return ProviderResult(
                data=None,
                data_source=DataSource.UNAVAILABLE,
                message="Guild not found in local database and no official public guild API exists.",
            )
        return ProviderResult(
            data={
                "guild_uid": guild.guild_uid,
                "name": guild.name,
                "region": guild.region_code,
                "level": guild.level,
                "activity_points": guild.activity_points,
                "glory_points": guild.glory_points,
                "guild_wars_points": guild.guild_wars_points,
                "dog_tags_total": guild.dog_tags_total,
            },
            data_source=DataSource(guild.data_source or DataSource.SIMULATED.value),
            message="Loaded from local FF Nexus guild store",
        )
