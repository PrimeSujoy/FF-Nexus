"""Account inventory, encrypted credential vaulting, health monitoring, and import/export."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.models import ManagedAccount
from backend.players.progression import level_from_exp
from backend.regions.catalog import normalize_region_code
from backend.security.crypto import CredentialVault


def serialize_account(acc: ManagedAccount) -> Dict[str, Any]:
    """Serialize account safely without ever returning plaintext secrets."""
    now = datetime.now(timezone.utc)
    expires = acc.session_expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    is_expired = expires <= now
    effective_status = "expired" if (is_expired and acc.status == "active") else acc.status
    return {
        "id": acc.id,
        "account_uid": acc.account_uid,
        "region": acc.region_code,
        "account_kind": acc.account_kind,
        "label": acc.label,
        "nickname": acc.nickname,
        "level": acc.level,
        "exp": acc.exp,
        "status": effective_status,
        "health_score": acc.health_score,
        "has_encrypted_secret": bool(acc.encrypted_secret),
        "session_expires_at": expires.isoformat(),
        "last_activity_at": acc.last_activity_at.isoformat(),
        "group_tag": acc.group_tag,
        "guild_id": acc.guild_id,
        "created_at": acc.created_at.isoformat(),
    }


async def create_managed_account(
    session: AsyncSession,
    account_uid: str,
    region_code: str,
    account_kind: str,
    secret_value: str,
    label: str = "",
    nickname: str = "",
    group_tag: str = "default",
    guild_id: Optional[int] = None,
    session_ttl_hours: int = 12,
) -> ManagedAccount:
    """Create a managed account while preventing duplicates and encrypting secrets."""
    clean_region = normalize_region_code(region_code)
    kind = account_kind.strip().lower()
    if kind not in ("simulated", "authorized"):
        raise ValueError("account_kind must be 'simulated' or 'authorized'")

    dup = await session.execute(
        select(ManagedAccount).where(
            ManagedAccount.account_uid == account_uid,
            ManagedAccount.region_code == clean_region,
            ManagedAccount.account_kind == kind,
        )
    )
    if dup.scalar_one_or_none() is not None:
        raise ValueError(f"Duplicate {kind} account {account_uid} in region {clean_region}")

    vault = CredentialVault()
    now = datetime.now(timezone.utc)
    acc = ManagedAccount(
        account_uid=account_uid,
        region_code=clean_region,
        account_kind=kind,
        label=label or f"{kind.title()}-{account_uid[-4:]}",
        nickname=nickname or f"Player_{account_uid[-4:]}",
        level=1,
        exp=0,
        status="active",
        health_score=100,
        encrypted_secret=vault.encrypt(secret_value) if secret_value else "",
        session_expires_at=now + timedelta(hours=session_ttl_hours),
        last_activity_at=now,
        group_tag=group_tag or "default",
        guild_id=guild_id,
    )
    session.add(acc)
    await session.flush()
    return acc


async def refresh_account_health(session: AsyncSession, account: ManagedAccount) -> ManagedAccount:
    """Recompute account health score based on session expiry and status."""
    now = datetime.now(timezone.utc)
    expires = account.session_expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)

    if account.status == "disabled":
        account.health_score = 0
    elif expires <= now:
        account.status = "expired"
        account.health_score = 25
    elif account.status == "paused":
        account.health_score = 70
    else:
        remaining_hours = (expires - now).total_seconds() / 3600
        account.health_score = 100 if remaining_hours > 2 else 65

    account.level = max(account.level, level_from_exp(account.exp))
    await session.flush()
    return account


async def export_accounts_safe(
    session: AsyncSession, account_kind: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Export account inventory with secrets strictly redacted."""
    stmt = select(ManagedAccount).order_by(ManagedAccount.id.asc())
    if account_kind:
        stmt = stmt.where(ManagedAccount.account_kind == account_kind)
    rows = (await session.execute(stmt)).scalars().all()
    exported = []
    for acc in rows:
        item = serialize_account(acc)
        item["secret_redacted"] = True
        exported.append(item)
    return exported
