"""Provider selector based on environment settings."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import get_settings
from backend.providers.authorized_http import AuthorizedExternalProvider
from backend.providers.base import GameDataProvider
from backend.providers.simulated import SimulatedDataProvider


def get_provider(session: AsyncSession, mode_override: str | None = None) -> GameDataProvider:
    """Return active GameDataProvider instance."""
    mode = (mode_override or get_settings().data_provider_mode).strip().lower()
    if mode == "live_authorized":
        return AuthorizedExternalProvider()
    return SimulatedDataProvider(session)
