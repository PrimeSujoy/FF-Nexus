# Deployment Guide: Orkestr (`orkestr.eu`)

## Prerequisites
- Orkestr account (`https://orkestr.eu` / `https://orkestr.run`) and connected Git repository.

## Step-by-Step Instructions
1. Connect your GitHub/GitLab/Bitbucket/Codeberg repo in the Orkestr dashboard.
2. Select **Dockerfile** deployment (uses root `Dockerfile` + `start_cloud.sh`).
3. Provision a managed PostgreSQL (and optional Redis) add-on inside Orkestr and bind `DATABASE_URL` / `REDIS_URL`.
4. Set required secrets (`APP_ENV=production`, `JWT_SECRET`, `VAULT_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_PASSWORD`).
5. Deploy to get a live `*.orkestr.run` HTTPS endpoint.

## Platform Specs & Limitations (Verified)
- **Free Tier (€0)**: 1 App (0.25 vCPU, 512 MB RAM, 1 GB disk; sleeps after 30 min idle), 1 managed DB (~256–512 MB), 300 build min/mo, 100 GB bandwidth/mo.
- **Pro Plan (~€15/seat/mo)**: Persistent always-on app + managed Postgres/Redis + background workers/cron jobs.
- **Ports**: Orkestr proxies HTTPS traffic to `$PORT`, which `start_cloud.sh` binds automatically.

## Official Documentation
- https://orkestr.eu / https://orkestr.run
