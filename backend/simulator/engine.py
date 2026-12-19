"""Configurable 4-player squad match state machine isolated from live game servers."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.base import get_session_factory
from backend.database.models import (
    Guild,
    ManagedAccount,
    MatchSimulation,
    Squad,
    SquadMember,
)
from backend.guilds.service import apply_guild_match_rewards
from backend.players.progression import level_from_exp
from backend.security.audit import record_activity
from backend.workers.manager import worker_manager


class SimState(str, Enum):
    IDLE = "IDLE"
    SQUAD_CREATED = "SQUAD_CREATED"
    MEMBERS_READY = "MEMBERS_READY"
    MATCHMAKING = "MATCHMAKING"
    MATCH_STARTED = "MATCH_STARTED"
    MATCH_COMPLETED = "MATCH_COMPLETED"
    REWARDS_CALCULATED = "REWARDS_CALCULATED"


VALID_TRANSITIONS = {
    SimState.IDLE: {SimState.SQUAD_CREATED},
    SimState.SQUAD_CREATED: {SimState.MEMBERS_READY, SimState.IDLE},
    SimState.MEMBERS_READY: {SimState.MATCHMAKING, SimState.IDLE},
    SimState.MATCHMAKING: {SimState.MATCH_STARTED, SimState.IDLE},
    SimState.MATCH_STARTED: {SimState.MATCH_COMPLETED, SimState.IDLE},
    SimState.MATCH_COMPLETED: {SimState.REWARDS_CALCULATED},
    SimState.REWARDS_CALCULATED: {SimState.IDLE},
}


def validate_transition(current: SimState, nxt: SimState) -> SimState:
    if nxt not in VALID_TRANSITIONS[current]:
        raise ValueError(f"Illegal state transition: {current.value} -> {nxt.value}")
    return nxt


async def _transition(
    session: AsyncSession,
    sim: MatchSimulation,
    squad: Squad,
    current: SimState,
    nxt: SimState,
) -> SimState:
    validate_transition(current, nxt)
    sim.state = nxt.value
    squad.status = nxt.value
    await session.flush()
    await worker_manager.broadcast(
        "sim_state_change",
        {
            "simulation_id": sim.id,
            "squad_id": squad.id,
            "state": nxt.value,
            "cycle": sim.cycle_number,
        },
    )
    return nxt


async def execute_simulation_cycle(
    session: AsyncSession,
    squad_id: int,
    cycle_number: int = 1,
    cycles_target: int = 1,
    match_duration_sec: float = 0.5,
    continuous: bool = False,
    simulate_disconnect: bool = False,
    simulate_inactivity: bool = False,
) -> Dict[str, Any]:
    """Execute one full 4-player squad simulation cycle through the state machine."""
    squad = await session.get(Squad, squad_id)
    if squad is None:
        raise ValueError("Squad not found.")
    guild = await session.get(Guild, squad.guild_id)
    if guild is None:
        raise ValueError("Squad guild not found.")

    rows = (
        await session.execute(
            select(SquadMember, ManagedAccount)
            .join(ManagedAccount, SquadMember.account_id == ManagedAccount.id)
            .where(SquadMember.squad_id == squad.id)
            .order_by(SquadMember.slot_number.asc())
        )
    ).all()
    if len(rows) != 4:
        raise ValueError("Squad must contain exactly 4 members (1 leader + 3 members).")

    sim = MatchSimulation(
        squad_id=squad.id,
        guild_id=guild.id,
        state=SimState.IDLE.value,
        cycle_number=cycle_number,
        cycles_target=cycles_target,
        match_duration_sec=match_duration_sec,
        continuous=continuous,
        simulate_disconnect=simulate_disconnect,
        simulate_inactivity=simulate_inactivity,
    )
    session.add(sim)
    await session.flush()

    state = SimState.IDLE
    state = await _transition(session, sim, squad, state, SimState.SQUAD_CREATED)

    # Validate session expiration & readiness
    now = datetime.now(timezone.utc)
    expired_uids: List[str] = []
    for sm, acc in rows:
        exp_at = acc.session_expires_at
        if exp_at.tzinfo is None:
            exp_at = exp_at.replace(tzinfo=timezone.utc)
        if acc.status in ("disabled", "paused") or exp_at <= now:
            expired_uids.append(acc.account_uid)

    if expired_uids:
        sim.failure_reason = f"Session expired/unavailable for accounts: {', '.join(expired_uids)}"
        state = await _transition(session, sim, squad, state, SimState.IDLE)
        sim.completed_at = datetime.now(timezone.utc)
        await record_activity(session, "simulator", "warning", sim.failure_reason, {"sim_id": sim.id})
        await session.commit()
        return _serialize_sim(sim, recovered=True)

    state = await _transition(session, sim, squad, state, SimState.MEMBERS_READY)
    state = await _transition(session, sim, squad, state, SimState.MATCHMAKING)

    if simulate_inactivity:
        sim.failure_reason = "Member inactivity detected in matchmaking; safely recovered to IDLE."
        state = await _transition(session, sim, squad, state, SimState.IDLE)
        sim.completed_at = datetime.now(timezone.utc)
        await record_activity(session, "simulator", "warning", sim.failure_reason, {"sim_id": sim.id})
        await session.commit()
        return _serialize_sim(sim, recovered=True)

    state = await _transition(session, sim, squad, state, SimState.MATCH_STARTED)
    await asyncio.sleep(max(0.05, min(match_duration_sec, 30.0)))

    if simulate_disconnect:
        sim.failure_reason = "Simulated squad disconnect mid-match; rolled back to IDLE without corrupting state."
        state = await _transition(session, sim, squad, state, SimState.IDLE)
        sim.completed_at = datetime.now(timezone.utc)
        await record_activity(session, "simulator", "warning", sim.failure_reason, {"sim_id": sim.id})
        await session.commit()
        return _serialize_sim(sim, recovered=True)

    state = await _transition(session, sim, squad, state, SimState.MATCH_COMPLETED)

    # Calculate and apply rewards across Player EXP + Guild Activity/Glory/Wars/DogTags
    exp_per_player = 240
    activity_awarded = 180  # 4-player same-guild squad bonus
    glory_awarded = 120
    guild_wars_awarded = 60
    dog_tags_awarded = 32

    participant_uids: List[str] = []
    for _, acc in rows:
        acc.exp += exp_per_player
        acc.level = level_from_exp(acc.exp)
        acc.last_activity_at = datetime.now(timezone.utc)
        participant_uids.append(acc.account_uid)

    guild_res = await apply_guild_match_rewards(
        session,
        guild=guild,
        participant_uids=participant_uids,
        activity_delta=activity_awarded,
        glory_delta=glory_awarded,
        guild_wars_delta=guild_wars_awarded,
        dog_tags_delta=dog_tags_awarded,
    )

    sim.exp_awarded = exp_per_player * 4
    sim.activity_awarded = activity_awarded
    sim.glory_awarded = guild_res["glory_added"]
    sim.dog_tags_awarded = dog_tags_awarded

    state = await _transition(session, sim, squad, state, SimState.REWARDS_CALCULATED)
    state = await _transition(session, sim, squad, state, SimState.IDLE)
    sim.completed_at = datetime.now(timezone.utc)

    await record_activity(
        session,
        "simulator",
        "info",
        (
            f"Squad #{squad.id} cycle {cycle_number}/{cycles_target} completed: "
            f"+{sim.exp_awarded} EXP, +{sim.activity_awarded} Activity, +{sim.glory_awarded} Glory"
        ),
        {"sim_id": sim.id, "data_source": "simulated"},
    )
    await session.commit()
    return _serialize_sim(sim, recovered=False)


def _serialize_sim(sim: MatchSimulation, recovered: bool = False) -> Dict[str, Any]:
    return {
        "id": sim.id,
        "squad_id": sim.squad_id,
        "guild_id": sim.guild_id,
        "state": sim.state,
        "cycle_number": sim.cycle_number,
        "cycles_target": sim.cycles_target,
        "match_duration_sec": sim.match_duration_sec,
        "continuous": sim.continuous,
        "exp_awarded": sim.exp_awarded,
        "activity_awarded": sim.activity_awarded,
        "glory_awarded": sim.glory_awarded,
        "dog_tags_awarded": sim.dog_tags_awarded,
        "failure_reason": sim.failure_reason,
        "recovered": recovered,
        "data_source": "simulated",
        "started_at": sim.started_at.isoformat(),
        "completed_at": sim.completed_at.isoformat() if sim.completed_at else None,
    }


async def run_simulation_background(
    squad_id: int,
    cycles_target: int,
    match_duration_sec: float,
    continuous: bool,
    simulate_disconnect: bool,
    simulate_inactivity: bool,
) -> str:
    """Launch a background simulation task via WorkerManager."""

    async def _job(task_id: str, cancel_event: asyncio.Event) -> None:
        factory = get_session_factory()
        cycle = 1
        while not cancel_event.is_set():
            async with factory() as session:
                await execute_simulation_cycle(
                    session,
                    squad_id=squad_id,
                    cycle_number=cycle,
                    cycles_target=cycles_target if not continuous else cycle,
                    match_duration_sec=match_duration_sec,
                    continuous=continuous,
                    simulate_disconnect=simulate_disconnect,
                    simulate_inactivity=simulate_inactivity,
                )
            if not continuous:
                await worker_manager.update_progress(task_id, (cycle / max(1, cycles_target)) * 100.0)
                if cycle >= cycles_target:
                    break
            else:
                await worker_manager.update_progress(task_id, 50.0, {"cycle": cycle})
            cycle += 1
            await asyncio.sleep(0.1)

    return await worker_manager.spawn(
        task_type="match_simulation",
        name=f"Squad-{squad_id}-Sim",
        coro_factory=_job,
        metadata={"squad_id": squad_id, "continuous": continuous, "cycles_target": cycles_target},
    )
