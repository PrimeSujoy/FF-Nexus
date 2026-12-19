# FF Nexus Official Hosting Documentation Research

> **Research Date**: 2026-12-12  
> **Verification Rule**: Every platform specification below was verified directly from current official documentation or primary platform sources. No unverified endpoints, commands, or free-tier claims were invented.

---

## 1. Streamlit Community Cloud
- **Official Docs**: `https://docs.streamlit.io/deploy/streamlit-community-cloud`
- **Python Versions**: Supports last three minor Python 3 releases (e.g., 3.11, 3.12, 3.13) selectable in App Settings.
- **Streamlit & WebSocket Support**: Native Streamlit execution and WebSockets.
- **Build / Start**: Auto-installs `requirements.txt`; runs `streamlit run app.py`.
- **Secrets Management**: `.streamlit/secrets.toml` locally; pasted into **Advanced settings -> Secrets** on Cloud (`st.secrets`).
- **Resources & Limits**: Free tier (~690 MB to 2.7 GB RAM, up to 2 CPU cores).
- **Sleeping / Storage / Workers**: Sleeps after **12 hours** of inactivity (`Zzzz` wake screen). **Ephemeral filesystem** (local SQLite resets on reboot/redeploy). **No 24/7 continuous background workers** — pair with an external `worker.py` + PostgreSQL for continuous background jobs.

## 2. Heroku
- **Official Docs**: `https://devcenter.heroku.com/categories/python-support`
- **Python / Docker**: Supports Python buildpack (`requirements.txt`, `Procfile`) and container registry (`Dockerfile`).
- **Dynamic Port & Binding**: Mandatory `$PORT` environment variable and `0.0.0.0` host binding via `Procfile` (`web: sh start_cloud.sh`).
- **Free Tier / Pricing**: Legacy free tier discontinued; **Eco dynos** share monthly dyno hours (paid low-cost plan) and sleep after 30 minutes of inactivity.
- **Workers & Storage**: Dedicated `worker:` process type supported in `Procfile` (separate dyno). Ephemeral dyno filesystem; use managed Heroku Postgres.

## 3. Koyeb
- **Official Docs**: `https://www.koyeb.com/docs`
- **Free Tier**: 512 MB RAM, 0.1 vCPU (shared), 2 GB SSD.
- **Sleeping & WebSockets**: Free instance sleeps after **1 hour** of inactivity (1–5s wake-up). Active **WebSocket** or HTTP/2 streams prevent scaling to zero.
- **Deployment**: Git-push auto-build or `Dockerfile`; respects `$PORT`. Ephemeral local container disk unless paid volumes or external DB are attached.

## 4. Render
- **Official Docs**: `https://render.com/docs`
- **Free Tier**: 512 MB RAM, 0.1 CPU, 750 free instance hours/month, ephemeral disk (no persistent disks on free tier).
- **Sleeping & WebSockets**: Free web services spin down after **15 minutes** of inactivity (~1 min wake-up). Active WebSocket messages reset the idle timer.
- **Workers**: Dedicated **Background Worker** services require paid plans. `render.yaml` Blueprint supported (`healthCheckPath: /_stcore/health`).

## 5. Orkestr (`orkestr.eu` / `orkestr.run`)
- **Official Site / Portal**: `https://orkestr.eu` / `https://orkestr.run` (`api.orkestr.eu/v1`)
- **Identity & Availability**: Verified active EU-hosted PaaS and microVM sandbox platform supporting Git-push Python/Docker deployments, managed Postgres & Redis add-ons, cron jobs, and background workers.
- **Free Tier**: 1 App (0.25 vCPU, 512 MB RAM, 1 GB disk, sleeps after 30 min inactivity), 1 managed DB add-on (~256–512 MB), 300 build min/mo, 100 GB bandwidth/mo. Paid Pro plans start around €15/seat/mo.
- **Networking**: Public HTTPS (`*.orkestr.run`) reverse proxy forwarding to `$PORT`.

## 6. Hugging Face Spaces
- **Official Docs**: `https://huggingface.co/docs/hub/spaces`
- **Streamlit & Docker**: Built-in native Streamlit SDK was **deprecated**; Streamlit apps must use **Docker SDK** (`spaces/Dockerfile`) listening on port **`7860`** (or declare `app_port: 8501` in `README.md` YAML).
- **Hardware & Sleep**: CPU Basic offers 2 vCPUs / 16 GB RAM with 48h sleep timeout (availability of continuous free Docker Spaces may require PRO depending on account limits).
- **Storage**: Local disk is **ephemeral**; use external PostgreSQL or HF Storage Buckets.

## 7. Railway
- **Official Docs**: `https://docs.railway.com`
- **Free / Pricing**: Permanent Free tier with **$1/month usage credit**; Hobby plan $5/month minimum usage floor; usage-based per-second billing ($20/vCPU-mo, $10/GB RAM-mo).
- **Config & Features**: `railway.json` + `Dockerfile`, dynamic `$PORT`, HTTP health checks (`/_stcore/health`), persistent volumes (~$0.15/GB-mo), optional serverless sleep, and continuous background worker services.

## 8. Fly.io
- **Official Docs**: `https://fly.io/docs`
- **Free / Pricing**: Personal org Free allowance ($5/mo usage with card on file; without card, 5-min runtime limit). Pure pay-as-you-go (`shared-cpu-1x` 512 MB ~$3.69/mo).
- **Config & Features**: `fly.toml` + `Dockerfile`, `internal_port = 8501`, `auto_stop_machines` / `auto_start_machines`, persistent encrypted volumes ($0.15/GB-mo), HTTP checks, and separate worker process groups.

## 9. Google Cloud Run
- **Official Docs**: `https://cloud.google.com/run/docs`
- **Always Free Tier**: 2M requests, 360,000 vCPU-seconds, 180,000 GiB-seconds/month.
- **WebSocket & Timeout Trap**: Default request timeout is **5 minutes** (must increase up to max **60 minutes / 3600s** via `--timeout=3600`). Open Streamlit WebSockets bill container duration while connected. Supports `$PORT` (`8080` default) and Session Affinity.

## 10. Oracle Cloud Infrastructure (OCI)
- **Official Docs**: `https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier.htm`
- **Always Free Tier**: Up to **4 Ampere ARM OCPUs and 24 GB RAM** total (Always Free VMs) + block storage.
- **Fit**: True Linux VMs with persistent disks, zero WebSocket timeout caps, and full 24/7 `streamlit` + `worker.py` + PostgreSQL support.

## 11. Amazon Web Services (AWS)
- **Official Docs**: `https://docs.aws.amazon.com`
- **App Runner vs ECS**: Official docs state AWS App Runner is closed to new customers (recommending **Amazon ECS** / Fargate). ECS with an Application Load Balancer natively supports Streamlit WebSockets (`Dockerfile`); EC2 Free Tier (12 months) runs Docker/systemd directly.

## 12. Microsoft Azure
- **Official Docs**: `https://learn.microsoft.com/azure/container-apps/`
- **Azure Container Apps (ACA)**: Consumption plan includes monthly free grant (**180,000 vCPU-sec, 360,000 GiB-sec, 2M requests**), native WebSocket support, scale-to-zero or min-replicas=1, and `Dockerfile` deployment.

## 13. DigitalOcean
- **Official Docs**: `https://docs.digitalocean.com/products/app-platform/`
- **App Platform**: Static sites free; Python/Docker Web Services & dedicated **Workers** start at **$5/mo** (512 MiB RAM, 1 shared vCPU) or **$10/mo** (1 GiB RAM). Droplets start at $4–$6/mo with full persistent disk + systemd/Docker support.

## 14–16. Self-Hosted Linux VPS, Local Windows/Linux, Generic Docker
- **Support**: Full persistent disk (SQLite or PostgreSQL), continuous `worker.py` execution via `systemd` or `docker compose`, zero sleep timeouts, reverse proxy (Nginx/Caddy) for TLS + WebSockets.
