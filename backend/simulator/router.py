"""Match simulator REST endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.base import get_db
from backend.database.models import MatchSimulation
from backend.security.audit import record_audit
from backend.security.auth import get_current_user, require_roles
from backend.simulator.engine import (
    _serialize_sim,
    execute_simulation_cycle,
    run_simulation_background,
)

router = APIRouter(prefix="/simulator", tags=["Match Simulator"])


class StartSimulationRequest(BaseModel):
    squad_id: int
    cycles: int = Field(1, ge=1, le=100)
    match_duration_sec: float = Field(0.5, ge=0.05, le=30.0)
    continuous: bool = False
    simulate_disconnect: bool = False
    simulate_inactivity: bool = False
    background: bool = True


@router.post("/start")
async def start_simulation(
    body: StartSimulationRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    """Run an isolated 4-player squad simulation (synchronously for 1 cycle or as a background worker)."""
    try:
        if body.background:
            task_id = await run_simulation_background(
                squad_id=body.squad_id,
                cycles_target=body.cycles,
                match_duration_sec=body.match_duration_sec,
                continuous=body.continuous,
                simulate_disconnect=body.simulate_disconnect,
                simulate_inactivity=body.simulate_inactivity,
            )
            await record_audit(
                db,
                user["username"],
                "start_simulation_bg",
                "squad",
                str(body.squad_id),
                {"task_id": task_id, "continuous": body.continuous},
            )
            await db.commit()
            return {"status": "started", "task_id": task_id, "squad_id": body.squad_id}

        res = await execute_simulation_cycle(
            db,
            squad_id=body.squad_id,
            cycle_number=1,
            cycles_target=1,
            match_duration_sec=body.match_duration_sec,
            continuous=False,
            simulate_disconnect=body.simulate_disconnect,
            simulate_inactivity=body.simulate_inactivity,
        )
        await record_audit(
            db, user["username"], "run_simulation_sync", "squad", str(body.squad_id), {"sim_id": res["id"]}
        )
        await db.commit()
        return {"status": "completed", "simulation": res}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/runs")
async def list_simulation_runs(
    limit: int = Query(30, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    rows = (
        await db.execute(select(MatchSimulation).order_by(MatchSimulation.id.desc()).limit(limit))
    ).scalars().all()
    return {"runs": [_serialize_sim(r, recovered=bool(r.failure_reason)) for r in rows]}
