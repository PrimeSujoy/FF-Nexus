# Deployment Guide: Self-Hosted Linux VPS & Generic Docker

This guide covers **Self-Hosted Linux VPS** (Ubuntu/Debian) and any **Generic Docker-compatible hosting platform**.

## Option A: Docker Compose (Recommended for VPS & Production)
1. Install Docker Engine & Docker Compose plugin.
2. Copy `.env.example` to `.env` and replace `JWT_SECRET`, `VAULT_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_PASSWORD`, `BOOTSTRAP_OPERATOR_PASSWORD`, and `POSTGRES_PASSWORD`.
3. Launch Streamlit + Worker + PostgreSQL + Redis:
   ```bash
   docker compose up -d --build
   ```
4. Optional FastAPI REST API + Telegram Bot:
   ```bash
   docker compose --profile api --profile bot up -d --build
   ```
5. Put Caddy or Nginx in front of port `8501` with WebSocket headers (`Upgrade`, `Connection "upgrade"`).

## Option B: Single Container (`Dockerfile`)
```bash
docker build -t ff-nexus:latest .
docker run -d -p 8501:8501 -e PORT=8501 -e APP_ENV=production \
  -e JWT_SECRET="<32+chars>" -e VAULT_ENCRYPTION_KEY="<fernet-key>" \
  -e BOOTSTRAP_ADMIN_PASSWORD="<strong-pwd>" \
  -v ff_nexus_data:/app/data --name ff-nexus ff-nexus:latest
```

## Option C: Native Linux `systemd` (No Docker)
1. Install Python 3.11+ and run `scripts/setup_linux.sh`.
2. Create two `systemd` units: `ff-nexus-web.service` (`streamlit run app.py --server.address=127.0.0.1 --server.port=8501`) and `ff-nexus-worker.service` (`python worker.py`).
