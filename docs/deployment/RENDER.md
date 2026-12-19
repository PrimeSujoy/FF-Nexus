# Deployment Guide: Render

## Prerequisites
- Render account (`https://dashboard.render.com`) and GitHub repo.

## Step-by-Step Instructions
1. Push repository containing `render.yaml` and `start_cloud.sh`.
2. In Render Dashboard, choose **New -> Blueprint** (or **New -> Web Service**), select your repo.
3. Render reads `render.yaml`:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `sh start_cloud.sh`
   - **Health Check Path**: `/_stcore/health`
4. Add secret environment variables in Render Dashboard (`JWT_SECRET`, `VAULT_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_PASSWORD`, `DATABASE_URL`).

## Limitations & Troubleshooting (Verified)
- **Free Tier**: 512 MB RAM, 0.1 CPU, 750 hours/month, **no persistent disks** on free tier.
- **Sleep Behavior**: Free instances spin down after **15 minutes** of inactivity (~1 min cold wake-up).
- **Workers**: Dedicated Background Worker services require paid Render instances.

## Official Documentation
- https://render.com/docs
