# Deployment Guide: Railway

## Prerequisites
- Railway account (`https://railway.com`) and GitHub repository.

## Step-by-Step Instructions
1. Create a new Railway project from your GitHub repo (`railway.json` + `Dockerfile` are detected automatically).
2. Add a **PostgreSQL** service inside the project and link `DATABASE_URL` to your `ff-nexus` service.
3. Configure Variables (`APP_ENV=production`, `JWT_SECRET`, `VAULT_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_PASSWORD`).
4. (Optional) Add a second service from the same repo overriding start command to `python worker.py` for continuous background simulation workers.
5. Railway validates `/_stcore/health` before routing live traffic.

## Pricing & Limitations (Verified)
- **Free / Hobby**: Free tier offers $1/mo credit; Hobby plan has a $5/mo minimum spend floor; metered per second ($20/vCPU-mo, $10/GB RAM-mo).
- **Persistent Volumes**: Available (~$0.15/GB-mo) if needed, though linked Railway PostgreSQL is preferred.

## Official Documentation
- https://docs.railway.com
