"""Pytest fixtures configuring an isolated temporary SQLite database per test session."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

_TMP_DIR = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{Path(_TMP_DIR.name) / 'test_ff_nexus.db'}"
os.environ["APP_ENV"] = "test"
os.environ["JWT_SECRET"] = "test-secret-key-at-least-32-characters-long"
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "TestAdminPass!2026"
os.environ["BOOTSTRAP_OPERATOR_PASSWORD"] = "TestOpPass!2026"
os.environ["RATE_LIMIT_REQUESTS"] = "1000"

from backend.core.cache import cache_store  # noqa: E402
from backend.database.base import close_db, get_session_factory, init_db  # noqa: E402
from backend.database.seed import seed_database  # noqa: E402
from backend.main import create_app  # noqa: E402


@pytest.fixture(scope="session")
async def app_client():
    await init_db()
    factory = get_session_factory()
    async with factory() as session:
        await seed_database(session)
    await cache_store.init()

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client

    await cache_store.close()
    await close_db()
