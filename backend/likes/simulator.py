"""Isolated local simulation environment for virtual guest accounts & concurrent like events.

All simulated accounts and events remain strictly inside the local FF Nexus database.
No requests are ever sent to production game servers.
"""

from __future__ import annotations

import asyncio
import hashlib
import random
import time
from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.models import (
    LikeSimulationEvent,
    LikeSimulationRun,
    Player,
    PlayerLikesHistory,
    VirtualGuestAccount,
)
from backend.regions.catalog import normalize_region_code
from backend.security.audit import record_activity


async def provision_virtual_guests(
    session: AsyncSession,
    region_code: str,
    count: int,
) -> List[VirtualGuestAccount]:
    """Create isolated virtual guest accounts with unique identities in the local sandbox."""
    clean_region = normalize_region_code(region_code)
    existing_count = (
        await session.execute(select(func.count(VirtualGuestAccount.id)))
    ).scalar_one()

    created: List[VirtualGuestAccount] = []
    for idx in range(count):
        seq = existing_count + idx + 1
        guest_uid = f"88{seq:08d}"
        identity_hash = hashlib.sha256(f"sim:{clean_region}:{guest_uid}".encode()).hexdigest()
        guest = VirtualGuestAccount(
            guest_uid=guest_uid,
            identity_hash=identity_hash,
            region_code=clean_region,
            status="ready",
            likes_sent_count=0,
        )
        session.add(guest)
        created.append(guest)
    await session.flush()
    return created


async def run_isolated_likes_simulation(
    session: AsyncSession,
    target_uid: str,
    region_code: str,
    requested_likes: int,
    concurrency: int = 10,
    rate_limit_per_sec: int = 25,
    failure_rate: float = 0.02,
    allow_duplicate_attempts: int = 0,
) -> Dict[str, Any]:
    """Simulate concurrent virtual guest like requests with duplicate, rate-limit, and error modeling."""
    clean_region = normalize_region_code(region_code)
    t_start = time.perf_counter()

    # Ensure target simulated player exists
    p_res = await session.execute(
        select(Player).where(Player.uid == target_uid, Player.region_code == clean_region)
    )
    player = p_res.scalar_one_or_none()
    if player is None:
        player = Player(
            uid=target_uid,
            region_code=clean_region,
            nickname=f"Sim_{clean_region}_{target_uid[-4:]}",
            level=15,
            exp=13000,
            current_likes=100,
            previous_likes=100,
            data_source="simulated",
        )
        session.add(player)
        await session.flush()

    # Ensure enough virtual guests exist in region
    g_res = await session.execute(
        select(VirtualGuestAccount)
        .where(VirtualGuestAccount.region_code == clean_region, VirtualGuestAccount.status != "retired")
        .order_by(VirtualGuestAccount.id.asc())
    )
    guests = list(g_res.scalars().all())

    # Identify guests that already successfully liked this target in previous runs
    prior_res = await session.execute(
        select(LikeSimulationEvent.guest_uid).where(
            LikeSimulationEvent.target_uid == target_uid,
            LikeSimulationEvent.region_code == clean_region,
            LikeSimulationEvent.event_status == "accepted",
        )
    )
    already_liked = set(prior_res.scalars().all())
    fresh_guests = [g for g in guests if g.guest_uid not in already_liked]

    needed_new = max(0, requested_likes - len(fresh_guests))
    if needed_new > 0:
        new_guests = await provision_virtual_guests(session, clean_region, needed_new)
        fresh_guests.extend(new_guests)

    selected_guests = fresh_guests[:requested_likes]
    if allow_duplicate_attempts > 0 and selected_guests:
        # Deliberately replay some already-selected guests to exercise duplicate detection
        for i in range(min(allow_duplicate_attempts, len(selected_guests))):
            selected_guests.append(selected_guests[i])

    run = LikeSimulationRun(
        target_uid=target_uid,
        region_code=clean_region,
        requested_likes=requested_likes,
        concurrency=concurrency,
        status="running",
    )
    session.add(run)
    await session.flush()

    sem = asyncio.Semaphore(max(1, concurrency))
    lock = asyncio.Lock()
    rng = random.Random(f"{run.id}:{target_uid}")
    window_tokens = rate_limit_per_sec
    last_refill = time.perf_counter()

    accepted = 0
    duplicate_blocked = 0
    rate_limited = 0
    failed = 0
    seen_in_run = set(already_liked)
    events: List[LikeSimulationEvent] = []

    async def _simulate_one(guest: VirtualGuestAccount) -> None:
        nonlocal accepted, duplicate_blocked, rate_limited, failed, window_tokens, last_refill
        async with sem:
            await asyncio.sleep(0.001)  # non-blocking async yield
            async with lock:
                now = time.perf_counter()
                if now - last_refill >= 1.0:
                    window_tokens = rate_limit_per_sec
                    last_refill = now

                if guest.guest_uid in seen_in_run:
                    status = "duplicate"
                    duplicate_blocked += 1
                elif window_tokens <= 0:
                    status = "rate_limited"
                    rate_limited += 1
                    guest.status = "cooldown"
                elif rng.random() < failure_rate:
                    status = "failed"
                    failed += 1
                else:
                    window_tokens -= 1
                    status = "accepted"
                    accepted += 1
                    seen_in_run.add(guest.guest_uid)
                    guest.likes_sent_count += 1
                    guest.status = "active"
                    guest.last_active_at = datetime.now(timezone.utc)

                events.append(
                    LikeSimulationEvent(
                        run_id=run.id,
                        guest_uid=guest.guest_uid,
                        target_uid=target_uid,
                        region_code=clean_region,
                        event_status=status,
                    )
                )

    await asyncio.gather(*[_simulate_one(g) for g in selected_guests])

    session.add_all(events)
    duration_ms = round((time.perf_counter() - t_start) * 1000, 2)
    run.accepted_likes = accepted
    run.duplicate_blocked = duplicate_blocked
    run.rate_limited_count = rate_limited
    run.failed_count = failed
    run.duration_ms = duration_ms
    run.status = "completed"

    if accepted > 0:
        player.previous_likes = player.current_likes
        player.current_likes += accepted
        player.last_synced_at = datetime.now(timezone.utc)
        session.add(
            PlayerLikesHistory(
                player_id=player.id,
                likes_count=player.current_likes,
                delta=accepted,
                source="simulated",
            )
        )

    await record_activity(
        session,
        category="likes_sim",
        level="info",
        message=(
            f"Isolated likes simulation #{run.id} for {target_uid} ({clean_region}): "
            f"+{accepted} accepted, {duplicate_blocked} duplicates, {rate_limited} rate-limited, {failed} failed"
        ),
        context={"run_id": run.id, "data_source": "simulated"},
    )
    await session.commit()

    return {
        "run_id": run.id,
        "target_uid": target_uid,
        "region": clean_region,
        "requested_likes": requested_likes,
        "accepted_likes": accepted,
        "duplicate_blocked": duplicate_blocked,
        "rate_limited_count": rate_limited,
        "failed_count": failed,
        "new_total_likes": player.current_likes,
        "duration_ms": duration_ms,
        "data_source": "simulated",
        "sandbox_isolated": True,
    }
