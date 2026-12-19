"""FF Nexus — Single Central Configuration File.

Edit this file to customize non-secret platform behavior.
Sensitive values (passwords, API keys, tokens, encryption keys) are loaded
automatically from environment variables or Streamlit secrets (`st.secrets`).
"""

from __future__ import annotations

import base64
import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List

BASE_DIR = Path(__file__).resolve().parent


def _read_secret(key: str, default: str = "") -> str:
    """Resolve a configuration value from environment variables or Streamlit st.secrets."""
    env_val = os.getenv(key)
    if env_val is not None and str(env_val).strip() != "":
        return str(env_val).strip()
    try:
        import streamlit as st  # lazy import so CLI/worker/API have zero overhead

        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return default


def _read_bool(key: str, default: bool) -> bool:
    raw = _read_secret(key, "")
    if not raw:
        return default
    return raw.lower() in ("1", "true", "yes", "on")


def _read_int(key: str, default: int) -> int:
    raw = _read_secret(key, "")
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _read_float(key: str, default: float) -> float:
    raw = _read_secret(key, "")
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def detect_runtime_environment() -> str:
    """Automatically detect runtime environment without manual source edits."""
    if os.getenv("STREAMLIT_SHARING_MODE") or os.getenv("HOSTNAME", "").startswith("streamlit"):
        return "streamlit_cloud"
    if os.path.exists("/.dockerenv") or os.getenv("CONTAINER_RUNTIME") == "docker":
        return "docker"
    if any(
        os.getenv(v)
        for v in (
            "DYNO",
            "RENDER",
            "RAILWAY_ENVIRONMENT",
            "FLY_APP_NAME",
            "KOYEB_APP_NAME",
            "K_SERVICE",
            "SPACE_ID",
            "ORKESTR_ENV",
        )
    ):
        return "managed_cloud"
    return "local"


def _default_database_url(runtime_env: str) -> str:
    """Select portable SQLite path locally/ephemerally unless DATABASE_URL is provided."""
    explicit = _read_secret("DATABASE_URL", "")
    if explicit:
        # Normalize sync postgres URLs to asyncpg if needed
        if explicit.startswith("postgres://"):
            return explicit.replace("postgres://", "postgresql+asyncpg://", 1)
        if explicit.startswith("postgresql://") and "+asyncpg" not in explicit:
            return explicit.replace("postgresql://", "postgresql+asyncpg://", 1)
        return explicit
    data_dir = Path(_read_secret("DATA_DIR", str(BASE_DIR / "data")))
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = (data_dir / "ff_nexus.db").as_posix()
    return f"sqlite+aiosqlite:///{db_path}"


@dataclass
class NexusConfig:
    # 1. Application settings
    APP_NAME: str = "FF Nexus"
    APP_VERSION: str = "1.1.0"
    APP_ENV: str = _read_secret("APP_ENV", "development")

    # 2. Administrator settings (secrets loaded via env / st.secrets)
    ADMIN_USERNAME: str = _read_secret("BOOTSTRAP_ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD: str = _read_secret("BOOTSTRAP_ADMIN_PASSWORD", "ChangeMeAdmin!2026")
    OPERATOR_USERNAME: str = _read_secret("BOOTSTRAP_OPERATOR_USERNAME", "operator")
    OPERATOR_PASSWORD: str = _read_secret("BOOTSTRAP_OPERATOR_PASSWORD", "ChangeMeOp!2026")

    # 3. Telegram bot settings
    TELEGRAM_BOT_ENABLED: bool = _read_bool("TELEGRAM_BOT_ENABLED", False)
    TELEGRAM_BOT_TOKEN: str = _read_secret("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_ADMIN_IDS: str = _read_secret("TELEGRAM_ADMIN_IDS", "")
    TELEGRAM_API_BASE_URL: str = _read_secret(
        "TELEGRAM_API_BASE_URL", "http://127.0.0.1:8000/api/v1"
    )
    TELEGRAM_RATE_LIMIT_PER_MIN: int = _read_int("TELEGRAM_RATE_LIMIT_PER_MIN", 20)

    # 4. Regional server settings
    DEFAULT_REGION: str = _read_secret("DEFAULT_REGION", "SG")
    SUPPORTED_REGIONS: List[str] = field(
        default_factory=lambda: [
            "IND", "BD", "PK", "SG", "ID", "TH", "VN", "TW",
            "BR", "MY", "NA", "US", "LATAM", "ME", "EU", "CIS",
        ]
    )

    # 5. Authorized account settings
    ALLOW_AUTHORIZED_MODE: bool = _read_bool("ALLOW_AUTHORIZED_MODE", True)
    DEFAULT_ACCOUNT_SESSION_TTL_HOURS: int = _read_int("DEFAULT_ACCOUNT_SESSION_TTL_HOURS", 12)

    # 6. API configuration
    DATA_PROVIDER_MODE: str = _read_secret("DATA_PROVIDER_MODE", "simulated")
    AUTHORIZED_API_BASE_URL: str = _read_secret("AUTHORIZED_API_BASE_URL", "")
    AUTHORIZED_API_KEY: str = _read_secret("AUTHORIZED_API_KEY", "")
    API_HOST: str = _read_secret("API_HOST", "0.0.0.0")
    API_PORT: int = _read_int("API_PORT", _read_int("PORT", 8000))
    CORS_ORIGINS: List[str] = field(
        default_factory=lambda: ["http://localhost:8501", "http://127.0.0.1:8501"]
    )

    # 7. Database configuration
    RUNTIME_ENVIRONMENT: str = detect_runtime_environment()
    DATABASE_URL: str = field(default_factory=lambda: _default_database_url(detect_runtime_environment()))
    REDIS_URL: str = _read_secret("REDIS_URL", "")
    DB_POOL_SIZE: int = _read_int("DB_POOL_SIZE", 5)

    # 8. Simulation settings
    SIM_DEFAULT_MATCH_DURATION_SEC: float = _read_float("SIM_DEFAULT_MATCH_DURATION_SEC", 0.5)
    SIM_MAX_CYCLES_PER_RUN: int = _read_int("SIM_MAX_CYCLES_PER_RUN", 100)
    SIM_MAX_LIKES_PER_RUN: int = _read_int("SIM_MAX_LIKES_PER_RUN", 500)
    SIM_SANDBOX_ONLY: bool = True  # Keep all simulated events strictly isolated locally

    # 9. Worker configuration
    WORKER_MODE: str = _read_secret(
        "WORKER_MODE",
        "embedded_lightweight" if detect_runtime_environment() == "streamlit_cloud" else "local_async",
    )
    WORKER_POLL_INTERVAL_SEC: float = _read_float("WORKER_POLL_INTERVAL_SEC", 2.0)
    WORKER_EXTERNAL_URL: str = _read_secret("WORKER_EXTERNAL_URL", "")

    # 10. Concurrency limits
    MAX_CONCURRENT_WORKERS: int = _read_int("MAX_CONCURRENT_WORKERS", 4)
    MAX_LIKES_CONCURRENCY: int = _read_int("MAX_LIKES_CONCURRENCY", 25)
    API_RATE_LIMIT_REQUESTS: int = _read_int("RATE_LIMIT_REQUESTS", 120)
    API_RATE_LIMIT_WINDOW_SEC: int = _read_int("RATE_LIMIT_WINDOW_SEC", 60)

    # 11. Session settings
    JWT_EXPIRE_MINUTES: int = _read_int("JWT_EXPIRE_MINUTES", 720)
    STREAMLIT_SESSION_TTL_MINUTES: int = _read_int("STREAMLIT_SESSION_TTL_MINUTES", 240)

    # 12. Retry settings
    MAX_TASK_RETRIES: int = _read_int("MAX_TASK_RETRIES", 2)
    RETRY_BACKOFF_SEC: float = _read_float("RETRY_BACKOFF_SEC", 1.5)

    # 13. Timeout settings
    HTTP_TIMEOUT_SEC: float = _read_float("HTTP_TIMEOUT_SEC", 8.0)
    DB_HEALTH_TIMEOUT_SEC: float = _read_float("DB_HEALTH_TIMEOUT_SEC", 3.0)

    # 14. Logging settings
    LOG_LEVEL: str = _read_secret("LOG_LEVEL", "INFO")
    ACTIVITY_BUFFER_MAXLEN: int = _read_int("ACTIVITY_BUFFER_MAXLEN", 300)

    # 15. Security settings
    JWT_SECRET: str = _read_secret(
        "JWT_SECRET", "dev-ff-nexus-secret-key-change-in-production-min-32-bytes"
    )
    VAULT_ENCRYPTION_KEY: str = _read_secret("VAULT_ENCRYPTION_KEY", "")
    ENFORCE_TLS_VERIFY: bool = True

    # 16. Dashboard settings
    DASHBOARD_TITLE: str = "FF Nexus — Multi-Region Analytics & Simulation"
    DASHBOARD_PAGE_ICON: str = "FF"
    DASHBOARD_REFRESH_HINT_SEC: int = 10
    CACHE_TTL_SECONDS: int = _read_int("CACHE_TTL_SECONDS", 60)

    # 17. Hosting configuration
    DYNAMIC_PORT: int = _read_int("PORT", 8501)
    HOST_BIND_ADDRESS: str = _read_secret("HOST_BIND_ADDRESS", "0.0.0.0")
    IS_EPHEMERAL_FS: bool = field(
        default_factory=lambda: detect_runtime_environment() in ("streamlit_cloud", "managed_cloud")
    )

    # 18. Feature toggles
    ENABLE_PROFILE_LIKES_SANDBOX: bool = _read_bool("ENABLE_PROFILE_LIKES_SANDBOX", True)
    ENABLE_GUILD_MODULE: bool = _read_bool("ENABLE_GUILD_MODULE", True)
    ENABLE_SQUAD_SIMULATOR: bool = _read_bool("ENABLE_SQUAD_SIMULATOR", True)
    ENABLE_OPTIONAL_FASTAPI_MOUNT: bool = _read_bool("ENABLE_OPTIONAL_FASTAPI_MOUNT", True)

    # 19. Debug mode
    DEBUG: bool = _read_bool("DEBUG", False)

    def resolved_vault_key(self) -> bytes:
        """Return a valid 32-byte url-safe base64 Fernet key."""
        if self.VAULT_ENCRYPTION_KEY:
            return self.VAULT_ENCRYPTION_KEY.encode("utf-8")
        if self.APP_ENV.lower() == "production":
            raise RuntimeError("VAULT_ENCRYPTION_KEY must be explicitly configured in production.")
        digest = hashlib.sha256(f"ff-nexus-dev:{self.JWT_SECRET}".encode("utf-8")).digest()
        return base64.urlsafe_b64encode(digest)


def validate_config(cfg: NexusConfig) -> List[str]:
    """Validate configuration at startup and return warnings; raise ValueError on fatal misconfig."""
    errors: List[str] = []
    warnings: List[str] = []

    if cfg.DEFAULT_REGION not in cfg.SUPPORTED_REGIONS:
        errors.append(f"DEFAULT_REGION '{cfg.DEFAULT_REGION}' is not in SUPPORTED_REGIONS.")
    if cfg.DATA_PROVIDER_MODE not in ("simulated", "live_authorized"):
        errors.append("DATA_PROVIDER_MODE must be 'simulated' or 'live_authorized'.")
    if cfg.DATA_PROVIDER_MODE == "live_authorized" and not cfg.AUTHORIZED_API_BASE_URL:
        errors.append("AUTHORIZED_API_BASE_URL is required when DATA_PROVIDER_MODE='live_authorized'.")
    if cfg.MAX_CONCURRENT_WORKERS < 1:
        errors.append("MAX_CONCURRENT_WORKERS must be >= 1.")
    if cfg.SIM_DEFAULT_MATCH_DURATION_SEC <= 0:
        errors.append("SIM_DEFAULT_MATCH_DURATION_SEC must be > 0.")

    if cfg.APP_ENV.lower() == "production":
        if "change-in-production" in cfg.JWT_SECRET or len(cfg.JWT_SECRET) < 32:
            errors.append("JWT_SECRET must be at least 32 chars and non-default in production.")
        if not cfg.VAULT_ENCRYPTION_KEY:
            errors.append("VAULT_ENCRYPTION_KEY must be set in production.")
        if cfg.ADMIN_PASSWORD == "ChangeMeAdmin!2026":
            errors.append("BOOTSTRAP_ADMIN_PASSWORD must be changed in production.")
    else:
        if cfg.IS_EPHEMERAL_FS and cfg.DATABASE_URL.startswith("sqlite"):
            warnings.append(
                "SQLite is running on an ephemeral cloud filesystem; configure DATABASE_URL (PostgreSQL) for persistent storage."
            )

    if errors:
        raise ValueError("Configuration validation failed:\n- " + "\n- ".join(errors))
    return warnings


CONFIG = NexusConfig()
