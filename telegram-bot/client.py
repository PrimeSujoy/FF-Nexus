"""Typed async API client connecting the Telegram bot to the FF Nexus FastAPI backend."""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

import httpx


class NexusApiClient:
    """Async REST client with automatic JWT authentication against FF Nexus backend."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
    ) -> None:
        self.base_url = (
            base_url or os.getenv("TELEGRAM_API_BASE_URL", "http://127.0.0.1:8000/api/v1")
        ).rstrip("/")
        self.username = username or os.getenv("TELEGRAM_BACKEND_USERNAME", "admin")
        self.password = password or os.getenv("TELEGRAM_BACKEND_PASSWORD", "ChangeMeAdmin!2026")
        self._token: Optional[str] = None

    async def _ensure_token(self, client: httpx.AsyncClient) -> str:
        if self._token:
            return self._token
        resp = await client.post(
            f"{self.base_url}/auth/login",
            json={"username": self.username, "password": self.password},
        )
        resp.raise_for_status()
        self._token = resp.json()["access_token"]
        return self._token

    async def request(self, method: str, path: str, **kwargs) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=10.0, verify=True) as client:
            token = await self._ensure_token(client)
            headers = {"Authorization": f"Bearer {token}", **kwargs.pop("headers", {})}
            resp = await client.request(method, f"{self.base_url}{path}", headers=headers, **kwargs)
            if resp.status_code == 401:
                self._token = None
                token = await self._ensure_token(client)
                headers["Authorization"] = f"Bearer {token}"
                resp = await client.request(method, f"{self.base_url}{path}", headers=headers, **kwargs)
            resp.raise_for_status()
            return resp.json()

    async def get_overview(self) -> Dict[str, Any]:
        return await self.request("GET", "/overview")

    async def get_regions(self) -> Dict[str, Any]:
        return await self.request("GET", "/regions")

    async def lookup_player(self, uid: str, region: str) -> Dict[str, Any]:
        return await self.request("GET", "/players/lookup", params={"uid": uid, "region": region})

    async def get_likes(self, uid: str, region: str) -> Dict[str, Any]:
        return await self.request("GET", "/likes/analytics", params={"uid": uid, "region": region})

    async def list_guilds(self) -> Dict[str, Any]:
        return await self.request("GET", "/guilds")

    async def list_squads(self) -> Dict[str, Any]:
        return await self.request("GET", "/squads")

    async def list_simulations(self) -> Dict[str, Any]:
        return await self.request("GET", "/simulator/runs")

    async def start_simulation(self, squad_id: int, cycles: int = 1) -> Dict[str, Any]:
        return await self.request(
            "POST",
            "/simulator/start",
            json={"squad_id": squad_id, "cycles": cycles, "match_duration_sec": 0.5, "background": True},
        )

    async def get_system_health(self) -> Dict[str, Any]:
        return await self.request("GET", "/system/health")

    async def get_activity_logs(self, limit: int = 10) -> Dict[str, Any]:
        return await self.request("GET", "/logs/activity", params={"limit": limit})
