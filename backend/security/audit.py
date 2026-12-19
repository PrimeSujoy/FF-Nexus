"""Immutable audit logging and system activity recording."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.logging import activity_buffer, logger
from backend.database.models import ActivityLog, AuditLog


async def record_audit(
    session: AsyncSession,
    actor: str,
    action: str,
    resource_type: str,
    resource_id: str = "",
    details: Optional[Dict[str, Any]] = None,
    ip_address: str = "127.0.0.1",
) -> None:
    """Persist a security/admin audit record and emit a structured activity entry."""
    entry = AuditLog(
        actor_username=actor,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        details_json=json.dumps(details or {}, ensure_ascii=True),
        ip_address=ip_address,
    )
    session.add(entry)
    await record_activity(
        session,
        category="audit",
        level="info",
        message=f"[{actor}] {action} {resource_type}:{resource_id}",
        context=details,
    )


async def record_activity(
    session: AsyncSession,
    category: str,
    level: str,
    message: str,
    context: Optional[Dict[str, Any]] = None,
) -> None:
    """Write an activity log row and push to the in-memory ring buffer."""
    log_row = ActivityLog(
        category=category,
        level=level.lower(),
        message=message,
        context_json=json.dumps(context or {}, ensure_ascii=True),
    )
    session.add(log_row)
    activity_buffer.push(category=category, level=level, message=message, context=context)
    logger.info(f"[{category}] {message}")
