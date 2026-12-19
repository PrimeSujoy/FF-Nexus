"""Tests for centralized config.py validation, Streamlit runtime bridge, and standalone worker."""

from __future__ import annotations

import asyncio
import json

import pytest
from sqlalchemy import select

from config import NexusConfig, validate_config
from backend.database.base import get_session_factory, init_db
from backend.database.models import BackgroundTaskRecord
from backend.database.seed import seed_database


def test_central_config_validation():
    cfg = NexusConfig()
    warnings = validate_config(cfg)
    assert isinstance(warnings, list)

    bad_region = NexusConfig(DEFAULT_REGION="INVALID_REG")
    with pytest.raises(ValueError, match="DEFAULT_REGION"):
        validate_config(bad_region)

    bad_prod = NexusConfig(APP_ENV="production", VAULT_ENCRYPTION_KEY="")
    with pytest.raises(ValueError, match="VAULT_ENCRYPTION_KEY"):
        validate_config(bad_prod)


@pytest.mark.asyncio
async def test_standalone_worker_processes_pending_task():
    import worker

    await init_db()
    factory = get_session_factory()
    async with factory() as session:
        await seed_database(session)
        session.add(
            BackgroundTaskRecord(
                id="wk-test-001",
                task_type="match_simulation",
                name="Worker-Unit-Test",
                status="pending",
                progress_pct=0.0,
                metadata_json=json.dumps({"squad_id": 1, "cycles_target": 1, "match_duration_sec": 0.05}),
            )
        )
        await session.commit()

    stop_event = asyncio.Event()

    async def _stop_soon():
        await asyncio.sleep(0.4)
        stop_event.set()

    await asyncio.gather(worker.process_pending_tasks(stop_event), _stop_soon())

    async with factory() as session:
        row = await session.get(BackgroundTaskRecord, "wk-test-001")
        assert row is not None
        assert row.status == "completed"
        assert row.progress_pct == 100.0


def test_streamlit_app_module_imports_cleanly():
    import app as st_app

    assert hasattr(st_app, "get_runtime")
    assert hasattr(st_app, "main")
