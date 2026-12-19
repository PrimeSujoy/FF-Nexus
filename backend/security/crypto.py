"""Symmetric authenticated encryption (Fernet) for sensitive credentials at rest."""

from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken

from backend.core.config import get_settings


class CredentialVault:
    """Encrypts and decrypts secrets without ever storing plaintext in DB."""

    def __init__(self, key: bytes | None = None) -> None:
        resolved = key or get_settings().resolved_vault_key()
        self._fernet = Fernet(resolved)

    def encrypt(self, plaintext: str) -> str:
        """Encrypt a plaintext secret into a URL-safe base64 token."""
        if not plaintext:
            return ""
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")

    def decrypt(self, ciphertext: str) -> str:
        """Decrypt a stored ciphertext token."""
        if not ciphertext:
            return ""
        try:
            return self._fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("Invalid encrypted secret or mismatched VAULT_ENCRYPTION_KEY") from exc

    @staticmethod
    def mask_secret(value: str, visible_prefix: int = 2) -> str:
        """Return redacted display representation of a secret."""
        if not value:
            return ""
        if len(value) <= visible_prefix:
            return "*" * len(value)
        return f"{value[:visible_prefix]}{'*' * min(10, len(value) - visible_prefix)}"
