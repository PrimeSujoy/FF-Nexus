"""Local ASGI concurrency & throughput benchmark targeting isolated FastAPI mock/DB endpoints."""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from httpx import ASGITransport, AsyncClient


async def main() -> None:
    tmp_dir = tempfile.TemporaryDirectory()
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{Path(tmp_dir.name) / 'bench.db'}"
    os.environ["RATE_LIMIT_REQUESTS"] = "10000"
    os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "BenchAdmin!2026"

    from backend.core.cache import cache_store
    from backend.database.base import close_db, get_session_factory, init_db
    from backend.database.seed import seed_database
    from backend.main import create_app

    await init_db()
    factory = get_session_factory()
    async with factory() as session:
        await seed_database(session)
    await cache_store.init()

    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://bench") as client:
        login = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "BenchAdmin!2026"},
        )
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        total_requests = 100
        sem = asyncio.Semaphore(20)

        async def _hit(idx: int) -> int:
            async with sem:
                r = await client.get(
                    f"/api/v1/players/lookup?uid=9001000001&region=SG&persist=false",
                    headers=headers,
                )
                return r.status_code

        t0 = time.perf_counter()
        statuses = await asyncio.gather(*[_hit(i) for i in range(total_requests)])
        elapsed = time.perf_counter() - t0
        ok = sum(1 for s in statuses if s == 200)
        print(
            f"Benchmark complete: {ok}/{total_requests} HTTP 200 in {elapsed:.3f}s "
            f"({total_requests / max(elapsed, 0.001):.1f} req/s)"
        )

    await cache_store.close()
    await close_db()
    tmp_dir.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
