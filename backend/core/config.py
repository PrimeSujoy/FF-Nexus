"""Backend configuration bridge reading centrally from root config.py."""

from __future__ import annotations

from functools import lru_cache
from typing import List

from config import CONFIG, NexusConfig, validate_config


class Settings:
    """Adapter exposing centralized config.py settings to backend services."""

    def __init__(self, cfg: NexusConfig | None = None) -> None:
        self._cfg = cfg or CONFIG

    @property
    def app_name(self) -> str:
        return self._cfg.APP_NAME

    @property
    def app_env(self) -> str:
        return self._cfg.APP_ENV

    @property
    def debug(self) -> bool:
        return self._cfg.DEBUG

    @property
    def api_host(self) -> str:
        return self._cfg.API_HOST

    @property
    def api_port(self) -> int:
        return self._cfg.API_PORT

    @property
    def cors_origins(self) -> List[str]:
        return self._cfg.CORS_ORIGINS

    @property
    def database_url(self) -> str:
        return self._cfg.DATABASE_URL

    @property
    def redis_url(self) -> str:
        return self._cfg.REDIS_URL

    @property
    def jwt_secret(self) -> str:
        return self._cfg.JWT_SECRET

    @property
    def jwt_expire_minutes(self) -> int:
        return self._cfg.JWT_EXPIRE_MINUTES

    @property
    def vault_encryption_key(self) -> str:
        return self._cfg.VAULT_ENCRYPTION_KEY

    @property
    def bootstrap_admin_username(self) -> str:
        return self._cfg.ADMIN_USERNAME

    @property
    def bootstrap_admin_password(self) -> str:
        return self._cfg.ADMIN_PASSWORD

    @property
    def bootstrap_operator_username(self) -> str:
        return self._cfg.OPERATOR_USERNAME

    @property
    def bootstrap_operator_password(self) -> str:
        return self._cfg.OPERATOR_PASSWORD

    @property
    def rate_limit_requests(self) -> int:
        return self._cfg.API_RATE_LIMIT_REQUESTS

    @property
    def rate_limit_window_sec(self) -> int:
        return self._cfg.API_RATE_LIMIT_WINDOW_SEC

    @property
    def data_provider_mode(self) -> str:
        return self._cfg.DATA_PROVIDER_MODE

    @property
    def authorized_api_base_url(self) -> str:
        return self._cfg.AUTHORIZED_API_BASE_URL

    @property
    def authorized_api_key(self) -> str:
        return self._cfg.AUTHORIZED_API_KEY

    @property
    def telegram_bot_token(self) -> str:
        return self._cfg.TELEGRAM_BOT_TOKEN

    def resolved_vault_key(self) -> bytes:
        return self._cfg.resolved_vault_key()


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings backed by central config.py."""
    fresh_cfg = NexusConfig()
    validate_config(fresh_cfg)
    return Settings(fresh_cfg)
