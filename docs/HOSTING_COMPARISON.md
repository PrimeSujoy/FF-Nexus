# FF Nexus Hosting Platform Comparison

| Platform | Free Tier | RAM / CPU (Entry/Free) | Persistent Storage | 24/7 Execution & Workers | Sleeping Behavior | Streamlit WebSockets | Docker Support | Complexity | Recommended For |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Local Windows / Linux** | Free | Host hardware | Full local disk | Yes | Never | Native | Optional | Very Low | **Local testing & dev** |
| **Streamlit Community Cloud** | **Yes** | ~690MB–2.7GB / up to 2 CPU | Ephemeral (use external DB) | No 24/7 worker | Sleeps after 12h idle | Native | No (Python env) | Very Low | **Free dashboard hosting** |
| **Oracle Cloud (OCI)** | **Always Free** | Up to 4 ARM OCPU / 24GB RAM | Block Volumes (persistent) | Yes (full VM) | Never | Native (via Nginx) | Yes | Medium-High | **Free continuous worker + DB + app** |
| **Azure Container Apps** | **Monthly Free Grant** | 180k vCPU-s / 360k GiB-s | Ephemeral (attach Azure DB/Files) | Worker containers possible (billed active) | Scale-to-zero | Native | Yes | Medium | Serverless containers |
| **Google Cloud Run** | **Always Free Grant** | 360k vCPU-s / 180k GiB-s | Ephemeral (use Cloud SQL) | Request-scoped (max 60m timeout) | Scale-to-zero | Max 60m timeout | Yes | Medium | Short-session serverless |
| **Koyeb** | **Yes** | 512MB / 0.1 vCPU | Ephemeral (2GB SSD) | Web stays up while WS active | 1h idle sleep | Native (blocks sleep) | Yes | Low | Free lightweight Docker |
| **Render** | **Yes (Web only)** | 512MB / 0.1 CPU | Paid disks only | Workers paid only | 15m idle sleep | Native | Yes | Low | Free demo / paid prod |
| **Orkestr (`orkestr.eu`)** | **Yes (Starter)** | 512MB / 0.25 vCPU + 1 free DB | Managed DB add-on | Paid Pro (~€15/mo) for persistent | 30m idle sleep | Proxied HTTP/WS | Yes | Low | EU PaaS + managed DB |
| **Hugging Face Spaces** | **Limited / PRO** | 2 vCPU / 16GB (CPU Basic) | Ephemeral (use Buckets/DB) | No dedicated worker process | 48h idle sleep | Via Docker (port 7860) | Required | Low-Medium | ML/Data demos |
| **Fly.io** | **$5/mo credit w/ card** | 256MB–1GB shared (~$2.19–$6.70/mo) | Volumes ($0.15/GB-mo) | Yes (separate worker group) | Configurable autostop | Native | Yes | Medium | **Low-cost global deployment** |
| **Railway** | **$1/mo credit** | Metered ($5/mo Hobby floor) | Volumes ($0.15/GB-mo) | Yes (separate worker service) | Opt-in serverless | Native | Yes | Low | **Rapid low-cost prod** |
| **Heroku** | No (Eco $5/mo pool) | 512MB (Eco/Basic) | Ephemeral (Heroku Postgres) | Yes (`worker:` dyno) | Eco sleeps 30m | Native (`$PORT`) | Yes | Low | Classic PaaS |
| **DigitalOcean** | Static only | $5/mo (512MB) / $10/mo (1GB) | Droplets / Managed DB | Yes (Worker component $5/mo+) | Never | Native | Yes | Low-Medium | **Production PaaS/Droplets** |
| **AWS (ECS / EC2)** | 12m EC2 Free Tier | Varies | EBS / RDS | Yes | Never | Native (ALB) | Yes | High | Enterprise AWS |
| **Self-Hosted Linux VPS** | N/A ($4–$6/mo) | 1–4GB RAM | Full disk | Yes (`systemd` / Compose) | Never | Native (Nginx) | Yes | Medium | **Full control / continuous workers** |

## Summary Recommendations
- **Local Testing**: Windows PC (`setup.bat` → `test.bat` → `start.bat`) or Linux (`venv` + SQLite).
- **Free Dashboard Hosting**: **Streamlit Community Cloud** (fastest zero-config Streamlit hosting) paired with PostgreSQL (e.g., Supabase/Neon/Orkestr free DB) if persistence is needed.
- **Continuous Worker Hosting**: **Oracle Cloud Always Free ARM VM** (zero cost, 24/7 `worker.py` + PostgreSQL) or **Railway / Fly.io / DigitalOcean** ($5/mo range).
- **Production Deployment**: **Docker Compose** on DigitalOcean / Linux VPS / ECS with PostgreSQL + Redis + dedicated `worker` service behind TLS.
