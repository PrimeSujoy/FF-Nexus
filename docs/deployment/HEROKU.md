# Deployment Guide: Heroku

## Prerequisites
- Heroku account (Eco dynos or Basic+ plan; legacy free tier is discontinued) and Heroku CLI.

## Step-by-Step Instructions
1. Login and create app:
   ```bash
   heroku login
   heroku create ff-nexus-app
   ```
2. Optional managed Postgres:
   ```bash
   heroku addons:create heroku-postgresql:essential-0
   ```
3. Set secrets:
   ```bash
   heroku config:set APP_ENV=production JWT_SECRET=<32+chars> VAULT_ENCRYPTION_KEY=<fernet-key> BOOTSTRAP_ADMIN_PASSWORD=<strong-pwd>
   ```
4. Deploy:
   ```bash
   git push heroku main
   ```
5. Scale optional worker dyno:
   ```bash
   heroku ps:scale web=1 worker=1
   ```

## Build, Start & Configuration
- **Files used**: `Procfile` (`web: sh start_cloud.sh` and `worker: python worker.py`) and `requirements.txt`.
- **`$PORT`**: `start_cloud.sh` automatically binds `--server.port=$PORT` and `--server.address=0.0.0.0`.

## Limitations & Troubleshooting
- Eco dynos sleep after 30 minutes of inactivity.
- Ephemeral dyno filesystem requires Heroku Postgres (`DATABASE_URL` is auto-normalized to `postgresql+asyncpg://` by `config.py`).

## Official Documentation
- https://devcenter.heroku.com/categories/python-support
