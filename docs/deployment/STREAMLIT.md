# Deployment Guide: Streamlit Community Cloud

## Prerequisites
- GitHub account with this repository pushed.
- Streamlit Community Cloud account (`https://share.streamlit.io`).

## Step-by-Step Instructions
1. Push `FF-Nexus` to GitHub (ensure `.env` and `.streamlit/secrets.toml` are **not** committed).
2. In Streamlit Community Cloud, click **New app**, select your repo, branch, and set **Main file path** to `app.py`.
3. Open **Advanced settings**:
   - Select **Python 3.11** (supported: last 3 Python 3 minor versions).
   - Paste your TOML secrets into the **Secrets** box:
     ```toml
     APP_ENV = "production"
     JWT_SECRET = "<32+ char random secret>"
     VAULT_ENCRYPTION_KEY = "<Fernet base64 key>"
     BOOTSTRAP_ADMIN_PASSWORD = "<strong password>"
     BOOTSTRAP_OPERATOR_PASSWORD = "<strong password>"
     DATABASE_URL = "postgresql+asyncpg://user:pass@host:5432/ffnexus"
     ```
4. Click **Deploy**.

## Build, Start & Health
- **Build**: Automatically runs `pip install -r requirements.txt`.
- **Start**: `streamlit run app.py` using `.streamlit/config.toml`.

## Database & Worker Limitations (Verified)
- **Ephemeral Filesystem**: Local SQLite (`data/ff_nexus.db`) is wiped on reboot/redeploy. Connect an external **PostgreSQL** `DATABASE_URL` for persistence.
- **Sleep Timeout**: Apps sleep after **12 hours** of inactivity.
- **Memory Cap**: ~690 MB–2.7 GB RAM, up to 2 CPU cores.
- **Background Workers**: Streamlit Cloud does **not** run 24/7 workers reliably. Host `worker.py` externally (e.g., OCI VM / Railway / Fly.io) pointing to the same PostgreSQL `DATABASE_URL`.

## Common Errors
- `Oh no. Community Cloud App Memory limit exceeded`: Reduce concurrent simulation size in `config.py`.
- `ValueError: VAULT_ENCRYPTION_KEY must be explicitly configured in production`: Add `VAULT_ENCRYPTION_KEY` in Cloud Secrets.

## Official Documentation
- https://docs.streamlit.io/deploy/streamlit-community-cloud
