"""Authentication and RBAC user management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.base import get_db
from backend.database.models import User
from backend.security.audit import record_audit
from backend.security.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=4, max_length=128)


class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=8, max_length=128)
    role: str = Field("viewer", pattern=r"^(admin|operator|viewer)$")


@router.post("/login")
async def login(body: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(User).where(User.username == body.username.strip()))
    user = res.scalar_one_or_none()
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_access_token(user.username, user.role)
    ip = request.client.host if request.client else "127.0.0.1"
    await record_audit(db, user.username, "login", "user", user.username, ip_address=ip)
    await db.commit()
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"username": user.username, "role": user.role},
    }


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return {"user": user}


@router.get("/users")
async def list_users(
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_roles("admin")),
):
    rows = (await db.execute(select(User).order_by(User.id.asc()))).scalars().all()
    return {
        "users": [
            {
                "id": u.id,
                "username": u.username,
                "role": u.role,
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat(),
            }
            for u in rows
        ]
    }


@router.post("/users", status_code=201)
async def create_user(
    body: UserCreateRequest,
    db: AsyncSession = Depends(get_db),
    actor: dict = Depends(require_roles("admin")),
):
    dup = (await db.execute(select(User).where(User.username == body.username))).scalar_one_or_none()
    if dup is not None:
        raise HTTPException(status_code=400, detail="Username already exists")
    user = User(
        username=body.username.strip(),
        password_hash=hash_password(body.password),
        role=body.role,
    )
    db.add(user)
    await record_audit(
        db, actor["username"], "create_user", "user", user.username, {"role": user.role}
    )
    await db.commit()
    return {"id": user.id, "username": user.username, "role": user.role}
