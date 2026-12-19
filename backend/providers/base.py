"""Abstract provider interface enforcing explicit data source labeling."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Optional


class DataSource(str, Enum):
    SIMULATED = "simulated"
    LIVE_AUTHORIZED = "live_authorized"
    UNAVAILABLE = "unavailable"


@dataclass
class ProviderResult:
    data: Optional[Dict[str, Any]]
    data_source: DataSource
    message: str = ""


class GameDataProvider(ABC):
    """Contract for player and guild lookups across simulated or authorized sources."""

    name: str = "base"

    @abstractmethod
    async def lookup_player(self, uid: str, region: str) -> ProviderResult:
        """Fetch player profile data by UID and region."""

    @abstractmethod
    async def lookup_guild(self, guild_uid: str, region: str) -> ProviderResult:
        """Fetch guild data by Guild ID and region."""
