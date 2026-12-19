# Deployment Guide: Fly.io

## Prerequisites
- Fly.io account and `flyctl` CLI (`https://fly.io/docs/hands-on/install-flyctl/`).

## Step-by-Step Instructions
1. Authenticate: `fly auth login`.
2. Review `fly.toml` (`internal_port = 8501`, HTTP health check on `/_stcore/health`).
3. Set secrets:
   ```bash
   fly secrets set APP_ENV=production JWT_SECRET=<32+chars> VAULT_ENCRYPTION_KEY=<fernet-key> BOOTSTRAP_ADMIN_PASSWORD=<strong-pwd> DATABASE_URL=<postgres-url>
   ```
4. Deploy: `fly deploy`.
5. Optional dedicated worker process: add `[processes] app = "sh start_cloud.sh" worker = "python worker.py"` in `fly.toml`.

## Pricing & Limitations (Verified)
- Free personal allowance ($5/mo usage with card on file; without card, Machines auto-stop after 5 minutes).
- `shared-cpu-1x` 512 MB Machine costs ~$3.69/mo if kept running 24/7; `auto_stop_machines = "stop"` minimizes idle cost.

## Official Documentation
- https://fly.io/docs
