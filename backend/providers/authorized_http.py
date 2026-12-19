"""Optional provider shell for explicitly authorized external REST APIs."""

from __future__ import annotations

import httpx

from backend.core.config import get_settings
from backend.providers.base import DataSource, GameDataProvider, ProviderResult


class AuthorizedExternalProvider(GameDataProvider):
    """Queries an explicitly configured, authorized API endpoint with timeouts."""

    name = "live_authorized"

    async def lookup_player(self, uid: str, region: str) -> ProviderResult:
        settings = get_settings()
        if not settings.authorized_api_base_url:
            return ProviderResult(
                data=None,
                data_source=DataSource.UNAVAILABLE,
                message="No authorized external API configured (official public Free Fire API is unavailable).",
            )
        url = f"{settings.authorized_api_base_url.rstrip('/')}/players/{region}/{uid}"
        headers = {}
        if settings.authorized_api_key:
            headers["Authorization"] = f"Bearer {settings.authorized_api_key}"
        try:
            async with httpx.AsyncClient(timeout=8.0, verify=True) as client:
                resp = await client.get(url, headers=headers)
            if resp.status_code != 200:
                return ProviderResult(
                    data=None,
                    data_source=DataSource.UNAVAILABLE,
                    message=f"Authorized provider returned HTTP {resp.status_code}",
                )
            return ProviderResult(
                data=resp.json(),
                data_source=DataSource.LIVE_AUTHORIZED,
                message="Fetched from configured authorized provider",
            )
        except httpx.HTTPError as exc:
            return ProviderResult(
                data=None,
                data_source=DataSource.UNAVAILABLE,
                message=f"Authorized provider request failed: {exc}",
            )

    async def lookup_guild(self, guild_uid: str, region: str) -> ProviderResult:
        settings = get_settings()
        if not settings.authorized_api_base_url:
            return ProviderResult(
                data=None,
                data_source=DataSource.UNAVAILABLE,
                message="No authorized external API configured for live guild lookup.",
            )
        url = f"{settings.authorized_api_base_url.rstrip('/')}/guilds/{region}/{guild_uid}"
        headers = {}
        if settings.authorized_api_key:
            headers["Authorization"] = f"Bearer {settings.authorized_api_key}"
        try:
            async with httpx.AsyncClient(timeout=8.0, verify=True) as client:
                resp = await client.get(url, headers=headers)
            if resp.status_code != 200:
                return ProviderResult(
                    data=None,
                    data_source=DataSource.UNAVAILABLE,
                    message=f"Authorized provider returned HTTP {resp.status_code}",
                )
            return ProviderResult(
                data=resp.json(),
                data_source=DataSource.LIVE_AUTHORIZED,
                message="Fetched from configured authorized provider",
            )
        except httpx.HTTPError as exc:
            return ProviderResult(
                data=None,
                data_source=DataSource.UNAVAILABLE,
                message=f"Authorized provider request failed: {exc}",
            )
