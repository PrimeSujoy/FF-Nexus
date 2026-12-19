"""Account management REST API endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.accounts.service import (
    create_managed_account,
    export_accounts_safe,
    refresh_account_health,
    serialize_account,
)
from backend.database.base import get_db
from backend.database.models import ManagedAccount
from backend.security.audit import record_audit
from backend.security.auth import get_current_user, require_roles
from backend.security.crypto import CredentialVault

router = APIRouter(prefix="/accounts", tags=["Accounts"])


class AccountCreateRequest(BaseModel):
    account_uid: str = Field(..., pattern=r"^\d{6,16}$")
    region: str = "SG"
    account_kind: str = Field("simulated", pattern=r"^(simulated|authorized)$")
    secret: str = Field(..., min_length=4, max_length=512)
    label: str = Field("", max_length=64)
    nickname: str = Field("", max_length=64)
    group_tag: str = Field("default", max_length=64)
    guild_id: Optional[int] = None
    session_ttl_hours: int = Field(12, ge=1, le=720)


class AccountStatusRequest(BaseModel):
    status: str = Field(..., pattern=r"^(active|paused|disabled)$")


class AccountImportRequest(BaseModel):
    accounts: List[AccountCreateRequest] = Field(..., min_length=1, max_length=100)


@router.get("")
async def list_accounts(
    account_kind: Optional[str] = Query(None, pattern=r"^(simulated|authorized)$"),
    region: Optional[str] = None,
    group_tag: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    stmt = select(ManagedAccount).order_by(ManagedAccount.id.asc())
    if account_kind:
        stmt = stmt.where(ManagedAccount.account_kind == account_kind)
    if region:
        stmt = stmt.where(ManagedAccount.region_code == region.upper())
    if group_tag:
        stmt = stmt.where(ManagedAccount.group_tag == group_tag)
    rows = (await db.execute(stmt)).scalars().all()
    for acc in rows:
        await refresh_account_health(db, acc)
    await db.commit()
    return {"accounts": [serialize_account(a) for a in rows]}


@router.post("", status_code=201)
async def add_account(
    body: AccountCreateRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    try:
        acc = await create_managed_account(
            db,
            account_uid=body.account_uid,
            region_code=body.region,
            account_kind=body.account_kind,
            secret_value=body.secret,
            label=body.label,
            nickname=body.nickname,
            group_tag=body.group_tag,
            guild_id=body.guild_id,
            session_ttl_hours=body.session_ttl_hours,
        )
        await record_audit(
            db,
            user["username"],
            "create_account",
            "managed_account",
            acc.account_uid,
            {"kind": acc.account_kind, "region": acc.region_code},
        )
        await db.commit()
        return {"account": serialize_account(acc)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/{account_id}/status")
async def update_account_status(
    account_id: int,
    body: AccountStatusRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    acc = await db.get(ManagedAccount, account_id)
    if acc is None:
        raise HTTPException(status_code=404, detail="Account not found")
    acc.status = body.status
    if body.status == "active":
        acc.session_expires_at = datetime.now(timezone.utc) + timedelta(hours=12)
    await refresh_account_health(db, acc)
    await record_audit(
        db,
        user["username"],
        "update_account_status",
        "managed_account",
        str(account_id),
        {"status": body.status},
    )
    await db.commit()
    return {"account": serialize_account(acc)}


@router.post("/{account_id}/refresh-session")
async def refresh_session(
    account_id: int,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    acc = await db.get(ManagedAccount, account_id)
    if acc is None:
        raise HTTPException(status_code=404, detail="Account not found")
    if acc.status == "disabled":
        raise HTTPException(status_code=400, detail="Disabled account cannot renew session")
    now = datetime.now(timezone.utc)
    acc.status = "active"
    acc.session_expires_at = now + timedelta(hours=12)
    acc.last_activity_at = now
    await refresh_account_health(db, acc)
    await record_audit(db, user["username"], "refresh_session", "managed_account", str(account_id))
    await db.commit()
    return {"account": serialize_account(acc)}


@router.delete("/{account_id}")
async def delete_account(
    account_id: int,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin")),
):
    acc = await db.get(ManagedAccount, account_id)
    if acc is None:
        raise HTTPException(status_code=404, detail="Account not found")
    uid = acc.account_uid
    await db.delete(acc)
    await record_audit(db, user["username"], "delete_account", "managed_account", uid)
    await db.commit()
    return {"deleted": True, "account_id": account_id}


@router.get("/export")
async def export_accounts(
    account_kind: Optional[str] = Query(None, pattern=r"^(simulated|authorized)$"),
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin", "operator")),
):
    data = await export_accounts_safe(db, account_kind)
    await record_audit(db, user["username"], "export_accounts", "managed_account", account_kind or "all")
    await db.commit()
    return {"exported_count": len(data), "accounts": data}


@router.post("/import")
async def import_accounts(
    body: AccountImportRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_roles("admin")),
):
    imported = 0
    skipped_duplicates = 0
    errors: list[str] = []
    for item in body.accounts:
        try:
            await create_managed_account(
                db,
                account_uid=item.account_uid,
                region_code=item.region,
                account_kind=item.account_kind,
                secret_value=item.secret,
                label=item.label,
                nickname=item.nickname,
                group_tag=item.group_tag,
                guild_id=item.guild_id,
                session_ttl_hours=item.session_ttl_hours,
            )
            imported += 1
        except ValueError as exc:
            if "Duplicate" in str(exc):
                skipped_duplicates += 1
            else:
                errors.append(str(exc))
    await record_audit(
        db,
        user["username"],
        "import_accounts",
        "managed_account",
        "batch",
        {"imported": imported, "skipped_duplicates": skipped_duplicates},
    )
    await db.commit()
    return {
        "imported": imported,
        "skipped_duplicates": skipped_duplicates,
        "errors": errors,
        "vault_masked_sample": CredentialVault.mask_secret("verified"),
    }
