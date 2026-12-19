# Deployment Guide: Google Cloud Run

## Prerequisites
- Google Cloud account with billing enabled and `gcloud` CLI installed.

## Step-by-Step Instructions
1. Build and push container via Cloud Build:
   ```bash
   gcloud builds submit --tag gcr.io/YOUR_PROJECT/ff-nexus
   ```
2. Deploy with **60-minute WebSocket timeout** and **Session Affinity** (required for Streamlit):
   ```bash
   gcloud run deploy ff-nexus \
     --image gcr.io/YOUR_PROJECT/ff-nexus \
     --platform managed \
     --region asia-southeast1 \
     --port 8501 \
     --timeout 3600 \
     --session-affinity \
     --memory 1Gi \
     --allow-unauthenticated \
     --set-env-vars APP_ENV=production \
     --set-secrets JWT_SECRET=ff-jwt:latest,VAULT_ENCRYPTION_KEY=ff-vault:latest,BOOTSTRAP_ADMIN_PASSWORD=ff-admin:latest,DATABASE_URL=ff-db:latest
   ```

## Critical Cloud Run Limitations (Verified)
- **Timeout Trap**: Default Cloud Run timeout is **5 minutes**, which severs Streamlit WebSockets. Always pass `--timeout 3600` (max 60 minutes).
- **Billing on Open WebSockets**: Open browser tabs keep WebSockets active and consume Always Free compute quota (`360k vCPU-sec`, `180k GiB-sec`, `2M req/mo`).
- **Ephemeral Disk**: Use Cloud SQL (PostgreSQL) or external Postgres; local SQLite is not persistent.

## Official Documentation
- https://cloud.google.com/run/docs
