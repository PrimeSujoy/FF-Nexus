# FF Nexus — Streamlit-First Free Fire Multi-Region Analytics & Simulation Platform

FF Nexus is a modular, lightweight, security-hardened analytics, encrypted account vault, Guild System 2.0 progression, 4-player squad simulation, and administration platform built primarily with **Python + Streamlit** for instant local Windows execution and **Streamlit Community Cloud** deployment.

> **Central Configuration**: Edit **`config.py`** — the single centralized configuration file for all application, database, simulation, worker, security, and hosting settings. Sensitive secrets are loaded via environment variables or `.streamlit/secrets.toml`.

---

## Quick Start on Windows (Recommended)

### Automated (Batch Scripts)
```cmd
cd /d "D:\New folder\FF-Nexus"
.\setup.bat
.\test.bat
.\start.bat
```
*(Note: Use `cd /d` when switching from `C:` to `D:` in Windows CMD, and use `.\start.bat` because plain `start.bat` can be parsed by CMD as its built-in `start` command.)*

### Manual Windows CMD
```cmd
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Open `http://127.0.0.1:8501` and sign in (`admin` / `ChangeMeAdmin!2026` by default — override via environment variables or `.streamlit/secrets.toml` in production).

### Optional Standalone Background Worker
On platforms that support persistent workers (Windows/Linux/VPS/Docker/Railway/Fly.io):
```cmd
venv\Scripts\python.exe worker.py
```

---

## Architecture Summary

- **`app.py`**: Rerun-safe Streamlit dashboard (12 views: Overview, Regional Servers, Player Lookup, Profile Likes Analytics & Isolated Sandbox, Account Manager, Guild Manager, Squad Manager, Match Simulator, Task Manager, Activity Logs, System Health, Settings & Portable DB Backup).
- **`config.py`**: Single user-editable central configuration + startup validator + automatic environment detection (`local`, `streamlit_cloud`, `docker`, `managed_cloud`).
- **`worker.py`**: Standalone async background task processor with duplicate-claim prevention and graceful shutdown.
- **`backend/`**: Modular SQLAlchemy 2.0 Async ORM (SQLite local / PostgreSQL cloud), Fernet credential vault, PBKDF2 + HS256 JWT + RBAC, Guild System 2.0 engine, 4-player squad simulator, and optional FastAPI API (`backend/main.py`).
- **`telegram-bot/`**: Optional Python Telegram bot with 12 commands, inline keyboards, UID validation, rate limits, and admin ACL.

---

## Deployment Guides & Hosting Research

- [Hosting Research](docs/HOSTING_RESEARCH.md)
- [Hosting Comparison](docs/HOSTING_COMPARISON.md)
- Platform Guides (`docs/deployment/`):
  - [Local Windows](docs/deployment/LOCAL_WINDOWS.md) · [Local Linux](docs/deployment/LOCAL_LINUX.md)
  - [Streamlit Community Cloud](docs/deployment/STREAMLIT.md) · [Hugging Face Spaces](docs/deployment/HUGGINGFACE.md)
  - [Heroku](docs/deployment/HEROKU.md) · [Koyeb](docs/deployment/KOYEB.md) · [Render](docs/deployment/RENDER.md) · [Orkestr](docs/deployment/ORKESTR.md)
  - [Railway](docs/deployment/RAILWAY.md) · [Fly.io](docs/deployment/FLY_IO.md) · [Google Cloud Run](docs/deployment/GOOGLE_CLOUD_RUN.md)
  - [Oracle Cloud (OCI)](docs/deployment/ORACLE_CLOUD.md) · [AWS](docs/deployment/AWS.md) · [Azure](docs/deployment/AZURE.md) · [DigitalOcean](docs/deployment/DIGITALOCEAN.md) · [Docker / VPS](docs/deployment/DOCKER.md)

## Core Documentation

- [Source Code Analysis](docs/SOURCE_CODE_ANALYSIS.md)
- [Regional Server Research](docs/REGIONAL_SERVER_RESEARCH.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Security Review](docs/SECURITY_REVIEW.md)
- [Test Report](docs/TEST_REPORT.md)
- [Known Issues](docs/KNOWN_ISSUES.md)
