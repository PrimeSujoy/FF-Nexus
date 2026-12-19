# Deployment Guide: Hugging Face Spaces

## Prerequisites
- Hugging Face account (`https://huggingface.co`). Note: Built-in Streamlit SDK was deprecated; Spaces must use **Docker SDK**.

## Step-by-Step Instructions
1. Create a new Space (`https://huggingface.co/new-space`), choose **Docker** as the Space SDK (Blank template).
2. Push this repository, replacing the root `Dockerfile` with `spaces/Dockerfile` (which defaults `PORT=7860`), OR keep root `Dockerfile` and add `app_port: 8501` in your Space `README.md` YAML header.
3. Open Space **Settings -> Variables and secrets** and add:
   - `APP_ENV=production`
   - `JWT_SECRET`, `VAULT_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_PASSWORD`
   - `DATABASE_URL` (external PostgreSQL strongly recommended).

## Platform Limits & Troubleshooting (Verified)
- **Port 7860**: Hugging Face routes incoming traffic to `7860` unless `app_port` is overridden in `README.md`.
- **Ephemeral Local Storage**: Container disk resets on rebuild/sleep; do not rely on local SQLite for persistent state.
- **Sleep Timeout**: Free Spaces sleep after **48 hours** of inactivity.

## Official Documentation
- https://huggingface.co/docs/hub/spaces
