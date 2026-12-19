# Deployment Guide: DigitalOcean

## Prerequisites
- DigitalOcean account (`https://cloud.digitalocean.com`).

## Option A: App Platform (Managed Containers, $5–$10/mo)
1. Create a new App from your GitHub repo (`Dockerfile` auto-detected).
2. Set HTTP port `8501`, health check `/_stcore/health`, and environment secrets (`APP_ENV=production`, `JWT_SECRET`, `VAULT_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_PASSWORD`, `DATABASE_URL`).
3. Add a **Worker** component ($5/mo+ for 512 MiB shared) running `python worker.py` and attach DigitalOcean Managed PostgreSQL.

## Option B: Droplet ($4–$6/mo)
1. Create an Ubuntu Droplet with Docker pre-installed.
2. Clone repository, configure `.env`, and run `docker compose up -d --build`.
3. Configure UFW firewall and Caddy/Nginx reverse proxy for HTTPS.

## Official Documentation
- https://docs.digitalocean.com/products/app-platform/
