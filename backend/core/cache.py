"""Async cache and pub/sub abstraction (Redis when configured, in-memory fallback otherwise)."""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Dict, Optional

from backend.core.config import get_settings
from backend.core.logging import logger


class HybridCache:
    """Provides TTL caching with optional Redis backend and safe in-memory fallback."""

    def __init__(self) -> None:
        self._memory: Dict[str, tuple[float, str]] = {}
        self._lock = asyncio.Lock()
        self._redis: Any = None
        self._mode: str = "memory"

    async def init(self) -> None:
        settings = get_settings()
        if not settings.redis_url:
            self._mode = "memory"
            return
        try:
            import redis.asyncio as aioredis

            client = aioredis.from_url(settings.redis_url, decode_responses=True)
            await client.ping()
            self._redis = client
            self._mode = "redis"
            logger.info("Connected to Redis cache backend")
        except Exception as exc:
            logger.warning(f"Redis unavailable ({exc}); falling back to in-memory cache")
            self._redis = None
            self._mode = "memory"

    async def close(self) -> None:
        if self._redis is not None:
            await self._redis.aclose()
            self._redis = None

    @property
    def mode(self) -> str:
        return self._mode

    async def get_json(self, key: str) -> Optional[Any]:
        if self._redis is not None:
            raw = await self._redis.get(key)
            return json.loads(raw) if raw is not None else None
        async with self._lock:
            item = self._memory.get(key)
            if not item:
                return None
            expires_at, raw = item
            if time.monotonic() > expires_at:
                self._memory.pop(key, None)
                return None
            return json.loads(raw)

    async def set_json(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        raw = json.dumps(value)
        if self._redis is not None:
            await self._redis.set(key, raw, ex=ttl_seconds)
            return
        async with self._lock:
            self._memory[key] = (time.monotonic() + ttl_seconds, raw)

    async def delete(self, key: str) -> None:
        if self._redis is not None:
            await self._redis.delete(key)
            return
        async with self._lock:
            self._memory.pop(key, None)


cache_store = HybridCache()
