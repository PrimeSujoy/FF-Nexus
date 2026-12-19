# FF Nexus REST & WebSocket API Documentation

Base Prefix: `/api/v1` (except `/health` and `/ws/live`).

## Authentication (`Authorization: Bearer <jwt>`)
- `POST /api/v1/auth/login` — Exchange `{ username, password }` for HS256 JWT + user role.
- `GET /api/v1/auth/me` — Return active authenticated user claims.
- `GET /api/v1/auth/users` *(admin)* — List console users.
- `POST /api/v1/auth/users` *(admin)* — Create user (`admin` | `operator` | `viewer`).

## Regions & Players
- `GET /api/v1/regions` — List all 16 regional clusters, supported editions, isolation policies, and tracked counts.
- `GET /api/v1/regions/{region_code}/compatibility` — Compatibility & cross-region isolation metadata.
- `GET /api/v1/players` — List tracked players.
- `GET /api/v1/players/lookup?uid=<6-16 digits>&region=<CODE>&persist=true` — Provider-backed UID lookup with Redis/in-memory caching and `data_source` label.

## Profile Likes & Isolated Sandbox
- `GET /api/v1/likes/analytics?uid=<uid>&region=<CODE>` — Current/previous likes, growth total, daily stats, and historical snapshots.
- `POST /api/v1/likes/snapshot` *(admin/operator)* — Record a likes snapshot.
- `POST /api/v1/likes/simulate` *(admin/operator)* — Run concurrent isolated virtual-guest simulation with duplicate blocking, rate-limit modeling, and failure injection.
- `GET /api/v1/likes/simulations` — Simulation run history and virtual guest pool size.
- `POST /api/v1/likes/guests/provision` *(admin/operator)* — Provision local isolated virtual guest accounts.

## Account Manager (Encrypted Vault)
- `GET /api/v1/accounts` — List accounts (`simulated` vs `authorized` filter, masked secrets).
- `POST /api/v1/accounts` *(admin/operator)* — Create account with Fernet-encrypted secret & duplicate check.
- `PATCH /api/v1/accounts/{id}/status` *(admin/operator)* — Set `active` | `paused` | `disabled`.
- `POST /api/v1/accounts/{id}/refresh-session` *(admin/operator)* — Renew session TTL & health score.
- `DELETE /api/v1/accounts/{id}` *(admin)* — Remove account record.
- `GET /api/v1/accounts/export` *(admin/operator)* — Export redacted JSON inventory.
- `POST /api/v1/accounts/import` *(admin)* — Batch import with duplicate skipping & secret encryption.

## Guilds, Squads & Match Simulator
- `GET /api/v1/guilds` / `GET /api/v1/guilds/lookup` / `POST /api/v1/guilds` *(admin/operator)*
- `GET /api/v1/guilds/{guild_id}` — Detailed Guild Glory, Activity Points, Dynamic Level, Guild Wars, Dog Tags, members, and contributions.
- `POST /api/v1/guilds/{guild_id}/members` / `DELETE /api/v1/guilds/{guild_id}/members/{player_uid}` *(wipes personal dog tags)*
- `POST /api/v1/guilds/{guild_id}/weekly-evaluation` *(admin)* — Re-evaluate weekly dynamic Guild Level.
- `GET /api/v1/squads` / `POST /api/v1/squads` *(admin/operator)* / `PATCH /api/v1/squads/{id}/slots/{1..4}`
- `POST /api/v1/simulator/start` *(admin/operator)* — Execute 1 sync cycle or launch background simulation worker (`IDLE -> SQUAD_CREATED -> MEMBERS_READY -> MATCHMAKING -> MATCH_STARTED -> MATCH_COMPLETED -> REWARDS_CALCULATED -> IDLE`).
- `GET /api/v1/simulator/runs` — List match simulation cycles.

## Tasks, Telemetry, Logs & Settings
- `GET /api/v1/overview` — Global counts, guild glory aggregates, system metrics, and recent feed.
- `GET /api/v1/tasks` / `POST /api/v1/tasks/{task_id}/cancel` *(admin/operator)*
- `GET /api/v1/system/health` — CPU, RSS memory, DB latency, cache mode, active workers.
- `GET /api/v1/logs/activity` / `GET /api/v1/logs/audit` *(admin/operator)*
- `GET /api/v1/settings` *(admin/operator)* — Non-secret configuration posture.
- `WS /ws/live` — Real-time simulation & worker event stream.
