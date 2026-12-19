# FF Nexus System Architecture (Streamlit-First)

## 1. Architectural Principles

1. **Streamlit-First Entrypoint**: `app.py` serves the complete 12-view dark-mode administration and analytics console using Python + Streamlit (`streamlit run app.py`). No separate Node.js/React build is required.
2. **Single Central Configuration (`config.py`)**: All 19 configuration categories (application, admin, Telegram, regions, accounts, API, database, simulation, workers, concurrency, sessions, retries, timeouts, logging, security, dashboard, hosting, feature toggles, debug) live in `config.py`. Secrets resolve from environment variables or `.streamlit/secrets.toml` (`st.secrets`).
3. **Rerun-Safe Runtime & Duplicate Worker Prevention**: `app.py` caches a single `NexusRuntime` via `@st.cache_resource` hosting one background `asyncio` loop thread, one-time DB seeding, and `WorkerManager` task tracking; `worker.py` claims queued DB tasks atomically so Streamlit reruns or multi-worker setups never duplicate work.
4. **Provider-Based Isolation**: All player/guild lookups pass through `GameDataProvider` (`SimulatedDataProvider` by default, optional `AuthorizedExternalProvider`). Every screen and response labels data explicitly as `SIMULATED DATA`, `LIVE AUTHORIZED`, or `UNAVAILABLE`.
5. **Portable Persistence**: Async SQLAlchemy 2.0 supports local SQLite (`data/ff_nexus.db`) automatically and PostgreSQL (`DATABASE_URL`) on cloud platforms with ephemeral filesystems.

---

## 2. High-Level Architecture Diagram

```mermaid
flowchart LR
    Browser["Web Browser / Streamlit UI"] -->|WebSockets + HTTP| ST["app.py (Streamlit 12-Page Console)"]
    TG["telegram-bot/bot.py (12 Commands)"] -->|JWT REST| API["backend/main.py (Optional FastAPI)"]

    ST -->|@st.cache_resource NexusRuntime| Services["Domain Services (backend/)"]
    API --> Services
    WRK["worker.py (Standalone Worker)"] --> Services

    subgraph Services["Modular Domain Services"]
        Cfg["config.py (Central Config + Validation)"]
        Sec["Security (Fernet Vault, PBKDF2, JWT, RBAC, Audit)"]
        Reg["Regions Catalog (16 Regions)"]
        Ply["Players & EXP Engine"]
        Lik["Likes Analytics & Virtual Guest Sandbox"]
        Acc["Account Manager (Simulated vs Authorized)"]
        Gld["Guild System 2.0 (Glory/Activity/Wars/DogTags)"]
        Sqd["4-Player Squad Manager"]
        Sim["8-State Match Simulator"]
    end

    Services --> Prov["Provider Registry"]
    Prov -->|Default| SimProv["SimulatedDataProvider"]
    Prov -->|Optional Env| AuthProv["AuthorizedExternalProvider"]

    Services --> DB[("SQLite (local) / PostgreSQL (cloud)")]
    Services --> Cache["HybridCache (Redis or In-Memory TTL)"]
```

---

## 3. Match Simulation State Machine

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> SQUAD_CREATED: Form 4-player guild squad
    SQUAD_CREATED --> MEMBERS_READY: Validate readiness & sessions
    MEMBERS_READY --> MATCHMAKING: Queue simulated match
    MATCHMAKING --> MATCH_STARTED: Match allocated
    MATCHMAKING --> IDLE: Cancelled / Session expired
    MATCH_STARTED --> MATCH_COMPLETED: Duration elapsed
    MATCH_STARTED --> IDLE: Disconnect / Inactivity recovery
    MATCH_COMPLETED --> REWARDS_CALCULATED: Apply Player EXP, Guild Activity, Glory, Dog Tags
    REWARDS_CALCULATED --> IDLE: Cycle complete
```
