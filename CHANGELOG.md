# Changelog

## [1.0.0] - 2026-12-12
### Added
- **Phase 0 & 1 Research**: Complete audit of `GUILD-GLORY-SRC.zip` (`docs/SOURCE_CODE_ANALYSIS.md`) and regional/guild mechanics research (`docs/REGIONAL_SERVER_RESEARCH.md`).
- **Backend (`backend/`)**: Modular FastAPI platform with SQLAlchemy 2.0 Async ORM, Alembic migrations, Fernet credential vault, PBKDF2 + JWT + RBAC auth, sliding-window rate limiter, 16-region catalog, EXP progression engine, isolated virtual-guest profile likes simulator, Guild System 2.0 tracker, 4-player squad manager, 8-state match simulator, asyncio `WorkerManager`, and `/ws/live` WebSocket telemetry.
- **Frontend (`frontend/`)**: 12-page Next.js + TypeScript + Tailwind CSS + Framer Motion + Recharts dark gaming administrative dashboard.
- **Telegram Bot (`telegram-bot/`)**: Async bot with all 12 commands, inline keyboards, UID validation, rate limiting, and admin ACL.
- **Deployment & Tooling**: `docker-compose.yml`, service Dockerfiles, Windows/Linux setup scripts, automated `pytest` suite, and local ASGI benchmark script.
