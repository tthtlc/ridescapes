"""Citizen-science observations with consent, approximate locations and moderation."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import AppError
from app.models.enums import (
    ConsentType,
    ObservationReviewStatus,
    ReportStatus,
    ReportTargetType,
    SensitivityLevel,
)
from app.models.experience import (
    NatureObservation,
    NatureStop,
    ObservationCategory,
)
from app.models.media import MediaAsset
from app.models.moderation import ModerationAction, Report, ReportCategory
from app.models.route import Route, RouteStop
from app.models.user import User
from app.services.consents import require_consent
from app.services.geo import snap_coordinate, to_geojson, wkt_point
from app.services.media import media_summary


def status_label(review_status: ObservationReviewStatus) -> str:
    if review_status == ObservationReviewStatus.approved:
        return "verified_by_reviewer"
    if review_status in {ObservationReviewStatus.not_reviewed, ObservationReviewStatus.pending_review}:
        return "not_reviewed"
    return "not_published"


def serialize_observation(
    observation: NatureObservation,
    *,
    category: ObservationCategory | None,
    is_owner: bool,
    is_moderator: bool = False,
    photo: MediaAsset | None = None,
) -> dict[str, Any]:
    public_point = to_geojson(observation.approximate_location)
    exact_point = to_geojson(observation.location)
    show_exact = is_owner or is_moderator
    return {
        "id": str(observation.id),
        "note": observation.note,
        "observed_at": observation.observed_at.isoformat(),
        "category": (
            {
                "slug": category.slug,
                "name": category.name,
                "description": category.description,
                "seasonal_notes": category.seasonal_notes,
            }
            if category
            else None
        ),
        "location": exact_point if show_exact else public_point,
        "approximate_location": public_point,
        "public_area_label": observation.public_area_label,
        "review_status": observation.review_status.value,
        "status_label": status_label(observation.review_status),
        "observed_by_user": True,
        "verified_by_reviewer": observation.review_status == ObservationReviewStatus.approved,
        "not_reviewed": observation.review_status
        in {ObservationReviewStatus.not_reviewed, ObservationReviewStatus.pending_review},
        "sensitivity": observation.sensitivity.value,
        "public_precision_m": observation.public_precision_m,
        "is_public": observation.is_public,
        "photo": media_summary(photo) if photo else None,
        "created_at": observation.created_at.isoformat(),
        "location_policy": (
            "Exact coordinates are visible to the observer and moderators only. Public views use an approximate, "
            "grid-snapped point."
            if show_exact
            else "Public approximate location only. Exact coordinates are not exposed."
        ),
    }


async def _category(db: AsyncSession, slug: str) -> ObservationCategory:
    category = (
        await db.execute(
            select(ObservationCategory).where(
                ObservationCategory.slug == slug, ObservationCategory.is_active.is_(True)
            )
        )
    ).scalar_one_or_none()
    if category is None:
        raise AppError(422, "unknown_observation_category", "Unknown observation category")
    return category


async def create_observation(
    db: AsyncSession,
    user: User,
    *,
    category_slug: str,
    note: str,
    observed_at: datetime,
    lat: float | None,
    lng: float | None,
    route_id: str | None,
    nature_stop_id: str | None,
    photo_media_id: str | None,
    publish_requested: bool,
    data_use_acknowledged: bool,
    consent_version: str,
    public_area_label: str | None,
) -> dict[str, Any]:
    category = await _category(db, category_slug)
    consent = None
    if publish_requested:
        if not data_use_acknowledged:
            raise AppError(
                422,
                "data_use_acknowledgement_required",
                "Acknowledge the data-use disclosure before requesting public publication.",
            )
        consent = await require_consent(db, user.id, ConsentType.observation_publication)
        if not (lat is not None or public_area_label):
            raise AppError(
                422,
                "approximate_location_required",
                "Public observations need an approximate location or a public area label.",
            )
    route_uuid = None
    if route_id:
        try:
            route_uuid = uuid.UUID(route_id)
        except ValueError as exc:
            raise AppError(422, "invalid_route_id", "Invalid route id") from exc
        if await db.get(Route, route_uuid) is None:
            raise AppError(404, "route_not_found", "Route not found")
    stop_uuid = None
    if nature_stop_id:
        try:
            stop_uuid = uuid.UUID(nature_stop_id)
        except ValueError as exc:
            raise AppError(422, "invalid_nature_stop_id", "Invalid nature stop id") from exc
        if await db.get(NatureStop, stop_uuid) is None:
            raise AppError(404, "nature_stop_not_found", "Nature stop not found")
    photo = None
    if photo_media_id:
        try:
            media_uuid = uuid.UUID(photo_media_id)
        except ValueError as exc:
            raise AppError(422, "invalid_photo_media_id", "Invalid photo media id") from exc
        photo = await db.get(MediaAsset, media_uuid)
        if photo is None or photo.owner_id != user.id:
            raise AppError(403, "photo_not_owned", "You can only attach your own uploaded media")
    precision = (
        settings.sensitive_observation_default_precision_m
        if category.sensitivity_default in {SensitivityLevel.sensitive, SensitivityLevel.restricted}
        else settings.observation_public_precision_m
    )
    approx = None
    if lat is not None and lng is not None:
        approx_lat, approx_lng = snap_coordinate(lat, lng, precision)
        approx = wkt_point(approx_lat, approx_lng)
    if category.sensitivity_default == SensitivityLevel.restricted and publish_requested:
        raise AppError(
            422,
            "restricted_category_private_only",
            "This category is private-only to protect sensitive wildlife. Record it privately or use a general habitat category.",
        )
    observation = NatureObservation(
        user_id=user.id,
        category_id=category.id,
        route_id=route_uuid,
        nature_stop_id=stop_uuid,
        observed_at=observed_at,
        location=wkt_point(lat, lng) if lat is not None and lng is not None else None,
        approximate_location=approx,
        public_area_label=public_area_label,
        note=note,
        photo_media_id=photo.id if photo else None,
        review_status=(
            ObservationReviewStatus.pending_review
            if publish_requested
            else ObservationReviewStatus.not_reviewed
        ),
        sensitivity=category.sensitivity_default,
        public_precision_m=precision,
        consent_record_id=consent.id if consent else None,
        data_use_acknowledged=data_use_acknowledged,
        is_public=False,
    )
    db.add(observation)
    await db.flush()
    return serialize_observation(
        observation, category=category, is_owner=True, photo=photo
    )


async def update_observation(
    db: AsyncSession, user: User, observation_id: str, *, note: str | None, photo_media_id: str | None
) -> dict[str, Any]:
    try:
        oid = uuid.UUID(observation_id)
    except ValueError as exc:
        raise AppError(404, "observation_not_found", "Observation not found") from exc
    observation = await db.get(NatureObservation, oid)
    if observation is None or observation.deleted_at is not None:
        raise AppError(404, "observation_not_found", "Observation not found")
    if observation.user_id != user.id:
        raise AppError(403, "forbidden", "You can only edit your own observations")
    if note is not None:
        observation.note = note
    if photo_media_id is not None:
        try:
            media_uuid = uuid.UUID(photo_media_id)
        except ValueError as exc:
            raise AppError(422, "invalid_photo_media_id", "Invalid photo media id") from exc
        photo = await db.get(MediaAsset, media_uuid)
        if photo is None or photo.owner_id != user.id:
            raise AppError(403, "photo_not_owned", "You can only attach your own uploaded media")
        observation.photo_media_id = photo.id
    if observation.review_status == ObservationReviewStatus.approved:
        # Edited public content returns to the moderation queue.
        observation.review_status = ObservationReviewStatus.pending_review
        observation.is_public = False
        observation.moderated_at = None
        observation.moderated_by = None
        observation.moderation_note = "Edited after approval; re-review required."
    category = await db.get(ObservationCategory, observation.category_id) if observation.category_id else None
    photo = await db.get(MediaAsset, observation.photo_media_id) if observation.photo_media_id else None
    return serialize_observation(observation, category=category, is_owner=True, photo=photo)


async def observation_for_user(
    db: AsyncSession, observation_id: str, user: User | None, *, moderator: bool = False
) -> NatureObservation:
    try:
        oid = uuid.UUID(observation_id)
    except ValueError as exc:
        raise AppError(404, "observation_not_found", "Observation not found") from exc
    observation = await db.get(NatureObservation, oid)
    if observation is None or observation.deleted_at is not None:
        raise AppError(404, "observation_not_found", "Observation not found")
    owner = user is not None and observation.user_id == user.id
    if not (owner or moderator or observation.is_public):
        raise AppError(404, "observation_not_found", "Observation not found")
    return observation


async def observation_detail(
    db: AsyncSession, observation_id: str, user: User | None, *, moderator: bool = False
) -> dict[str, Any]:
    observation = await observation_for_user(db, observation_id, user, moderator=moderator)
    owner = user is not None and observation.user_id == user.id
    category = await db.get(ObservationCategory, observation.category_id) if observation.category_id else None
    photo = await db.get(MediaAsset, observation.photo_media_id) if observation.photo_media_id else None
    return serialize_observation(
        observation, category=category, is_owner=owner, is_moderator=moderator, photo=photo
    )


async def public_feed(
    db: AsyncSession,
    *,
    user: User | None,
    mine: bool,
    category_slug: str | None,
    route_id: str | None,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    stmt = select(NatureObservation).where(NatureObservation.deleted_at.is_(None))
    if mine:
        if user is None:
            raise AppError(401, "not_authenticated", "Sign in to view your observations")
        stmt = stmt.where(NatureObservation.user_id == user.id)
    else:
        stmt = stmt.where(
            NatureObservation.is_public.is_(True),
            NatureObservation.review_status == ObservationReviewStatus.approved,
            NatureObservation.sensitivity != SensitivityLevel.restricted,
        )
    if category_slug:
        category = await _category(db, category_slug)
        stmt = stmt.where(NatureObservation.category_id == category.id)
    if route_id:
        try:
            rid = uuid.UUID(route_id)
        except ValueError as exc:
            raise AppError(422, "invalid_route_id", "Invalid route id") from exc
        stmt = stmt.where(NatureObservation.route_id == rid)
    rows = (
        await db.execute(stmt.order_by(NatureObservation.observed_at.desc()).limit(limit).offset(offset))
    ).scalars().all()
    categories = {
        category.id: category
        for category in (
            await db.execute(select(ObservationCategory))
        ).scalars().all()
    }
    photos = {
        asset.id: asset
        for asset in (
            await db.execute(
                select(MediaAsset).where(
                    MediaAsset.id.in_([row.photo_media_id for row in rows if row.photo_media_id])
                )
            )
        ).scalars().all()
    } if rows else {}
    items = [
        serialize_observation(
            row,
            category=categories.get(row.category_id),
            is_owner=bool(user and row.user_id == user.id),
            photo=photos.get(row.photo_media_id),
        )
        for row in rows
    ]
    return {
        "items": items,
        "limit": limit,
        "offset": offset,
        "has_more": len(items) == limit,
        "policy": {
            "public_feed": "Approved observations only; exact locations are never exposed publicly.",
            "moderation": "Public observations enter a moderation queue before publication.",
            "sensitive_wildlife": "Sensitive categories use approximate zones and are never mapped exactly.",
        },
    }


async def moderation_status(db: AsyncSession, observation_id: str, user: User, *, moderator: bool) -> dict[str, Any]:
    observation = await observation_for_user(db, observation_id, user, moderator=moderator)
    actions = (
        await db.execute(
            select(ModerationAction)
            .where(
                ModerationAction.target_type == "nature_observation",
                ModerationAction.target_id == observation.id,
            )
            .order_by(ModerationAction.created_at)
        )
    ).scalars().all()
    return {
        "observation_id": str(observation.id),
        "review_status": observation.review_status.value,
        "status_label": status_label(observation.review_status),
        "is_public": observation.is_public,
        "moderation_note": observation.moderation_note,
        "moderated_at": observation.moderated_at.isoformat() if observation.moderated_at else None,
        "history": [
            {
                "action": action.action.value,
                "reason": action.reason,
                "notes": action.notes,
                "created_at": action.created_at.isoformat(),
            }
            for action in actions
        ],
        "appeal_note": "If a public observation is rejected, you can appeal through the report/appeal workflow.",
    }


async def report_observation(
    db: AsyncSession, user: User, observation_id: str, *, reason: str, details: str | None
) -> Report:
    observation = await observation_for_user(db, observation_id, user)
    category = (
        await db.execute(select(ReportCategory).where(ReportCategory.slug == "observation_concern"))
    ).scalar_one_or_none()
    if category is None:
        category = ReportCategory(
            slug="observation_concern",
            name="Observation concern",
            description="A concern about the accuracy, safety or appropriateness of an observation.",
            applies_to=["nature_observation"],
            requires_verification=True,
            default_severity=2,
        )
        db.add(category)
        await db.flush()
    route_stop = None
    if observation.nature_stop_id:
        nature_stop = await db.get(NatureStop, observation.nature_stop_id)
        if nature_stop and nature_stop.route_stop_id:
            route_stop = await db.get(RouteStop, nature_stop.route_stop_id)
    if route_stop is None and observation.route_id:
        route_stop = (
            await db.execute(
                select(RouteStop).where(RouteStop.route_id == observation.route_id).limit(1)
            )
        ).scalar_one_or_none()
    if route_stop is None:
        raise AppError(
            422,
            "report_link_required",
            "This observation is not linked to a route stop, so it cannot be attached to a spatial report. Contact moderation instead.",
        )
    report = Report(
        reporter_id=user.id,
        category_id=category.id,
        target_type=ReportTargetType.route_stop,
        target_id=route_stop.id,
        route_id=observation.route_id,
        route_stop_id=route_stop.id,
        point_of_interest_type="nature_observation",
        point_of_interest_id=observation.id,
        description=f"{reason}\n\n{details or ''}".strip(),
        status=ReportStatus.submitted,
        severity=category.default_severity,
        is_public=False,
    )
    db.add(report)
    await db.flush()
    return report


async def categories(db: AsyncSession) -> list[ObservationCategory]:
    return (
        await db.execute(
            select(ObservationCategory)
            .where(ObservationCategory.is_active.is_(True))
            .order_by(ObservationCategory.name)
        )
    ).scalars().all()


def category_payload(category: ObservationCategory) -> dict[str, Any]:
    return {
        "id": str(category.id),
        "slug": category.slug,
        "name": category.name,
        "description": category.description,
        "icon": category.icon,
        "sensitivity_default": category.sensitivity_default.value,
        "requires_review": category.requires_review,
        "seasonal_notes": category.seasonal_notes,
        "publication_note": "Public observations are moderated and shown with approximate locations only.",
    }
