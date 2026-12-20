"""Nature observation rides, guidance, observation categories and moderation-aware logs."""

from __future__ import annotations

import uuid
from collections import Counter
from datetime import UTC
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, optional_user
from app.core.errors import AppError
from app.db.session import get_db
from app.models.enums import ReviewStatus, RouteKind, RouteStatus, SensitivityLevel, UserRole
from app.models.experience import NatureGuidance, NatureStop
from app.models.route import Route, RouteStop
from app.models.user import User
from app.schemas.experience import (
    ObservationCreate,
    ObservationReportRequest,
    ObservationUpdate,
)
from app.services.geo import to_geojson
from app.services.observations import (
    categories,
    category_payload,
    create_observation,
    moderation_status,
    observation_detail,
    public_feed,
    report_observation,
    update_observation,
)
from app.services.route_service import get_route, route_detail

router = APIRouter(prefix="/nature", tags=["Nature observation"])
SGT = ZoneInfo("Asia/Singapore")


@router.get("/themes")
async def nature_themes(db: AsyncSession = Depends(get_db)):
    routes = (
        await db.execute(
            select(Route).where(
                Route.kind == RouteKind.nature,
                Route.status == RouteStatus.published,
                Route.deleted_at.is_(None),
            )
        )
    ).scalars().all()
    counter: Counter[str] = Counter()
    for route in routes:
        for theme in route.themes or []:
            counter[theme] += 1
    return {
        "themes": [
            {"slug": theme, "name": theme.replace("-", " ").title(), "route_count": count}
            for theme, count in sorted(counter.items())
        ],
        "observation_themes_note": "Themes describe observation interests, not a species-identification service.",
    }


@router.get("/routes")
async def list_nature_routes(db: AsyncSession = Depends(get_db)):
    routes = (
        await db.execute(
            select(Route)
            .where(
                Route.kind == RouteKind.nature,
                Route.status == RouteStatus.published,
                Route.deleted_at.is_(None),
            )
            .order_by(Route.title)
        )
    ).scalars().all()
    items = []
    for route in routes:
        stops = (
            await db.execute(
                select(NatureStop).where(NatureStop.route_id == route.id).order_by(NatureStop.sequence)
            )
        ).scalars().all()
        items.append(
            {
                "id": str(route.id),
                "slug": route.slug,
                "title": route.title,
                "summary": route.summary,
                "themes": route.themes,
                "distance_m": route.distance_m,
                "duration_min_low": route.estimated_duration_min_low,
                "duration_min_high": route.estimated_duration_min_high,
                "stop_count": len(stops),
                "evidence_summary": route.evidence_summary,
                "route_version_id": str(route.route_version_id),
                "data_status": route.data_status,
                "sensitive_location_policy": "Exact sensitive wildlife locations are never published.",
            }
        )
    return {"items": items}


@router.get("/routes/{route_id}")
async def get_nature_route(route_id: str, db: AsyncSession = Depends(get_db)):
    route = await get_route(db, route_id)
    if route.kind != RouteKind.nature or route.status != RouteStatus.published:
        raise AppError(404, "nature_route_not_found", "Nature route not found")
    rows = (
        await db.execute(
            select(NatureStop, RouteStop)
            .join(RouteStop, RouteStop.id == NatureStop.route_stop_id)
            .where(NatureStop.route_id == route.id)
            .order_by(NatureStop.sequence)
        )
    ).all()
    guidance = (
        await db.execute(
            select(NatureGuidance).where(
                (NatureGuidance.route_id == route.id) | (NatureGuidance.route_id.is_(None)),
                NatureGuidance.review_status == ReviewStatus.approved,
            ).order_by(NatureGuidance.category, NatureGuidance.title)
        )
    ).scalars().all()
    return {
        "route": await route_detail(db, route),
        "stops": [_nature_stop_payload(stop, route_stop) for stop, route_stop in rows],
        "guidance": [
            {
                "id": str(item.id),
                "title": item.title,
                "body": item.body,
                "category": item.category,
                "source_url": item.source_url,
                "publisher": item.publisher,
                "reviewed_at": item.reviewed_at.isoformat() if item.reviewed_at else None,
            }
            for item in guidance
        ],
        "stop_and_observe": {
            "arrival_workflow": "Navigation pauses at the stop, then the observation prompt is shown.",
            "conservation": "Observe from a distance, never feed or approach wildlife, and do not publish exact sensitive locations.",
            "screen_policy": "Do not look at the screen while riding. Stop fully before observing or recording.",
        },
    }


def _nature_stop_payload(stop: NatureStop, route_stop: RouteStop) -> dict:
    location = (
        to_geojson(route_stop.location)
        if stop.public_location and stop.sensitivity != SensitivityLevel.restricted
        else None
    )
    return {
        "id": str(stop.id),
        "route_id": str(stop.route_id),
        "sequence": stop.sequence,
        "name": stop.name,
        "habitat": stop.habitat,
        "observation_prompt": stop.observation_prompt,
        "seasonal_notes": stop.seasonal_notes,
        "conservation_notes": stop.conservation_notes,
        "sensitivity": stop.sensitivity.value,
        "public_location": stop.public_location,
        "public_area_label": stop.public_area_label,
        "location": location,
        "location_note": (
            "Exact coordinates withheld to protect sensitive wildlife."
            if location is None
            else "This is a designated stopping place, not a wildlife location."
        ),
        "safety": {
            "safe_stop": route_stop.safe_stop,
            "stopping_guidance": route_stop.stopping_guidance,
            "access_notes": route_stop.access_notes,
        },
        "source_url": stop.source_url,
    }


@router.get("/stops/{stop_id}")
async def get_nature_stop(stop_id: str, db: AsyncSession = Depends(get_db)):
    try:
        sid = uuid.UUID(stop_id)
    except ValueError as exc:
        raise AppError(404, "nature_stop_not_found", "Nature stop not found") from exc
    stop = await db.get(NatureStop, sid)
    if stop is None:
        raise AppError(404, "nature_stop_not_found", "Nature stop not found")
    route_stop = await db.get(RouteStop, stop.route_stop_id)
    route = await db.get(Route, stop.route_id)
    if route_stop is None or route is None or route.status != RouteStatus.published:
        raise AppError(404, "nature_stop_not_found", "Nature stop not found")
    payload = _nature_stop_payload(stop, route_stop)
    guidance = (
        await db.execute(
            select(NatureGuidance).where(
                (NatureGuidance.route_id == route.id) | (NatureGuidance.route_id.is_(None)),
                NatureGuidance.review_status == ReviewStatus.approved,
            )
        )
    ).scalars().all()
    payload["guidance"] = [
        {"title": item.title, "body": item.body, "category": item.category, "source_url": item.source_url}
        for item in guidance
    ]
    return payload


@router.get("/observation-categories")
async def list_observation_categories(db: AsyncSession = Depends(get_db)):
    return {
        "items": [category_payload(category) for category in await categories(db)],
        "consent_note": "Publishing a public observation requires the observation_publication consent, stored separately from your profile.",
        "data_use": {
            "publication": "Approved observations show an approximate location and your note, never your exact coordinates.",
            "moderation": "Every public observation enters a moderator queue.",
            "withdrawal": "You can edit your observation; edits to approved items return to review. Account deletion hides your observations.",
        },
    }


@router.post("/observations", status_code=201)
async def create_nature_observation(
    payload: ObservationCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    observed_at = payload.observed_at
    if observed_at.tzinfo is None:
        observed_at = observed_at.replace(tzinfo=SGT)
    observed_at = observed_at.astimezone(UTC)
    result = await create_observation(
        db,
        user,
        category_slug=payload.category_slug,
        note=payload.note,
        observed_at=observed_at,
        lat=payload.lat,
        lng=payload.lng,
        route_id=payload.route_id,
        nature_stop_id=payload.nature_stop_id,
        photo_media_id=payload.photo_media_id,
        publish_requested=payload.publish_requested,
        data_use_acknowledged=payload.data_use_acknowledged,
        consent_version=payload.consent_version,
        public_area_label=payload.public_area_label,
    )
    await db.commit()
    result["next_step"] = (
        "Submitted to moderation. It will not appear publicly until approved."
        if payload.publish_requested
        else "Saved privately. You can request publication later by editing and submitting for review."
    )
    return result


@router.get("/observations")
async def list_nature_observations(
    mine: bool = False,
    category: str | None = Query(default=None, max_length=80),
    route_id: str | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(optional_user),
):
    return await public_feed(
        db,
        user=user,
        mine=mine,
        category_slug=category,
        route_id=route_id,
        limit=limit,
        offset=offset,
    )


@router.get("/observations/{observation_id}")
async def get_nature_observation(
    observation_id: str,
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(optional_user),
):
    moderator = user is not None and user.role in {UserRole.moderator, UserRole.admin}
    return await observation_detail(db, observation_id, user, moderator=moderator)


@router.patch("/observations/{observation_id}")
async def edit_nature_observation(
    observation_id: str,
    payload: ObservationUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await update_observation(
        db,
        user,
        observation_id,
        note=payload.note,
        photo_media_id=payload.photo_media_id,
    )
    await db.commit()
    return result


@router.post("/observations/{observation_id}/report", status_code=201)
async def report_nature_observation(
    observation_id: str,
    payload: ObservationReportRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    report = await report_observation(
        db, user, observation_id, reason=payload.reason, details=payload.details
    )
    await db.commit()
    return {
        "report_id": str(report.id),
        "status": report.status.value,
        "message": "A moderator will review this concern. Your identity is visible to moderators only.",
    }


@router.get("/observations/{observation_id}/moderation-status")
async def get_observation_moderation_status(
    observation_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    moderator = user.role in {UserRole.moderator, UserRole.admin}
    return await moderation_status(db, observation_id, user, moderator=moderator)
