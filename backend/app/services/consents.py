"""Consent records kept separate from profile data."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models.enums import ConsentType
from app.models.user import ConsentRecord, User


async def active_consent(
    db: AsyncSession, user_id, consent_type: ConsentType
) -> ConsentRecord | None:
    stmt = (
        select(ConsentRecord)
        .where(
            ConsentRecord.user_id == user_id,
            ConsentRecord.consent_type == consent_type,
            ConsentRecord.granted.is_(True),
            ConsentRecord.revoked_at.is_(None),
        )
        .order_by(ConsentRecord.created_at.desc())
        .limit(1)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def has_consent(db: AsyncSession, user_id, consent_type: ConsentType) -> bool:
    return (await active_consent(db, user_id, consent_type)) is not None


async def require_consent(db: AsyncSession, user_id, consent_type: ConsentType) -> ConsentRecord:
    record = await active_consent(db, user_id, consent_type)
    if record is None:
        raise AppError(
            403,
            "consent_required",
            f"Explicit consent for '{consent_type.value}' is required before this action.",
        )
    return record


async def set_consent(
    db: AsyncSession,
    user: User,
    consent_type: ConsentType,
    *,
    granted: bool,
    consent_version: str,
    context: dict[str, Any] | None = None,
    ip_hash: str | None = None,
) -> ConsentRecord:
    now = datetime.now(UTC)
    if granted:
        # Close any previously active grant for this consent type.
        await db.execute(
            update(ConsentRecord)
            .where(
                ConsentRecord.user_id == user.id,
                ConsentRecord.consent_type == consent_type,
                ConsentRecord.granted.is_(True),
                ConsentRecord.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
    else:
        await db.execute(
            update(ConsentRecord)
            .where(
                ConsentRecord.user_id == user.id,
                ConsentRecord.consent_type == consent_type,
                ConsentRecord.granted.is_(True),
                ConsentRecord.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
    record = ConsentRecord(
        user_id=user.id,
        consent_type=consent_type,
        consent_version=consent_version,
        granted=granted,
        granted_at=now if granted else None,
        revoked_at=None if granted else now,
        context=context or {},
        ip_hash=ip_hash,
    )
    db.add(record)
    await db.flush()
    return record


CONSENT_DESCRIPTIONS: dict[ConsentType, str] = {
    ConsentType.location_precise: "Use my precise location while I am actively using a map or ride screen.",
    ConsentType.location_history_recording: "Record my ride location trace in the foreground during an active ride.",
    ConsentType.notifications: "Send me ride reminders and account notifications.",
    ConsentType.public_profile: "Show an approximate public profile with my display name and area.",
    ConsentType.observation_publication: "Publish my nature observations after moderation, using approximate locations only.",
    ConsentType.social_location_sharing: "Share my location with approved participants of a specific social ride.",
    ConsentType.diagnostics: "Send privacy-safe crash and diagnostics data.",
    ConsentType.marketing: "Send optional RideScapes news and updates.",
}


def describe_consents() -> list[dict[str, Any]]:
    return [
        {
            "consent_type": consent_type.value,
            "description": description,
            "version": "2026-11-01",
            "required": False,
        }
        for consent_type, description in CONSENT_DESCRIPTIONS.items()
    ]
