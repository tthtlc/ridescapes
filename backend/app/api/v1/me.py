"""Profile, preferences, consents, privacy controls, notifications and data rights."""

from __future__ import annotations

import json
import re
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query, Request, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import client_ip, get_current_user
from app.core.errors import AppError
from app.core.security import hash_ip
from app.db.session import get_db
from app.models.enums import ConsentType
from app.models.experience import NatureObservation, PhotoItinerary
from app.models.moderation import Report
from app.models.social import RideLocationShare, RideParticipant, SocialRide
from app.models.user import (
    ConsentRecord,
    LocationRecord,
    Notification,
    Profile,
    RiderPreference,
    SavedPlace,
    User,
    UserBlock,
)
from app.schemas.auth import (
    BlockCreate,
    ConsentCreate,
    LocationRecordCreate,
    MeUpdate,
    PreferencesUpdate,
)
from app.services.audit import record_audit
from app.services.auth_tokens import revoke_all_sessions
from app.services.consents import (
    CONSENT_DESCRIPTIONS,
    active_consent,
    describe_consents,
    has_consent,
    set_consent,
)
from app.services.geo import to_geojson, wkt_point

router = APIRouter(prefix="/me", tags=["Profile and privacy"])
ADDRESS_LIKE = re.compile(r"\d|#|\bblk\b|\bblock\b", re.IGNORECASE)


class DeletionRequest(BaseModel):
    confirmation: str = Field(description='Type "DELETE" to confirm')
    reason: str | None = Field(default=None, max_length=1000)


async def _profile(db: AsyncSession, user: User) -> Profile:
    profile = (
        await db.execute(select(Profile).where(Profile.user_id == user.id))
    ).scalar_one_or_none()
    if profile is None:
        profile = Profile(user_id=user.id, public_profile=False, languages=["en"])
        db.add(profile)
        await db.flush()
    return profile


async def _prefs(db: AsyncSession, user: User) -> RiderPreference:
    prefs = (
        await db.execute(select(RiderPreference).where(RiderPreference.user_id == user.id))
    ).scalar_one_or_none()
    if prefs is None:
        prefs = RiderPreference(user_id=user.id)
        db.add(prefs)
        await db.flush()
    return prefs


def _profile_dict(profile: Profile) -> dict:
    return {
        "bio": profile.bio,
        "avatar_media_id": str(profile.avatar_media_id) if profile.avatar_media_id else None,
        "home_area": profile.home_area,
        "public_area": profile.public_area,
        "public_profile": profile.public_profile,
        "languages": profile.languages or [],
        "cycling_experience": profile.cycling_experience,
        "accessibility_notes": profile.accessibility_notes,
        "emergency_contact_name": profile.emergency_contact_name,
        "emergency_contact_phone": profile.emergency_contact_phone,
        "emergency_contact_consent": profile.emergency_contact_consent,
    }


def _prefs_dict(prefs: RiderPreference) -> dict:
    fields = [
        "pace_preference",
        "experience_level",
        "distance_min_km",
        "distance_max_km",
        "break_frequency_minutes",
        "interests",
        "group_size_preference",
        "beginner_friendly",
        "no_drop",
        "route_familiarity",
        "accessibility_needs",
        "avoid_steep_climbs",
        "max_gradient_preference_pct",
        "prefers_quiet_paths",
        "avoids_roads",
        "preferred_languages",
    ]
    return {field: getattr(prefs, field) for field in fields}


def _consent_dict(record: ConsentRecord) -> dict:
    return {
        "id": str(record.id),
        "consent_type": record.consent_type.value,
        "consent_version": record.consent_version,
        "granted": record.granted,
        "granted_at": record.granted_at.isoformat() if record.granted_at else None,
        "revoked_at": record.revoked_at.isoformat() if record.revoked_at else None,
        "context": record.context,
        "created_at": record.created_at.isoformat(),
    }


@router.get("")
async def get_me(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    profile = await _profile(db, user)
    prefs = await _prefs(db, user)
    return {
        "id": str(user.id),
        "email": user.email,
        "display_name": user.display_name,
        "role": user.role.value,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat(),
        "profile": _profile_dict(profile),
        "preferences": _prefs_dict(prefs),
    }


@router.patch("")
async def update_me(
    payload: MeUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    profile = await _profile(db, user)
    data = payload.model_dump(exclude_unset=True)
    if "display_name" in data:
        user.display_name = data.pop("display_name")
    if data.get("public_profile") is True and not await has_consent(
        db, user.id, ConsentType.public_profile
    ):
        raise AppError(
            403,
            "consent_required",
            "Grant the public_profile consent before enabling a public profile.",
        )
    for area_field in ("home_area", "public_area"):
        if data.get(area_field) and ADDRESS_LIKE.search(data[area_field]):
            raise AppError(
                422,
                "area_too_precise",
                f"{area_field} must be an approximate neighbourhood or planning area, not a street address or block number.",
            )
    before = _profile_dict(profile)
    for field, value in data.items():
        if hasattr(profile, field):
            setattr(profile, field, value)
    await record_audit(
        db,
        actor_id=user.id,
        action="profile.update",
        entity_type="user",
        entity_id=user.id,
        before=before,
        after=_profile_dict(profile),
        request_id=request.headers.get(settings.request_id_header),
        ip_hash=hash_ip(client_ip(request)),
    )
    await db.commit()
    return await get_me(db, user)


@router.get("/preferences")
async def get_preferences(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return _prefs_dict(await _prefs(db, user))


@router.patch("/preferences")
async def update_preferences(
    payload: PreferencesUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    prefs = await _prefs(db, user)
    data = payload.model_dump(exclude_unset=True)
    if (
        data.get("distance_min_km") is not None
        and data.get("distance_max_km") is not None
        and data["distance_min_km"] > data["distance_max_km"]
    ):
        raise AppError(422, "invalid_distance_range", "distance_min_km must not exceed distance_max_km")
    for field, value in data.items():
        setattr(prefs, field, value)
    await db.commit()
    return _prefs_dict(prefs)


@router.get("/consents")
async def get_consents(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    records = (
        await db.execute(
            select(ConsentRecord)
            .where(ConsentRecord.user_id == user.id)
            .order_by(ConsentRecord.created_at.desc())
        )
    ).scalars().all()
    active = []
    for consent_type in ConsentType:
        record = await active_consent(db, user.id, consent_type)
        active.append(
            {
                "consent_type": consent_type.value,
                "description": CONSENT_DESCRIPTIONS[consent_type],
                "granted": record is not None,
                "record": _consent_dict(record) if record else None,
            }
        )
    return {
        "available_consents": describe_consents(),
        "active": active,
        "history": [_consent_dict(record) for record in records],
        "note": "Consent records are stored separately from profile data and are never inferred from profile fields.",
    }


@router.post("/consents", status_code=status.HTTP_201_CREATED)
async def create_consent(
    payload: ConsentCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    record = await set_consent(
        db,
        user,
        payload.consent_type,
        granted=payload.granted,
        consent_version=payload.consent_version,
        context=payload.context,
        ip_hash=hash_ip(client_ip(request)),
    )
    if payload.consent_type == ConsentType.public_profile:
        profile = await _profile(db, user)
        profile.public_profile = payload.granted
    if payload.consent_type == ConsentType.social_location_sharing and not payload.granted:
        await db.execute(
            update(RideLocationShare)
            .where(RideLocationShare.user_id == user.id, RideLocationShare.sharing_enabled.is_(True))
            .values(sharing_enabled=False)
        )
    await record_audit(
        db,
        actor_id=user.id,
        action="consent.grant" if payload.granted else "consent.revoke",
        entity_type="consent_record",
        entity_id=record.id,
        after={"consent_type": payload.consent_type.value, "version": payload.consent_version},
        request_id=request.headers.get(settings.request_id_header),
        ip_hash=hash_ip(client_ip(request)),
    )
    await db.commit()
    return _consent_dict(record)


@router.delete("/location-history")
async def delete_location_history(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(delete(LocationRecord).where(LocationRecord.user_id == user.id))
    await record_audit(
        db,
        actor_id=user.id,
        action="location_history.delete",
        entity_type="user",
        entity_id=user.id,
        after={"deleted_records": result.rowcount or 0},
        request_id=request.headers.get(settings.request_id_header),
    )
    await db.commit()
    return {"deleted_records": result.rowcount or 0}


@router.get("/location-history")
async def list_location_history(
    limit: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = (
        await db.execute(
            select(LocationRecord)
            .where(LocationRecord.user_id == user.id)
            .order_by(LocationRecord.recorded_at.desc())
            .limit(limit)
        )
    ).scalars().all()
    items = []
    for row in rows:
        point = to_geojson(row.location) or {}
        coords = point.get("coordinates", [None, None])
        items.append(
            {
                "id": str(row.id),
                "lat": coords[1],
                "lng": coords[0],
                "accuracy_m": row.accuracy_m,
                "source": row.source,
                "recorded_at": row.recorded_at.isoformat(),
                "expires_at": row.expires_at.isoformat(),
            }
        )
    return {"items": items, "retention_days": settings.location_history_retention_days}


@router.post("/location-history", status_code=status.HTTP_201_CREATED)
async def add_location_record(
    payload: LocationRecordCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    consent = await active_consent(db, user.id, ConsentType.location_history_recording)
    if consent is None:
        raise AppError(
            403,
            "consent_required",
            "Grant the location_history_recording consent before recording ride locations. "
            "Browser sessions should not continuously record; use the Android foreground ride screen.",
        )
    ride_uuid = None
    if payload.ride_id:
        try:
            ride_uuid = uuid.UUID(payload.ride_id)
        except ValueError as exc:
            raise AppError(422, "invalid_ride_id", "Invalid ride id") from exc
        participant = (
            await db.execute(
                select(RideParticipant).where(
                    RideParticipant.ride_id == ride_uuid,
                    RideParticipant.user_id == user.id,
                    RideParticipant.status == "approved",
                )
            )
        ).scalar_one_or_none()
        if participant is None:
            raise AppError(403, "not_a_participant", "You are not an approved participant in this ride")
    if payload.recorded_at.tzinfo is None:
        observed_at = payload.recorded_at.replace(tzinfo=UTC)
    else:
        observed_at = payload.recorded_at
    record = LocationRecord(
        user_id=user.id,
        ride_id=ride_uuid,
        source="android_foreground",
        location=wkt_point(payload.lat, payload.lng),
        accuracy_m=payload.accuracy_m,
        recorded_at=observed_at,
        expires_at=datetime.now(UTC) + timedelta(days=settings.location_history_retention_days),
    )
    db.add(record)
    await db.commit()
    return {
        "id": str(record.id),
        "retention_days": settings.location_history_retention_days,
        "message": "Location record stored for the minimum retention period.",
    }


@router.get("/blocks")
async def list_blocks(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        await db.execute(
            select(UserBlock, User.display_name)
            .join(User, User.id == UserBlock.blocked_id)
            .where(UserBlock.blocker_id == user.id)
            .order_by(UserBlock.created_at.desc())
        )
    ).all()
    return {
        "items": [
            {
                "id": str(block.id),
                "blocked_user_id": str(block.blocked_id),
                "display_name": display_name,
                "reason": block.reason,
                "created_at": block.created_at.isoformat(),
            }
            for block, display_name in rows
        ],
        "note": "Blocked users cannot message you, join your rides, or appear in your matches.",
    }


@router.post("/blocks", status_code=status.HTTP_201_CREATED)
async def create_block(
    payload: BlockCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        blocked_id = uuid.UUID(payload.user_id)
    except ValueError as exc:
        raise AppError(422, "invalid_user_id", "Invalid user id") from exc
    if blocked_id == user.id:
        raise AppError(422, "cannot_block_self", "You cannot block yourself")
    target = await db.get(User, blocked_id)
    if target is None:
        raise AppError(404, "user_not_found", "User not found")
    existing = (
        await db.execute(
            select(UserBlock).where(UserBlock.blocker_id == user.id, UserBlock.blocked_id == blocked_id)
        )
    ).scalar_one_or_none()
    if existing:
        return {
            "id": str(existing.id),
            "blocked_user_id": str(blocked_id),
            "display_name": target.display_name,
            "reason": existing.reason,
            "created_at": existing.created_at.isoformat(),
        }
    block = UserBlock(blocker_id=user.id, blocked_id=blocked_id, reason=payload.reason)
    db.add(block)
    await db.flush()
    await db.commit()
    return {
        "id": str(block.id),
        "blocked_user_id": str(blocked_id),
        "display_name": target.display_name,
        "reason": block.reason,
        "created_at": block.created_at.isoformat(),
    }


@router.delete("/blocks/{block_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_block(
    block_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        bid = uuid.UUID(block_id)
    except ValueError as exc:
        raise AppError(404, "block_not_found", "Block not found") from exc
    block = await db.get(UserBlock, bid)
    if block is None or block.blocker_id != user.id:
        raise AppError(404, "block_not_found", "Block not found")
    await db.delete(block)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/notifications")
async def list_notifications(
    limit: int = Query(default=50, ge=1, le=100),
    unread_only: bool = False,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        stmt = stmt.where(Notification.read_at.is_(None))
    rows = (await db.execute(stmt.order_by(Notification.created_at.desc()).limit(limit))).scalars().all()
    return {
        "items": [
            {
                "id": str(row.id),
                "kind": row.kind.value,
                "title": row.title,
                "body": row.body,
                "data": row.data,
                "read_at": row.read_at.isoformat() if row.read_at else None,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ],
        "unread_count": sum(1 for row in rows if row.read_at is None),
    }


@router.patch("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        nid = uuid.UUID(notification_id)
    except ValueError as exc:
        raise AppError(404, "notification_not_found", "Notification not found") from exc
    notification = await db.get(Notification, nid)
    if notification is None or notification.user_id != user.id:
        raise AppError(404, "notification_not_found", "Notification not found")
    notification.read_at = datetime.now(UTC)
    await db.commit()
    return {"id": str(notification.id), "read": True}


@router.get("/export")
async def export_my_data(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    profile = await _profile(db, user)
    prefs = await _prefs(db, user)
    consents = (
        await db.execute(
            select(ConsentRecord).where(ConsentRecord.user_id == user.id).order_by(ConsentRecord.created_at)
        )
    ).scalars().all()
    observations = (
        await db.execute(
            select(NatureObservation).where(
                NatureObservation.user_id == user.id, NatureObservation.deleted_at.is_(None)
            )
        )
    ).scalars().all()
    itineraries = (
        await db.execute(
            select(PhotoItinerary).where(
                PhotoItinerary.user_id == user.id, PhotoItinerary.deleted_at.is_(None)
            )
        )
    ).scalars().all()
    reports = (
        await db.execute(select(Report).where(Report.reporter_id == user.id))
    ).scalars().all()
    hosted = (
        await db.execute(select(SocialRide).where(SocialRide.host_id == user.id))
    ).scalars().all()
    joined = (
        await db.execute(
            select(SocialRide)
            .join(RideParticipant, RideParticipant.ride_id == SocialRide.id)
            .where(RideParticipant.user_id == user.id)
        )
    ).scalars().all()
    locations = (
        await db.execute(select(LocationRecord).where(LocationRecord.user_id == user.id))
    ).scalars().all()
    saved_places = (
        await db.execute(
            select(SavedPlace)
            .where(SavedPlace.user_id == user.id)
            .order_by(SavedPlace.created_at)
        )
    ).scalars().all()
    payload = {
        "export_version": "2026-11-01",
        "generated_at": datetime.now(UTC).isoformat(),
        "account": {
            "id": str(user.id),
            "email": user.email,
            "display_name": user.display_name,
            "role": user.role.value,
            "created_at": user.created_at.isoformat(),
        },
        "profile": _profile_dict(profile),
        "preferences": _prefs_dict(prefs),
        "consents": [_consent_dict(record) for record in consents],
        "nature_observations": [
            {
                "id": str(obs.id),
                "note": obs.note,
                "observed_at": obs.observed_at.isoformat(),
                "location": to_geojson(obs.location),
                "review_status": obs.review_status.value,
            }
            for obs in observations
        ],
        "photo_itineraries": [
            {
                "id": str(it.id),
                "title": it.title,
                "date": it.itinerary_date.isoformat(),
                "status": it.status.value,
            }
            for it in itineraries
        ],
        "reports_filed": [
            {"id": str(report.id), "status": report.status.value, "description": report.description}
            for report in reports
        ],
        "social_rides_hosted": [{"id": str(ride.id), "title": ride.title} for ride in hosted],
        "social_rides_joined": [{"id": str(ride.id), "title": ride.title} for ride in joined],
        "location_records": [
            {"recorded_at": rec.recorded_at.isoformat(), "location": to_geojson(rec.location)}
            for rec in locations
        ],
        "saved_places": [
            {
                "id": str(place.id),
                "name": place.name,
                "note": place.note,
                "lat": place.lat,
                "lng": place.lng,
                "source_layer": place.source_layer,
                "source_feature_id": place.source_feature_id,
                "source_url": place.source_url,
                "evidence_category": (
                    place.evidence_category.value if place.evidence_category else None
                ),
                "evidence_status": place.evidence_status.value if place.evidence_status else None,
                "created_at": place.created_at.isoformat(),
            }
            for place in saved_places
        ],
        "notes": [
            "Other participants' private messages and precise locations are not included in this export.",
            "Moderation records may be retained in restricted audit logs as required for safety and legal obligations.",
        ],
    }
    await record_audit(
        db,
        actor_id=user.id,
        action="privacy.export",
        entity_type="user",
        entity_id=user.id,
        request_id=request.headers.get(settings.request_id_header),
    )
    await db.commit()
    return JSONResponse(
        content=json.loads(json.dumps(payload, default=str)),
        headers={"Content-Disposition": 'attachment; filename="ridescapes-export.json"'},
    )


@router.post("/deletion-request", status_code=status.HTTP_202_ACCEPTED)
async def request_deletion(
    payload: DeletionRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if payload.confirmation.strip().upper() != "DELETE":
        raise AppError(422, "confirmation_required", 'Type "DELETE" to confirm account deletion')
    original_email = user.email
    await revoke_all_sessions(db, user.id)
    await db.execute(delete(LocationRecord).where(LocationRecord.user_id == user.id))
    await db.execute(delete(SavedPlace).where(SavedPlace.user_id == user.id))
    await db.execute(
        update(PhotoItinerary)
        .where(PhotoItinerary.user_id == user.id)
        .values(deleted_at=datetime.now(UTC), is_private=True)
    )
    await db.execute(
        update(NatureObservation)
        .where(NatureObservation.user_id == user.id)
        .values(deleted_at=datetime.now(UTC), is_public=False)
    )
    profile = await _profile(db, user)
    profile.bio = None
    profile.home_area = None
    profile.public_area = None
    profile.public_profile = False
    profile.accessibility_notes = None
    profile.emergency_contact_name = None
    profile.emergency_contact_phone = None
    profile.emergency_contact_consent = False
    user.display_name = "Deleted rider"
    user.deleted_at = datetime.now(UTC)
    user.is_active = False
    # Preserve uniqueness without retaining the personal email address.
    user.email = f"deleted-{uuid.uuid4().hex}@deleted.invalid"
    await record_audit(
        db,
        actor_id=None,
        action="privacy.account_deletion",
        entity_type="user",
        entity_id=user.id,
        before={"email_hash": hash_ip(original_email)},
        after={"deleted_at": user.deleted_at.isoformat(), "reason": payload.reason},
        request_id=request.headers.get(settings.request_id_header),
        ip_hash=hash_ip(client_ip(request)),
    )
    await db.commit()
    return {
        "status": "deleted",
        "message": "Your account has been deactivated and personal profile data removed. Moderation and safety records are retained in restricted audit logs.",
    }
