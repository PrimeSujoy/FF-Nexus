"""Integration & unit tests for regions, players, likes simulation, guilds, squads, and match simulator."""

from __future__ import annotations

import pytest

from backend.guilds.service import compute_dynamic_guild_level
from backend.players.progression import calculate_level_progress, level_from_exp
from backend.simulator.engine import SimState, validate_transition


def test_exp_progression_math():
    assert level_from_exp(0) == 1
    assert level_from_exp(202) == 3
    prog = calculate_level_progress(3, 300)
    assert prog["next_level"] == 4
    assert prog["remaining_exp"] == 544 - 300


def test_dynamic_guild_level_upgrade_and_downgrade():
    assert compute_dynamic_guild_level(0) == 1
    assert compute_dynamic_guild_level(14000) == 4
    assert compute_dynamic_guild_level(2500) == 1  # downgrade check


def test_simulator_state_machine_transitions():
    assert validate_transition(SimState.IDLE, SimState.SQUAD_CREATED) == SimState.SQUAD_CREATED
    assert validate_transition(SimState.MATCH_COMPLETED, SimState.REWARDS_CALCULATED) == SimState.REWARDS_CALCULATED
    with pytest.raises(ValueError):
        validate_transition(SimState.IDLE, SimState.REWARDS_CALCULATED)


@pytest.mark.asyncio
async def test_full_platform_workflow(app_client):
    login = await app_client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "TestAdminPass!2026"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # 1. Regions
    regs = await app_client.get("/api/v1/regions", headers=headers)
    assert regs.status_code == 200
    codes = {r["code"] for r in regs.json()["regions"]}
    assert {"IND", "BD", "PK", "SG", "ID", "BR", "NA", "EU", "CIS"}.issubset(codes)

    # 2. Player UID lookup & caching
    p1 = await app_client.get("/api/v1/players/lookup?uid=9001000001&region=SG", headers=headers)
    assert p1.status_code == 200
    assert p1.json()["data_source"] == "simulated"
    p2 = await app_client.get("/api/v1/players/lookup?uid=9001000001&region=SG", headers=headers)
    assert p2.json()["cache_hit"] is True

    # Invalid UID rejected
    bad_uid = await app_client.get("/api/v1/players/lookup?uid=abc&region=SG", headers=headers)
    assert bad_uid.status_code == 422

    # 3. Isolated profile likes simulation with duplicate blocking
    sim_likes = await app_client.post(
        "/api/v1/likes/simulate",
        headers=headers,
        json={
            "target_uid": "9001000001",
            "region": "SG",
            "requested_likes": 15,
            "concurrency": 5,
            "rate_limit_per_sec": 200,
            "failure_rate": 0.0,
            "allow_duplicate_attempts": 3,
        },
    )
    assert sim_likes.status_code == 200
    ldata = sim_likes.json()
    assert ldata["accepted_likes"] == 15
    assert ldata["duplicate_blocked"] == 3
    assert ldata["sandbox_isolated"] is True

    # 4. Guild & 4-Player Squad Match Simulation (sync cycle + disconnect recovery)
    sim_match = await app_client.post(
        "/api/v1/simulator/start",
        headers=headers,
        json={
            "squad_id": 1,
            "cycles": 1,
            "match_duration_sec": 0.05,
            "background": False,
        },
    )
    assert sim_match.status_code == 200
    m = sim_match.json()["simulation"]
    assert m["state"] == "IDLE"
    assert m["exp_awarded"] == 960
    assert m["activity_awarded"] == 180
    assert m["glory_awarded"] > 0

    sim_disc = await app_client.post(
        "/api/v1/simulator/start",
        headers=headers,
        json={
            "squad_id": 1,
            "cycles": 1,
            "match_duration_sec": 0.05,
            "simulate_disconnect": True,
            "background": False,
        },
    )
    assert sim_disc.status_code == 200
    assert sim_disc.json()["simulation"]["recovered"] is True
    assert sim_disc.json()["simulation"]["exp_awarded"] == 0

    # 5. Overview & System Health
    ov = await app_client.get("/api/v1/overview", headers=headers)
    assert ov.status_code == 200
    assert ov.json()["counts"]["guilds"] >= 1

    health = await app_client.get("/api/v1/system/health", headers=headers)
    assert health.status_code == 200
    assert health.json()["database_ok"] is True
