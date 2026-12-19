# FF Nexus Database Schema

Managed via **SQLAlchemy 2.0 Async ORM** (`backend/database/models.py`) and **Alembic** (`alembic/`). Compatible with both **PostgreSQL (`asyncpg`)** and **SQLite (`aiosqlite`)**.

## Entity-Relationship Overview

```mermaid
erDiagram
    users ||--o{ audit_logs : triggers
    regions ||--o{ players : hosts
    regions ||--o{ guilds : hosts
    regions ||--o{ managed_accounts : assigned_to
    players ||--o{ player_likes_history : records
    guilds ||--o{ guild_members : contains
    guilds ||--o{ guild_contributions : tracks
    guilds ||--o{ squads : owns
    squads ||--o{ squad_members : includes
    squads ||--o{ match_simulations : runs
    managed_accounts ||--o{ squad_members : fills_slot
```

## Tables

1. **`users`**: `id`, `username` (unique), `password_hash`, `role` (`admin` | `operator` | `viewer`), `is_active`, `created_at`.
2. **`audit_logs`**: `id`, `actor_username`, `action`, `resource_type`, `resource_id`, `details_json`, `ip_address`, `created_at`.
3. **`regions`**: `code` (PK, e.g. `IND`, `BD`, `SG`), `name`, `cluster`, `status`, `supported_editions_json`, `shared_infra_with`, `isolation_policy`, `notes`.
4. **`players`**: `id`, `uid` (indexed), `region_code` (FK), `nickname`, `level`, `exp`, `current_likes`, `previous_likes`, `guild_id` (nullable), `data_source`, `last_synced_at`, `created_at`. Unique `(uid, region_code)`.
5. **`player_likes_history`**: `id`, `player_id` (FK), `likes_count`, `delta`, `source`, `recorded_at`.
6. **`virtual_guest_accounts`**: `id`, `guest_uid` (unique), `identity_hash`, `region_code`, `status`, `likes_sent_count`, `last_active_at`, `created_at`. *(Strictly isolated local simulation entities.)*
7. **`like_simulation_runs`**: `id`, `target_uid`, `region_code`, `requested_likes`, `accepted_likes`, `duplicate_blocked`, `rate_limited_count`, `failed_count`, `concurrency`, `status`, `duration_ms`, `created_at`.
8. **`like_simulation_events`**: `id`, `run_id` (FK), `guest_uid`, `target_uid`, `region_code`, `event_status` (`accepted` | `duplicate` | `rate_limited` | `failed`), `created_at`. Unique `(guest_uid, target_uid, region_code)` when `event_status = 'accepted'` (enforced in service + DB index).
9. **`managed_accounts`**: `id`, `account_uid`, `region_code`, `account_kind` (`simulated` | `authorized`), `label`, `status` (`active` | `paused` | `expired` | `disabled`), `health_score`, `encrypted_secret` (Fernet ciphertext — never plaintext), `session_expires_at`, `last_activity_at`, `group_tag`, `squad_id` (nullable), `created_at`. Unique `(account_uid, region_code, account_kind)`.
10. **`guilds`**: `id`, `guild_uid` (unique), `name`, `region_code`, `level`, `activity_points`, `weekly_activity_target`, `glory_points`, `daily_glory_cap`, `daily_glory_earned`, `guild_wars_points`, `dog_tags_total`, `max_members`, `data_source`, `created_at`.
11. **`guild_members`**: `id`, `guild_id` (FK), `player_uid`, `nickname`, `role` (`leader` | `officer` | `member`), `is_veteran`, `daily_activity`, `weekly_activity`, `glory_contributed`, `personal_dog_tags`, `is_active`, `joined_at`.
12. **`guild_contributions`**: `id`, `guild_id` (FK), `player_uid`, `period_type` (`daily` | `weekly`), `period_key`, `activity_points`, `glory_points`, `guild_wars_points`, `dog_tags`, `matches_played`, `recorded_at`.
13. **`squads`**: `id`, `name`, `guild_id` (FK), `region_code`, `status`, `created_at`.
14. **`squad_members`**: `id`, `squad_id` (FK), `account_id` (FK to `managed_accounts`), `slot_number` (`1..4`), `role` (`leader` | `member`), `is_ready`, `is_connected`.
15. **`match_simulations`**: `id`, `squad_id` (FK), `guild_id` (FK), `state`, `cycle_number`, `cycles_target`, `match_duration_sec`, `continuous`, `simulate_disconnect`, `simulate_inactivity`, `exp_awarded`, `activity_awarded`, `glory_awarded`, `dog_tags_awarded`, `failure_reason`, `started_at`, `completed_at`, `created_at`.
16. **`background_tasks`**: `id`, `task_type`, `name`, `status` (`pending` | `running` | `completed` | `cancelled` | `failed`), `progress_pct`, `metadata_json`, `error_message`, `started_at`, `finished_at`, `created_at`.
17. **`activity_logs`**: `id`, `category`, `level`, `message`, `context_json`, `created_at`.
