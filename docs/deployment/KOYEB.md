# Deployment Guide: Koyeb

## Prerequisites
- Koyeb account (`https://app.koyeb.com`) and GitHub repository.

## Step-by-Step Instructions
1. Create a new **Web Service** on Koyeb connected to your GitHub repo.
2. Choose **Docker** builder (uses root `Dockerfile`).
3. Set environment variables (`APP_ENV=production`, `JWT_SECRET`, `VAULT_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_PASSWORD`, `DATABASE_URL`).
4. Set exposed port to `8501` (or match `PORT`) and Health Check path `/_stcore/health`.
5. Deploy!

## Platform Specs & Limitations (Verified)
- **Free Tier**: 512 MB RAM, 0.1 vCPU, 2 GB SSD.
- **Sleeping**: Sleeps after **1 hour** idle (1–5s wake-up). Active Streamlit WebSocket connections keep the service awake.
- **Database / Workers**: Ephemeral local disk on free tier; use external PostgreSQL. Keep `MAX_CONCURRENT_WORKERS=2` in `config.py` to stay within 512 MB RAM.

## Official Documentation
- https://www.koyeb.com/docs
