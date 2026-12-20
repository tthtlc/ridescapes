"""Audit events and user notifications."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import MediaChannel, NotificationKind
from app.models.moderation import AuditEvent
from app.models.user import Notification


async def record_audit(
    db: AsyncSession,
    *,
    actor_id: uuid.UUID | None,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID | None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    request_id: str | None = None,
    ip_hash: str | None = None,
) -> AuditEvent:
    event = AuditEvent(
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before=before or {},
        after=after or {},
        request_id=request_id,
        ip_hash=ip_hash,
    )
    db.add(event)
    await db.flush()
    return event


def queue_notification(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    kind: NotificationKind,
    title: str,
    body: str,
    data: dict[str, Any] | None = None,
    channel: MediaChannel = MediaChannel.in_app,
) -> Notification:
    notification = Notification(
        user_id=user_id,
        kind=kind,
        title=title,
        body=body,
        data=data or {},
        channel=channel,
    )
    db.add(notification)
    return notification
