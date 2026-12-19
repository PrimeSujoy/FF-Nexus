# Known Issues & Verified Deployment Status

## 1. Deployment Readiness Verification Matrix

| Target | Verification Status | Notes |
| :--- | :--- | :--- |
| **Local Windows PC (`app.py`, `worker.py`, `test.bat`, FastAPI)** | **Tested & Verified** | Verified locally on Windows 11 / Python 3.11.9 (`pytest`, Streamlit HTTP startup, `worker.py`, benchmark). |
| **Streamlit Community Cloud** | **Prepared from Official Docs** | `.streamlit/config.toml`, `requirements.txt`, `app.py` (`st.secrets` support), and `docs/deployment/STREAMLIT.md` prepared; not publicly deployed without user approval. |
| **Docker / Compose / Cloud PaaS (14 other targets)** | **Prepared from Official Docs** | `Dockerfile`, `.dockerignore`, `docker-compose.yml`, `start_cloud.sh`, `Procfile`, `render.yaml`, `railway.json`, `fly.toml`, `spaces/Dockerfile` verified against current official docs; Docker Engine is not installed on this local host, so Docker container execution was not run locally. |

## 2. Technical Constraints & Scope Limitations
1. **No Official Public Free Fire API**: Garena does not expose an official public REST API for Free Fire UID lookups, profile likes, or guild statistics. Unless `DATA_PROVIDER_MODE=live_authorized` is configured with an authorized endpoint, FF Nexus operates in `simulated` mode.
2. **Ephemeral Cloud Filesystems**: Platforms such as Streamlit Community Cloud, Render free tier, Heroku, Koyeb free tier, Cloud Run, and Hugging Face Spaces wipe local container disks on restart/sleep. Configure `DATABASE_URL` (PostgreSQL) in secrets for cloud persistence.
3. **24/7 Background Workers on Free Tiers**: Streamlit Community Cloud (12h sleep), Render free tier (15m sleep), and Cloud Run (max 60m request timeout) are not suitable for continuous 24/7 background workers. Run `worker.py` on an Always Free VM (e.g., Oracle Cloud ARM) or paid worker container pointing to the same PostgreSQL database.
4. **Legacy `frontend/` Directory**: The earlier Next.js prototype remains in `frontend/` for reference if ever needed, but the primary platform stack is **Python + Streamlit (`app.py`)** and requires zero Node.js runtime.
