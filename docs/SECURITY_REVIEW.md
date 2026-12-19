# FF Nexus Security Review

## 1. Remediations Applied Over Original Source (`GUILD-GLORY-SRC.zip`)

| Risk in Original Source | FF Nexus Control Implemented |
| :--- | :--- |
| Plaintext credentials in `accounts.json` & `token_cache.json` | Fernet (`AES-128-CBC + HMAC-SHA256`) encryption via `CredentialVault`; secrets are never returned in API responses or JSON exports. |
| Unauthenticated `0.0.0.0:20333` web dashboard | Default `127.0.0.1` binding, PBKDF2-SHA256 (210k iterations) password hashing, HS256 JWT bearer auth, and RBAC (`admin`, `operator`, `viewer`). |
| `httpx.AsyncClient(verify=False)` | `AuthorizedExternalProvider` and Telegram API client strictly enforce `verify=True` TLS verification and 8–10s network timeouts. |
| No rate limiting or audit trail | `RateLimiterMiddleware` (sliding window per IP) and immutable `audit_logs` table recording actor, action, resource, and IP. |
| Device spoofing / unauthorized live game automation | Removed device fingerprint spoofing and live-server UDP/TCP automation; replaced with isolated local simulation sandboxes. |

## 2. Production Hardening Checklist

1. Set a high-entropy `JWT_SECRET` (32+ random bytes) and explicit `VAULT_ENCRYPTION_KEY` in `.env`.
2. Change `BOOTSTRAP_ADMIN_PASSWORD` and `BOOTSTRAP_OPERATOR_PASSWORD` before first launch.
3. Place FastAPI and Next.js behind a TLS reverse proxy (Nginx/Caddy/Traefik) and restrict `CORS_ORIGINS`.
4. Populate `TELEGRAM_ADMIN_IDS` with explicit numeric Telegram user IDs.
5. Run `pip-audit` and `npm audit` periodically in CI.
