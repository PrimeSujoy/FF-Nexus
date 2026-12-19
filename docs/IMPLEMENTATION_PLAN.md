# FF Nexus Implementation Plan

## Phases & Milestones

- **Phase 0 (Completed)**: Full recursive audit of `GUILD-GLORY-SRC.zip`, security & bug inventory, identification of reusable `EXP_TABLE` and missing artifacts (`docs/SOURCE_CODE_ANALYSIS.md`).
- **Phase 1 (Completed)**: Free Fire regional infrastructure & Guild System 2.0 mechanics research (`docs/REGIONAL_SERVER_RESEARCH.md`).
- **Phase 2 (Current)**: System architecture, ER schema, API design, and project scaffolding (`docs/ARCHITECTURE.md`, `docs/DATABASE_SCHEMA.md`).
- **Phase 3 — Core Backend**:
  - `backend/core/`: Pydantic config, structured logging, psutil/stdlib metrics, Redis-optional cache/pubsub.
  - `backend/security/`: Fernet vault, PBKDF2 password hashing, JWT HS256, RBAC (`admin`, `operator`, `viewer`), rate limiter, audit logging.
  - `backend/database/`: Async SQLAlchemy models, SQLite/PostgreSQL engine, Alembic setup, idempotent seed.
  - `backend/providers/`: `GameDataProvider`, `SimulatedDataProvider`, `AuthorizedExternalProvider`.
- **Phase 4 — Players, Regions & Profile Likes**:
  - `backend/regions/`: 16-region catalog & compatibility matrix.
  - `backend/players/`: UID lookup, `EXP_TABLE` progression engine, caching, history.
  - `backend/likes/`: Growth analytics, duplicate detection, isolated virtual guest pool & concurrent like simulation runner.
- **Phase 5 — Accounts, Guilds, Squads & Match Simulator**:
  - `backend/accounts/`: Encrypted credential storage, simulated vs authorized isolation, health/expiry, JSON import/export.
  - `backend/guilds/`: Guild Glory, Activity Points, Dynamic Level, Guild Wars, Dog Tags, daily/weekly contributions.
  - `backend/squads/` & `backend/simulator/`: 4-player same-guild squad management + full 8-state match simulation machine with failure/disconnect/expiry recovery.
  - `backend/workers/` & `backend/api/`: Background task runner, WebSocket `/ws/live`, overview & logs.
- **Phase 6 — Frontend Dashboard (Next.js)**:
  - Dark gaming UI with glassmorphism, sidebar navigation, Framer Motion transitions, Recharts analytics, WebSocket live updates, and all 12 required pages.
- **Phase 7 — Telegram Bot**:
  - Python async bot supporting `/start`, `/help`, `/player`, `/likes`, `/guild`, `/glory`, `/squad`, `/servers`, `/stats`, `/simulation`, `/status`, `/admin`, inline keyboards, rate limits, and RBAC.
- **Phase 8 — Testing & Verification**:
  - Pytest unit, integration, security (auth/RBAC/vault/injection), and local concurrency/load benchmarks (`tests/`, `scripts/benchmark_local.py`).
  - Next.js TypeScript check & production build verification.
- **Phase 9 — Deployment & Final Docs**:
  - `docker-compose.yml`, backend/frontend/bot Dockerfiles, `.env.example`, `scripts/setup_windows.ps1`, `scripts/setup_linux.sh`, and complete docs (`API_DOCUMENTATION.md`, `SECURITY_REVIEW.md`, `TEST_REPORT.md`, `KNOWN_ISSUES.md`, `README.md`, `CHANGELOG.md`).
