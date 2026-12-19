"""FF Nexus — Streamlit-First Multi-Region Analytics & Isolated Simulation Platform.

Primary entrypoint for local execution (`streamlit run app.py`) and Streamlit Community Cloud.
All user-configurable settings are sourced centrally from `config.py`.
"""

from __future__ import annotations

import asyncio
import json
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Coroutine, Dict, List, Optional, TypeVar

import pandas as pd
import streamlit as st
from sqlalchemy import func, select

from config import CONFIG, validate_config
from backend.accounts.service import (
    create_managed_account,
    export_accounts_safe,
    refresh_account_health,
    serialize_account,
)
from backend.core.cache import cache_store
from backend.core.logging import activity_buffer
from backend.core.metrics import collect_system_metrics
from backend.database.base import check_db_health, get_session_factory, init_db
from backend.database.models import (
    ActivityLog,
    AuditLog,
    BackgroundTaskRecord,
    Guild,
    GuildMember,
    LikeSimulationRun,
    ManagedAccount,
    MatchSimulation,
    Player,
    Region,
    Squad,
    User,
    VirtualGuestAccount,
)
from backend.database.seed import seed_database
from backend.guilds.service import (
    compute_dynamic_guild_level,
    create_guild_record,
    serialize_guild,
)
from backend.likes.service import get_likes_analytics
from backend.likes.simulator import provision_virtual_guests, run_isolated_likes_simulation
from backend.players.progression import calculate_level_progress
from backend.providers.base import DataSource
from backend.providers.registry import get_provider
from backend.security.audit import record_audit
from backend.security.auth import verify_password
from backend.simulator.engine import (
    _serialize_sim,
    execute_simulation_cycle,
    run_simulation_background,
)
from backend.squads.service import create_four_player_squad, serialize_squad
from backend.workers.manager import worker_manager

T = TypeVar("T")
UID_RE = re.compile(r"^\d{6,16}$")


# ---------------------------------------------------------------------------
# Rerun-safe singleton async runtime (prevents duplicate init & worker tasks)
# ---------------------------------------------------------------------------
class NexusRuntime:
    """Singleton background asyncio loop + startup initialization shared across Streamlit reruns."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="ff-nexus-async")
        self._thread.start()
        self.warnings: List[str] = []
        self._initialized = False
        self.initialize_once()

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def run(self, coro: Coroutine[Any, Any, T], timeout: float = 30.0) -> T:
        fut = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return fut.result(timeout=timeout)

    def initialize_once(self) -> None:
        with self._lock:
            if self._initialized:
                return
            self.warnings = validate_config(CONFIG)

            async def _boot() -> None:
                await init_db()
                factory = get_session_factory()
                async with factory() as session:
                    await seed_database(session)
                await cache_store.init()

            self.run(_boot(), timeout=30.0)
            self._initialized = True


@st.cache_resource
def get_runtime() -> NexusRuntime:
    """Instantiate exactly one runtime bridge per Streamlit process."""
    return NexusRuntime()


@st.cache_data(ttl=CONFIG.CACHE_TTL_SECONDS)
def fetch_regions_cached(_runtime_id: int) -> List[Dict[str, Any]]:
    """Cache static regional server metadata across reruns."""
    rt = get_runtime()

    async def _load() -> List[Dict[str, Any]]:
        factory = get_session_factory()
        async with factory() as session:
            regs = (await session.execute(select(Region).order_by(Region.cluster, Region.code))).scalars().all()
            out = []
            for r in regs:
                p_cnt = len((await session.execute(select(Player.id).where(Player.region_code == r.code))).all())
                g_cnt = len((await session.execute(select(Guild.id).where(Guild.region_code == r.code))).all())
                out.append(
                    {
                        "code": r.code,
                        "name": r.name,
                        "cluster": r.cluster,
                        "status": r.status,
                        "editions": ", ".join(json.loads(r.supported_editions_json or "[]")),
                        "shared_infra": r.shared_infra_with,
                        "isolation": r.isolation_policy,
                        "notes": r.notes,
                        "players": p_cnt,
                        "guilds": g_cnt,
                    }
                )
            return out

    return rt.run(_load())


# ---------------------------------------------------------------------------
# UI Helpers & Styling
# ---------------------------------------------------------------------------
def inject_theme() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background: radial-gradient(circle at top right, #141e38 0%, #070a12 48%, #05070d 100%);
        }
        .nexus-card {
            background: rgba(15, 22, 41, 0.72);
            border: 1px solid rgba(56, 189, 248, 0.18);
            border-radius: 14px;
            padding: 1rem 1.25rem;
            margin-bottom: 0.75rem;
        }
        .badge-sim {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 700;
            background: rgba(245, 158, 11, 0.18);
            border: 1px solid rgba(245, 158, 11, 0.45);
            color: #fcd34d;
        }
        .badge-live {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 700;
            background: rgba(16, 185, 129, 0.18);
            border: 1px solid rgba(16, 185, 129, 0.45);
            color: #6ee7b7;
        }
        .badge-unavail {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 700;
            background: rgba(244, 63, 94, 0.18);
            border: 1px solid rgba(244, 63, 94, 0.45);
            color: #fda4af;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_source_badge(source: str) -> None:
    s = (source or "simulated").lower()
    if s == "live_authorized":
        st.markdown('<span class="badge-live">LIVE AUTHORIZED</span>', unsafe_allow_html=True)
    elif s == "unavailable":
        st.markdown('<span class="badge-unavail">UNAVAILABLE</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="badge-sim">SIMULATED DATA</span>', unsafe_allow_html=True)


def authenticate_user(rt: NexusRuntime, username: str, password: str) -> Optional[Dict[str, str]]:
    async def _check() -> Optional[Dict[str, str]]:
        factory = get_session_factory()
        async with factory() as session:
            res = await session.execute(select(User).where(User.username == username.strip()))
            user = res.scalar_one_or_none()
            if user is None or not user.is_active or not verify_password(password, user.password_hash):
                return None
            await record_audit(session, user.username, "streamlit_login", "user", user.username)
            await session.commit()
            return {"username": user.username, "role": user.role}

    return rt.run(_check())


def ensure_auth(rt: NexusRuntime) -> Optional[Dict[str, str]]:
    """Enforce session login + TTL expiration in st.session_state."""
    user = st.session_state.get("auth_user")
    login_ts = st.session_state.get("auth_ts", 0.0)
    ttl_sec = CONFIG.STREAMLIT_SESSION_TTL_MINUTES * 60
    if user and (time.time() - login_ts) > ttl_sec:
        st.session_state.pop("auth_user", None)
        st.session_state.pop("auth_ts", None)
        st.warning("Session expired. Please sign in again.")
        user = None

    if user:
        return user

    st.title(CONFIG.DASHBOARD_TITLE)
    st.caption(
        f"Runtime: `{CONFIG.RUNTIME_ENVIRONMENT}` | Provider: `{CONFIG.DATA_PROVIDER_MODE}`"
    )
    with st.form("nexus_login_form", clear_on_submit=False):
        st.subheader("Sign In to FF Nexus Console")
        uname = st.text_input("Username", value=CONFIG.ADMIN_USERNAME)
        pwd = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign In", type="primary")
        if submitted:
            auth = authenticate_user(rt, uname, pwd)
            if auth:
                st.session_state["auth_user"] = auth
                st.session_state["auth_ts"] = time.time()
                st.rerun()
            else:
                st.error("Invalid username or password.")
    return None


def is_operator_or_admin(user: Dict[str, str]) -> bool:
    return user.get("role") in ("admin", "operator")


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_overview(rt: NexusRuntime) -> None:
    st.header("Platform Overview")
    render_source_badge(CONFIG.DATA_PROVIDER_MODE)

    async def _load() -> Dict[str, Any]:
        factory = get_session_factory()
        async with factory() as session:
            return {
                "regions": (await session.execute(select(func.count(Region.code)))).scalar_one(),
                "players": (await session.execute(select(func.count(Player.id)))).scalar_one(),
                "guilds": (await session.execute(select(func.count(Guild.id)))).scalar_one(),
                "accounts": (await session.execute(select(func.count(ManagedAccount.id)))).scalar_one(),
                "guests": (await session.execute(select(func.count(VirtualGuestAccount.id)))).scalar_one(),
                "squads": (await session.execute(select(func.count(Squad.id)))).scalar_one(),
                "match_sims": (await session.execute(select(func.count(MatchSimulation.id)))).scalar_one(),
                "like_sims": (await session.execute(select(func.count(LikeSimulationRun.id)))).scalar_one(),
                "total_glory": (await session.execute(select(func.coalesce(func.sum(Guild.glory_points), 0)))).scalar_one(),
                "total_exp": (await session.execute(select(func.coalesce(func.sum(MatchSimulation.exp_awarded), 0)))).scalar_one(),
            }

    stats = rt.run(_load())
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Tracked Regions", stats["regions"], "No public REST API")
    c2.metric("Total Guild Glory", f"{stats['total_glory']:,}", f"{stats['guilds']} guilds")
    c3.metric("Managed Accounts", stats["accounts"], f"{stats['guests']} virtual guests")
    c4.metric("Match Simulations", stats["match_sims"], f"{stats['total_exp']:,} EXP simulated")

    chart_df = pd.DataFrame(
        [
            {"Entity": "Regions", "Count": stats["regions"]},
            {"Entity": "Players", "Count": stats["players"]},
            {"Entity": "Accounts", "Count": stats["accounts"]},
            {"Entity": "Guilds", "Count": stats["guilds"]},
            {"Entity": "Squads", "Count": stats["squads"]},
            {"Entity": "Match Sims", "Count": stats["match_sims"]},
            {"Entity": "Like Sims", "Count": stats["like_sims"]},
        ]
    ).set_index("Entity")
    st.subheader("Platform Entity Distribution")
    st.bar_chart(chart_df)

    st.subheader("Recent Activity Feed")
    recent = activity_buffer.list_recent(limit=12)
    if recent:
        st.dataframe(pd.DataFrame(recent), use_container_width=True, hide_index=True)
    else:
        st.info("No runtime activity recorded yet.")


def page_regions(rt: NexusRuntime) -> None:
    st.header("Regional Servers")
    render_source_badge("unavailable")
    st.caption(
        "Official public Free Fire API: Unavailable. Metadata reflects verified regional clusters and edition rules."
    )
    rows = fetch_regions_cached(id(rt))
    clusters = ["ALL"] + sorted({r["cluster"] for r in rows})
    chosen = st.selectbox("Filter Cluster", clusters)
    filtered = rows if chosen == "ALL" else [r for r in rows if r["cluster"] == chosen]
    st.dataframe(pd.DataFrame(filtered), use_container_width=True, hide_index=True)


def page_players(rt: NexusRuntime, user: Dict[str, str]) -> None:
    st.header("Player UID Lookup & EXP Analytics")
    col1, col2, col3 = st.columns([2, 1, 1])
    uid = col1.text_input("Player UID (6-16 digits)", value="9001000001")
    region = col2.selectbox("Region", CONFIG.SUPPORTED_REGIONS, index=CONFIG.SUPPORTED_REGIONS.index(CONFIG.DEFAULT_REGION))
    persist = col3.checkbox("Cache/Save Snapshot", value=True)

    if st.button("Lookup Player", type="primary"):
        if not UID_RE.match(uid.strip()):
            st.error("Player UID must be 6 to 16 numeric digits.")
        else:
            async def _lookup() -> Dict[str, Any]:
                factory = get_session_factory()
                async with factory() as session:
                    provider = get_provider(session)
                    res = await provider.lookup_player(uid.strip(), region)
                    if res.data is None or res.data_source == DataSource.UNAVAILABLE:
                        return {"found": False, "data_source": "unavailable", "message": res.message}
                    d = res.data
                    if persist:
                        existing = (
                            await session.execute(
                                select(Player).where(Player.uid == uid.strip(), Player.region_code == region)
                            )
                        ).scalar_one_or_none()
                        if existing is None:
                            session.add(
                                Player(
                                    uid=uid.strip(),
                                    region_code=region,
                                    nickname=d["nickname"],
                                    level=d["level"],
                                    exp=d["exp"],
                                    current_likes=d["current_likes"],
                                    previous_likes=d["previous_likes"],
                                    guild_uid=d.get("guild_uid"),
                                    guild_name=d.get("guild_name"),
                                    data_source=res.data_source.value,
                                )
                            )
                            await session.commit()
                    return {"found": True, "data_source": res.data_source.value, "message": res.message, **d}

            st.session_state["last_player_lookup"] = rt.run(_lookup())

    res = st.session_state.get("last_player_lookup")
    if res:
        render_source_badge(res.get("data_source", "unavailable"))
        if not res.get("found"):
            st.warning(res.get("message", "Player unavailable"))
        else:
            prog = calculate_level_progress(res["level"], res["exp"])
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Nickname", res["nickname"], f"{res['uid']} ({res['region']})")
            m2.metric("Level", res["level"], f"Next: {prog['next_level']}")
            m3.metric("Cumulative EXP", f"{res['exp']:,}", f"{prog['remaining_exp']:,} left")
            m4.metric("Profile Likes", f"{res['current_likes']:,}", f"{res['current_likes'] - res['previous_likes']:+d}")
            st.progress(min(100, int(prog["progress_pct"])), text=f"{prog['progress_pct']}% toward Level {prog['next_level']}")

    async def _list_players() -> List[Dict[str, Any]]:
        factory = get_session_factory()
        async with factory() as session:
            players = (await session.execute(select(Player).order_by(Player.current_likes.desc()).limit(50))).scalars().all()
            return [
                {
                    "UID": p.uid,
                    "Region": p.region_code,
                    "Nickname": p.nickname,
                    "Level": p.level,
                    "EXP": p.exp,
                    "Likes": p.current_likes,
                    "Guild": p.guild_name or "-",
                    "Source": p.data_source,
                }
                for p in players
            ]

    st.subheader("Tracked Players Directory")
    st.dataframe(pd.DataFrame(rt.run(_list_players())), use_container_width=True, hide_index=True)


def page_likes(rt: NexusRuntime, user: Dict[str, str]) -> None:
    st.header("Profile Likes Analytics & Isolated Guest Sandbox")
    render_source_badge("simulated")
    if not CONFIG.ENABLE_PROFILE_LIKES_SANDBOX:
        st.warning("Profile Likes Sandbox is disabled in config.py.")
        return

    c1, c2 = st.columns(2)
    target_uid = c1.text_input("Target UID", value="9001000001")
    region = c2.selectbox("Region", CONFIG.SUPPORTED_REGIONS, index=CONFIG.SUPPORTED_REGIONS.index(CONFIG.DEFAULT_REGION), key="likes_reg")

    if is_operator_or_admin(user):
        with st.form("likes_sim_form"):
            st.subheader("Run Isolated Virtual Guest Simulation")
            sc1, sc2, sc3, sc4 = st.columns(4)
            req_likes = sc1.number_input("Requested Likes", min_value=1, max_value=CONFIG.SIM_MAX_LIKES_PER_RUN, value=20)
            conc = sc2.number_input("Concurrency", min_value=1, max_value=CONFIG.MAX_LIKES_CONCURRENCY, value=10)
            dup_replays = sc3.number_input("Duplicate Replays", min_value=0, max_value=50, value=3)
            fail_rate = sc4.slider("Failure Rate", min_value=0.0, max_value=0.5, value=0.02, step=0.01)
            if st.form_submit_button("Execute Sandbox Simulation", type="primary"):
                if not UID_RE.match(target_uid.strip()):
                    st.error("Invalid UID.")
                else:
                    async def _run_sim() -> Dict[str, Any]:
                        factory = get_session_factory()
                        async with factory() as session:
                            res = await run_isolated_likes_simulation(
                                session,
                                target_uid=target_uid.strip(),
                                region_code=region,
                                requested_likes=int(req_likes),
                                concurrency=int(conc),
                                rate_limit_per_sec=100,
                                failure_rate=float(fail_rate),
                                allow_duplicate_attempts=int(dup_replays),
                            )
                            await record_audit(session, user["username"], "streamlit_likes_sim", "player", target_uid.strip(), res)
                            await session.commit()
                            return res

                    out = rt.run(_run_sim())
                    st.success(
                        f"Sandbox Run #{out['run_id']}: +{out['accepted_likes']} accepted | "
                        f"{out['duplicate_blocked']} duplicates blocked | {out['failed_count']} failed | {out['duration_ms']} ms"
                    )

    async def _load_likes() -> tuple[Dict[str, Any], List[Dict[str, Any]], int]:
        factory = get_session_factory()
        async with factory() as session:
            analytics = await get_likes_analytics(session, target_uid.strip() or "9001000001", region)
            runs = (await session.execute(select(LikeSimulationRun).order_by(LikeSimulationRun.id.desc()).limit(20))).scalars().all()
            guest_cnt = (await session.execute(select(func.count(VirtualGuestAccount.id)))).scalar_one()
            return analytics, [
                {
                    "Run": r.id,
                    "Target": f"{r.target_uid} ({r.region_code})",
                    "Requested": r.requested_likes,
                    "Accepted": r.accepted_likes,
                    "Duplicates Blocked": r.duplicate_blocked,
                    "Rate Limited": r.rate_limited_count,
                    "Failed": r.failed_count,
                    "Duration (ms)": r.duration_ms,
                }
                for r in runs
            ], guest_cnt

    analytics, runs, guest_cnt = rt.run(_load_likes())
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Current Likes", f"{analytics.get('current_likes', 0):,}")
    m2.metric("Previous Likes", f"{analytics.get('previous_likes', 0):,}")
    m3.metric("Tracked Growth", f"+{analytics.get('growth_total', 0):,}")
    m4.metric("Virtual Guest Pool", guest_cnt)

    if analytics.get("daily_stats"):
        df_daily = pd.DataFrame(analytics["daily_stats"]).set_index("date")
        st.area_chart(df_daily[["max_likes"]])
    if runs:
        st.subheader("Recent Sandbox Runs")
        st.dataframe(pd.DataFrame(runs), use_container_width=True, hide_index=True)


def page_accounts(rt: NexusRuntime, user: Dict[str, str]) -> None:
    st.header("Account Manager (Encrypted Vault)")
    if is_operator_or_admin(user):
        with st.form("add_account_form"):
            st.subheader("Register Managed Account")
            c1, c2, c3, c4, c5 = st.columns(5)
            uid = c1.text_input("Account UID", placeholder="1234567890")
            reg = c2.selectbox("Region", CONFIG.SUPPORTED_REGIONS, key="acc_reg")
            kind = c3.selectbox("Kind", ["simulated", "authorized"])
            secret = c4.text_input("Secret / Token", type="password")
            tag = c5.text_input("Group Tag", value="vanguard-alpha")
            if st.form_submit_button("Add Account", type="primary"):
                if not UID_RE.match(uid.strip()) or len(secret) < 4:
                    st.error("Provide a valid 6-16 digit UID and secret (min 4 chars).")
                else:
                    async def _add() -> None:
                        factory = get_session_factory()
                        async with factory() as session:
                            await create_managed_account(
                                session,
                                account_uid=uid.strip(),
                                region_code=reg,
                                account_kind=kind,
                                secret_value=secret,
                                group_tag=tag,
                                session_ttl_hours=CONFIG.DEFAULT_ACCOUNT_SESSION_TTL_HOURS,
                            )
                            await record_audit(session, user["username"], "streamlit_add_account", "managed_account", uid.strip())
                            await session.commit()

                    try:
                        rt.run(_add())
                        st.success(f"Account {uid.strip()} stored with Fernet encryption.")
                    except Exception as exc:
                        st.error(str(exc))

    kind_filter = st.radio("Filter Record Type", ["all", "simulated", "authorized"], horizontal=True)

    async def _list() -> List[Dict[str, Any]]:
        factory = get_session_factory()
        async with factory() as session:
            stmt = select(ManagedAccount).order_by(ManagedAccount.id.asc())
            if kind_filter != "all":
                stmt = stmt.where(ManagedAccount.account_kind == kind_filter)
            rows = (await session.execute(stmt)).scalars().all()
            for r in rows:
                await refresh_account_health(session, r)
            await session.commit()
            return [serialize_account(r) for r in rows]

    accounts = rt.run(_list())
    if accounts:
        df = pd.DataFrame(accounts)[
            ["id", "account_uid", "account_kind", "region", "nickname", "level", "exp", "status", "health_score", "group_tag"]
        ]
        st.dataframe(df, use_container_width=True, hide_index=True)

    if is_operator_or_admin(user):
        if st.button("Prepare Redacted JSON Export"):
            async def _exp() -> str:
                factory = get_session_factory()
                async with factory() as session:
                    return json.dumps(await export_accounts_safe(session), indent=2)

            st.download_button(
                "Download Redacted Accounts JSON",
                data=rt.run(_exp()),
                file_name="ff_nexus_accounts_redacted.json",
                mime="application/json",
            )


def page_guilds(rt: NexusRuntime, user: Dict[str, str]) -> None:
    st.header("Guild Manager & Guild Glory Tracking")
    render_source_badge("simulated")
    if not CONFIG.ENABLE_GUILD_MODULE:
        st.warning("Guild module is disabled in config.py.")
        return

    async def _load() -> List[Dict[str, Any]]:
        factory = get_session_factory()
        async with factory() as session:
            guilds = (await session.execute(select(Guild).order_by(Guild.glory_points.desc()))).scalars().all()
            return [serialize_guild(g) for g in guilds]

    guilds = rt.run(_load())
    if not guilds:
        st.info("No guilds available.")
        return

    names = {f"{g['name']} ({g['region']})": g for g in guilds}
    sel_label = st.selectbox("Select Guild", list(names.keys()))
    g = names[sel_label]

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Dynamic Guild Level", f"Lvl {g['level']}")
    c2.metric("Activity Points", f"{g['activity_points']:,}", f"Target: {g['weekly_activity_target']:,}")
    c3.metric("Guild Glory", f"{g['glory_points']:,}", f"Today: {g['daily_glory_earned']}/{g['daily_glory_cap']}")
    c4.metric("Guild Wars", f"{g['guild_wars_points']:,}")
    c5.metric("Dog Tags", f"{g['dog_tags_total']:,}")

    if user.get("role") == "admin" and st.button("Run Weekly Monday Level Evaluation"):
        async def _eval() -> int:
            factory = get_session_factory()
            async with factory() as session:
                guild_obj = await session.get(Guild, g["id"])
                assert guild_obj is not None
                guild_obj.level = compute_dynamic_guild_level(guild_obj.activity_points)
                guild_obj.daily_glory_earned = 0
                await record_audit(session, user["username"], "weekly_eval", "guild", guild_obj.guild_uid)
                await session.commit()
                return guild_obj.level

        new_lvl = rt.run(_eval())
        st.success(f"Evaluated Guild Level: {new_lvl}")

    async def _members() -> List[Dict[str, Any]]:
        factory = get_session_factory()
        async with factory() as session:
            rows = (
                await session.execute(
                    select(GuildMember)
                    .where(GuildMember.guild_id == g["id"], GuildMember.is_active.is_(True))
                    .order_by(GuildMember.weekly_activity.desc())
                )
            ).scalars().all()
            return [
                {
                    "UID": m.player_uid,
                    "Nickname": m.nickname,
                    "Role": m.role,
                    "Veteran": m.is_veteran,
                    "Daily Activity": m.daily_activity,
                    "Weekly Activity": m.weekly_activity,
                    "Glory": m.glory_contributed,
                    "Personal Dog Tags": m.personal_dog_tags,
                }
                for m in rows
            ]

    st.subheader("Guild Member Roster")
    st.dataframe(pd.DataFrame(rt.run(_members())), use_container_width=True, hide_index=True)


def page_squads(rt: NexusRuntime) -> None:
    st.header("Four-Player Squad Manager")
    render_source_badge("simulated")

    async def _load() -> List[Dict[str, Any]]:
        factory = get_session_factory()
        async with factory() as session:
            squads = (await session.execute(select(Squad).order_by(Squad.id.asc()))).scalars().all()
            return [await serialize_squad(session, sq) for sq in squads]

    squads = rt.run(_load())
    for sq in squads:
        with st.expander(f"Squad #{sq['id']}: {sq['name']} [{sq['status']}] ({sq['region']})", expanded=True):
            cols = st.columns(4)
            for idx, m in enumerate(sq["members"]):
                cols[idx % 4].markdown(
                    f"""
                    <div class="nexus-card">
                      <b>Slot {m['slot_number']} · {m['role'].upper()}</b><br/>
                      {m['nickname']} (<code>{m['account_uid']}</code>)<br/>
                      Lvl {m['level']} · Status: <b>{m['status']}</b><br/>
                      Ready: <b>{'Yes' if m['is_ready'] else 'No'}</b>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


def page_simulator(rt: NexusRuntime, user: Dict[str, str]) -> None:
    st.header("Four-Player Match Simulation Engine")
    render_source_badge("simulated")
    if not CONFIG.ENABLE_SQUAD_SIMULATOR:
        st.warning("Squad Match Simulator is disabled in config.py.")
        return

    st.code(
        "IDLE -> SQUAD_CREATED -> MEMBERS_READY -> MATCHMAKING -> MATCH_STARTED -> MATCH_COMPLETED -> REWARDS_CALCULATED -> IDLE",
        language="text",
    )

    async def _squads() -> List[Dict[str, Any]]:
        factory = get_session_factory()
        async with factory() as session:
            return [{"id": s.id, "name": s.name} for s in (await session.execute(select(Squad))).scalars().all()]

    squads = rt.run(_squads())
    if is_operator_or_admin(user) and squads:
        with st.form("sim_run_form"):
            c1, c2, c3, c4 = st.columns(4)
            sq_id = c1.selectbox("Squad", [s["id"] for s in squads], format_func=lambda i: next(s["name"] for s in squads if s["id"] == i))
            cycles = c2.number_input("Cycles", min_value=1, max_value=CONFIG.SIM_MAX_CYCLES_PER_RUN, value=1)
            dur = c3.number_input("Duration (sec)", min_value=0.05, max_value=30.0, value=float(CONFIG.SIM_DEFAULT_MATCH_DURATION_SEC))
            mode = c4.selectbox("Fault Injection", ["Normal Cycle", "Simulate Disconnect", "Simulate Inactivity"])
            bg_mode = st.checkbox("Queue as Background Worker Task (rerun-safe)", value=False)
            if st.form_submit_button("Start Match Simulation", type="primary"):
                disc = mode == "Simulate Disconnect"
                inact = mode == "Simulate Inactivity"
                if bg_mode:
                    async def _bg() -> str:
                        return await run_simulation_background(
                            squad_id=int(sq_id),
                            cycles_target=int(cycles),
                            match_duration_sec=float(dur),
                            continuous=False,
                            simulate_disconnect=disc,
                            simulate_inactivity=inact,
                        )

                    tid = rt.run(_bg())
                    st.success(f"Background simulation task spawned: {tid}")
                else:
                    async def _sync() -> List[Dict[str, Any]]:
                        factory = get_session_factory()
                        results = []
                        async with factory() as session:
                            for c in range(1, int(cycles) + 1):
                                results.append(
                                    await execute_simulation_cycle(
                                        session,
                                        squad_id=int(sq_id),
                                        cycle_number=c,
                                        cycles_target=int(cycles),
                                        match_duration_sec=float(dur),
                                        simulate_disconnect=disc,
                                        simulate_inactivity=inact,
                                    )
                                )
                            await record_audit(session, user["username"], "streamlit_match_sim", "squad", str(sq_id))
                            await session.commit()
                        return results

                    res = rt.run(_sync())
                    last = res[-1]
                    if last["recovered"]:
                        st.warning(f"Recovered safely to IDLE: {last['failure_reason']}")
                    else:
                        st.success(
                            f"Completed {len(res)} cycle(s): last cycle +{last['exp_awarded']} EXP, "
                            f"+{last['activity_awarded']} Activity, +{last['glory_awarded']} Glory"
                        )

    async def _history() -> List[Dict[str, Any]]:
        factory = get_session_factory()
        async with factory() as session:
            rows = (await session.execute(select(MatchSimulation).order_by(MatchSimulation.id.desc()).limit(25))).scalars().all()
            return [_serialize_sim(r, bool(r.failure_reason)) for r in rows]

    hist = rt.run(_history())
    if hist:
        st.subheader("Simulation Cycle History")
        st.dataframe(pd.DataFrame(hist), use_container_width=True, hide_index=True)


def page_tasks(rt: NexusRuntime, user: Dict[str, str]) -> None:
    st.header("Background Task Manager")
    st.caption(
        f"Worker Mode: `{CONFIG.WORKER_MODE}` | Max Concurrent Workers: `{CONFIG.MAX_CONCURRENT_WORKERS}`"
    )
    if CONFIG.RUNTIME_ENVIRONMENT == "streamlit_cloud":
        st.info(
            "Streamlit Community Cloud sleeps after 12h inactivity and does not guarantee 24/7 background workers. "
            "For continuous tasks, deploy `worker.py` on a dedicated worker host connected to the same PostgreSQL database."
        )

    async def _tasks() -> List[Dict[str, Any]]:
        factory = get_session_factory()
        async with factory() as session:
            rows = (await session.execute(select(BackgroundTaskRecord).order_by(BackgroundTaskRecord.created_at.desc()).limit(30))).scalars().all()
            return [
                {
                    "ID": r.id,
                    "Type": r.task_type,
                    "Name": r.name,
                    "Status": r.status,
                    "Progress %": r.progress_pct,
                    "Error": r.error_message,
                }
                for r in rows
            ]

    st.metric("Active In-Process Workers", worker_manager.active_count())
    tasks = rt.run(_tasks())
    if tasks:
        st.dataframe(pd.DataFrame(tasks), use_container_width=True, hide_index=True)
        if is_operator_or_admin(user):
            running_ids = [t["ID"] for t in tasks if t["Status"] == "running"]
            if running_ids:
                cid = st.selectbox("Cancel Running Task", running_ids)
                if st.button("Cancel Selected Task"):
                    rt.run(worker_manager.cancel_task(cid))
                    st.warning(f"Cancelled task {cid}")
                    st.rerun()
    else:
        st.info("No background tasks recorded yet.")


def page_logs(rt: NexusRuntime) -> None:
    st.header("Activity & Security Audit Logs")
    tab1, tab2 = st.tabs(["Activity Logs", "Security Audit Trail"])

    async def _load_logs() -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        factory = get_session_factory()
        async with factory() as session:
            act = (await session.execute(select(ActivityLog).order_by(ActivityLog.id.desc()).limit(100))).scalars().all()
            aud = (await session.execute(select(AuditLog).order_by(AuditLog.id.desc()).limit(100))).scalars().all()
            return (
                [{"Time": a.created_at.isoformat(), "Category": a.category, "Level": a.level, "Message": a.message} for a in act],
                [{"Time": a.created_at.isoformat(), "Actor": a.actor_username, "Action": a.action, "Resource": f"{a.resource_type}:{a.resource_id}"} for a in aud],
            )

    act_rows, aud_rows = rt.run(_load_logs())
    with tab1:
        st.dataframe(pd.DataFrame(act_rows), use_container_width=True, hide_index=True)
    with tab2:
        st.dataframe(pd.DataFrame(aud_rows), use_container_width=True, hide_index=True)


def page_health(rt: NexusRuntime) -> None:
    st.header("System Health & Resource Telemetry")
    db_ok, db_ms = rt.run(check_db_health())
    m = collect_system_metrics()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Database", "Healthy" if db_ok else "Degraded", f"{db_ms} ms")
    c2.metric("Process RSS", f"{m['process_rss_mb']} MB", f"Sys Mem {m['system_memory_used_pct']}%")
    c3.metric("Process CPU", f"{m['process_cpu_percent']}%", f"Sys CPU {m['system_cpu_percent']}%")
    c4.metric("Cache Backend", cache_store.mode.upper(), f"Uptime {m['uptime_seconds']}s")

    st.json({"environment": CONFIG.RUNTIME_ENVIRONMENT, "ephemeral_filesystem": CONFIG.IS_EPHEMERAL_FS, **m})


def page_settings(rt: NexusRuntime, user: Dict[str, str]) -> None:
    st.header("Settings & Database Backup / Recovery")
    st.info("All platform parameters are centrally configured in `config.py` and environment secrets.")
    if rt.warnings:
        for w in rt.warnings:
            st.warning(w)

    st.json(
        {
            "APP_NAME": CONFIG.APP_NAME,
            "APP_VERSION": CONFIG.APP_VERSION,
            "APP_ENV": CONFIG.APP_ENV,
            "RUNTIME_ENVIRONMENT": CONFIG.RUNTIME_ENVIRONMENT,
            "DATA_PROVIDER_MODE": CONFIG.DATA_PROVIDER_MODE,
            "DATABASE_BACKEND": "PostgreSQL" if "postgres" in CONFIG.DATABASE_URL else "SQLite",
            "CACHE_BACKEND": cache_store.mode,
            "WORKER_MODE": CONFIG.WORKER_MODE,
            "MAX_CONCURRENT_WORKERS": CONFIG.MAX_CONCURRENT_WORKERS,
            "TELEGRAM_BOT_ENABLED": CONFIG.TELEGRAM_BOT_ENABLED,
            "FEATURE_TOGGLES": {
                "profile_likes_sandbox": CONFIG.ENABLE_PROFILE_LIKES_SANDBOX,
                "guild_module": CONFIG.ENABLE_GUILD_MODULE,
                "squad_simulator": CONFIG.ENABLE_SQUAD_SIMULATOR,
            },
        }
    )

    if user.get("role") == "admin":
        st.subheader("Portable Database Backup (Redacted)")
        async def _backup() -> str:
            factory = get_session_factory()
            async with factory() as session:
                guilds = [serialize_guild(g) for g in (await session.execute(select(Guild))).scalars().all()]
                accounts = await export_accounts_safe(session)
                sims = [_serialize_sim(s) for s in (await session.execute(select(MatchSimulation).limit(200))).scalars().all()]
                return json.dumps(
                    {
                        "exported_at": datetime.now(timezone.utc).isoformat(),
                        "guilds": guilds,
                        "accounts_redacted": accounts,
                        "match_simulations": sims,
                    },
                    indent=2,
                )

        st.download_button(
            "Download Portable JSON Backup",
            data=rt.run(_backup()),
            file_name="ff_nexus_backup.json",
            mime="application/json",
        )


# ---------------------------------------------------------------------------
# App Entrypoint
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(
        page_title=CONFIG.DASHBOARD_TITLE,
        page_icon=CONFIG.DASHBOARD_PAGE_ICON,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_theme()
    rt = get_runtime()

    user = ensure_auth(rt)
    if user is None:
        return

    with st.sidebar:
        st.title("FF NEXUS")
        st.caption(f"User: `{user['username']}` ({user['role']})")
        st.caption(f"Env: `{CONFIG.RUNTIME_ENVIRONMENT}` | Cache: `{cache_store.mode}`")
        if CONFIG.IS_EPHEMERAL_FS and "sqlite" in CONFIG.DATABASE_URL:
            st.warning("Ephemeral filesystem detected: use PostgreSQL for persistent data.")

        pages = [
            "Overview",
            "Regional Servers",
            "Player Lookup",
            "Profile Likes Analytics",
            "Account Manager",
            "Guild Manager",
            "Squad Manager",
            "Match Simulator",
            "Task Manager",
            "Activity Logs",
            "System Health",
            "Settings",
        ]
        choice = st.radio("Navigation", pages, label_visibility="collapsed")
        st.divider()
        if st.button("Sign Out", use_container_width=True):
            st.session_state.pop("auth_user", None)
            st.session_state.pop("auth_ts", None)
            st.rerun()

    if choice == "Overview":
        page_overview(rt)
    elif choice == "Regional Servers":
        page_regions(rt)
    elif choice == "Player Lookup":
        page_players(rt, user)
    elif choice == "Profile Likes Analytics":
        page_likes(rt, user)
    elif choice == "Account Manager":
        page_accounts(rt, user)
    elif choice == "Guild Manager":
        page_guilds(rt, user)
    elif choice == "Squad Manager":
        page_squads(rt)
    elif choice == "Match Simulator":
        page_simulator(rt, user)
    elif choice == "Task Manager":
        page_tasks(rt, user)
    elif choice == "Activity Logs":
        page_logs(rt)
    elif choice == "System Health":
        page_health(rt)
    elif choice == "Settings":
        page_settings(rt, user)


if __name__ == "__main__":
    main()
