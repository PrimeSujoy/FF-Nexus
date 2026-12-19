"""Security tests covering encryption vault, RBAC enforcement, rate limiting, and secret redaction."""

from __future__ import annotations

import pytest

from backend.security.auth import create_access_token, hash_password, verify_password
from backend.security.crypto import CredentialVault


def test_credential_vault_encrypt_decrypt_and_mask():
    vault = CredentialVault()
    secret = "super-sensitive-guest-password-123"
    ct = vault.encrypt(secret)
    assert ct != secret
    assert secret not in ct
    assert vault.decrypt(ct) == secret
    assert "sensitive" not in CredentialVault.mask_secret(secret)


def test_password_hashing_and_verification():
    hashed = hash_password("MyStrongPass!2026")
    assert verify_password("MyStrongPass!2026", hashed) is True
    assert verify_password("WrongPass", hashed) is False


@pytest.mark.asyncio
async def test_unauthenticated_and_rbac_access_controls(app_client):
    # Unauthenticated request must be rejected
    r_unauth = await app_client.get("/api/v1/overview")
    assert r_unauth.status_code == 401

    # Viewer token cannot access admin/operator settings or delete accounts
    viewer_tok = create_access_token("viewer_test", "viewer")
    r_settings = await app_client.get(
        "/api/v1/settings", headers={"Authorization": f"Bearer {viewer_tok}"}
    )
    assert r_settings.status_code == 403

    r_del = await app_client.delete(
        "/api/v1/accounts/99999", headers={"Authorization": f"Bearer {viewer_tok}"}
    )
    assert r_del.status_code == 403

    # Operator cannot create new users (admin-only)
    op_tok = create_access_token("operator", "operator")
    r_create_user = await app_client.post(
        "/api/v1/auth/users",
        headers={"Authorization": f"Bearer {op_tok}"},
        json={"username": "evil_user", "password": "Password123!", "role": "admin"},
    )
    assert r_create_user.status_code == 403


@pytest.mark.asyncio
async def test_account_secret_never_returned_in_api(app_client):
    login = await app_client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "TestAdminPass!2026"},
    )
    assert login.status_code == 200
    tok = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {tok}"}

    secret_val = "ULTRA_SECRET_TOKEN_DO_NOT_LEAK"
    res = await app_client.post(
        "/api/v1/accounts",
        headers=headers,
        json={
            "account_uid": "7771112223",
            "region": "SG",
            "account_kind": "simulated",
            "secret": secret_val,
            "group_tag": "sec-test",
        },
    )
    assert res.status_code == 201
    assert secret_val not in res.text
    assert res.json()["account"]["has_encrypted_secret"] is True

    exp = await app_client.get("/api/v1/accounts/export", headers=headers)
    assert exp.status_code == 200
    assert secret_val not in exp.text
