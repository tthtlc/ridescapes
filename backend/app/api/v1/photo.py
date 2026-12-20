"""Photo ride viewpoints, private itineraries, sun conditions and publishing."""

from __future__ import annotations

import uuid
from collections import Counter
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.core.errors import AppError
from app.db.session import get_db
from app.models.enums import (
    EvidenceCategory,
    EvidenceStatus,
    PhotoItineraryStatus,
    RouteKind,
    RouteStatus,
    RouteStopKind,
    UserRole,
    ViewpointStatus,
)
from app.models.experience import PhotoItinerary, PhotoItineraryStop, Viewpoint
from app.models.route import Route
from app.models.user import User
from app.schemas.experience import (
    PhotoItineraryCreate,
    PhotoItineraryPublish,
    PhotoItineraryUpdate,
)
from app.schemas.route import RouteCreate, RouteEvidenceCreate, RouteStopCreate
from app.services.geo import to_geojson
from app.services.photo import (
    _viewpoint_payload,
    create_itinerary,
    itinerary_detail,
    published_viewpoints,
    recompute_itinerary,
)
from app.services.route_service import create_route, route_detail
from app.services.sun import SINGAPORE_TZ, sun_conditions
from app.services.weather import weather_preview

router = APIRouter(prefix="/photo", tags=["Photo rides"])


async def _owned_itinerary(db: AsyncSession, itinerary_id: str, user: User, *, write: bool = False) -> PhotoItinerary:
    try:
        iid = uuid.UUID(itinerary_id)
    except ValueError as exc:
        raise AppError(404, "itinerary_not_found", "Photo itinerary not found") from exc
    itinerary = await db.get(PhotoItinerary, iid)
    if itinerary is None or itinerary.deleted_at is not None:
        raise AppError(404, "itinerary_not_found", "Photo itinerary not found")
    is_owner = itinerary.user_id == user.id
    is_staff = user.role in {UserRole.moderator, UserRole.admin}
    if write and not is_owner:
        raise AppError(403, "forbidden", "You can only change your own photo itinerary")
    if not write and not (is_owner or is_staff):
        raise AppError(403, "forbidden", "This photo itinerary is private")
    return itinerary


@router.get("/themes")
async def photo_themes(db: AsyncSession = Depends(get_db)):
    viewpoints = await published_viewpoints(db)
    counter: Counter[str] = Counter()
    for viewpoint in viewpoints:
        for tag in (viewpoint.themes or []) + (viewpoint.subject_tags or []):
            counter[tag] += 1
    routes = (
        await db.execute(
            select(Route).where(
                Route.kind == RouteKind.photo,
                Route.status == RouteStatus.published,
                Route.deleted_at.is_(None),
            )
        )
    ).scalars().all()
    return {
        "themes": [
            {"slug": theme, "name": theme.replace("-", " ").title(), "viewpoint_count": count}
            for theme, count in sorted(counter.items())
        ],
        "routes": [
            {
                "id": str(route.id),
                "title": route.title,
                "summary": route.summary,
                "themes": route.themes,
                "distance_m": route.distance_m,
                "evidence_summary": route.evidence_summary,
            }
            for route in routes
        ],
        "note": "A viewpoint is a curated stopping place, not a guarantee of access, light or permission.",
    }


@router.get("/routes")
async def photo_routes(db: AsyncSession = Depends(get_db)):
    routes = (
        await db.execute(
            select(Route)
            .where(
                Route.kind == RouteKind.photo,
                Route.status == RouteStatus.published,
                Route.deleted_at.is_(None),
            )
            .order_by(Route.title)
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(route.id),
                "slug": route.slug,
                "title": route.title,
                "summary": route.summary,
                "description": route.description,
                "themes": route.themes,
                "distance_m": route.distance_m,
                "duration_min_low": route.estimated_duration_min_low,
                "duration_min_high": route.estimated_duration_min_high,
                "geometry": to_geojson(route.geometry),
                "evidence_summary": route.evidence_summary,
                "route_version_id": str(route.route_version_id),
                "is_demo": route.is_demo,
                "data_status": route.data_status,
            }
            for route in routes
        ]
    }


@router.get("/viewpoints")
async def list_viewpoints(
    theme: str | None = Query(default=None, max_length=80),
    subject: str | None = Query(default=None, max_length=80),
    bbox: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Viewpoint).where(Viewpoint.status == ViewpointStatus.published).order_by(Viewpoint.name)
    if theme:
        stmt = stmt.where(Viewpoint.themes.contains([theme]))
    if subject:
        stmt = stmt.where(Viewpoint.subject_tags.contains([subject]))
    if bbox:
        try:
            parts = [float(value) for value in bbox.split(",")]
        except ValueError as exc:
            raise AppError(422, "invalid_bbox", "bbox must be minLng,minLat,maxLng,maxLat") from exc
        if len(parts) != 4:
            raise AppError(422, "invalid_bbox", "bbox must be minLng,minLat,maxLng,maxLat")
        from sqlalchemy import func

        stmt = stmt.where(
            func.ST_Intersects(
                Viewpoint.location,
                func.ST_MakeEnvelope(parts[0], parts[1], parts[2], parts[3], 4326),
            )
        )
    viewpoints = (await db.execute(stmt.limit(limit))).scalars().all()
    return {
        "items": [_viewpoint_payload(viewpoint) for viewpoint in viewpoints],
        "attribution_note": "Each viewpoint carries its own source and permission notes. Re-check access before departure.",
    }


@router.get("/viewpoints/{viewpoint_id}")
async def get_viewpoint(viewpoint_id: str, db: AsyncSession = Depends(get_db)):
    try:
        vid = uuid.UUID(viewpoint_id)
    except ValueError as exc:
        raise AppError(404, "viewpoint_not_found", "Viewpoint not found") from exc
    viewpoint = await db.get(Viewpoint, vid)
    if viewpoint is None or viewpoint.status != ViewpointStatus.published:
        raise AppError(404, "viewpoint_not_found", "Viewpoint not found")
    payload = _viewpoint_payload(viewpoint)
    payload["sun_conditions_today"] = sun_conditions(
        datetime.now().date(), *_location_lat_lng(viewpoint)
    )
    payload["workflow"] = {
        "stop_first_then_photograph": True,
        "do_not_block_path": "Do not stop in a cycle lane, traffic lane or narrow shared path.",
        "park_bicycle_safely": "Move your bicycle fully off the path before setting up a photograph.",
        "do_not_trespass": "Remain in public areas or areas with explicit permission.",
    }
    return payload


def _location_lat_lng(viewpoint: Viewpoint) -> tuple[float, float]:
    geometry = to_geojson(viewpoint.location) or {}
    coords = geometry.get("coordinates", [1.29, 103.85])
    return coords[1], coords[0]


@router.get("/itineraries")
async def list_my_itineraries(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = (
        await db.execute(
            select(PhotoItinerary)
            .where(PhotoItinerary.user_id == user.id, PhotoItinerary.deleted_at.is_(None))
            .order_by(PhotoItinerary.itinerary_date.desc(), PhotoItinerary.created_at.desc())
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(itinerary.id),
                "title": itinerary.title,
                "theme": itinerary.theme,
                "subject": itinerary.subject,
                "itinerary_date": itinerary.itinerary_date.isoformat(),
                "start_time": itinerary.start_time.isoformat(),
                "stop_count": itinerary.stop_count,
                "status": itinerary.status.value,
                "is_private": itinerary.is_private,
                "published_route_id": str(itinerary.published_route_id) if itinerary.published_route_id else None,
                "photo_permission_confirmed": itinerary.photo_permission_confirmed,
                "summary": itinerary.arrival_estimates.get("summary") if itinerary.arrival_estimates else None,
            }
            for itinerary in rows
        ],
        "note": "Photo itineraries are private to their owner unless published as a curated route.",
    }


@router.post("/itineraries", status_code=201)
async def create_photo_itinerary(
    payload: PhotoItineraryCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    itinerary = await create_itinerary(
        db,
        user,
        title=payload.title,
        theme=payload.theme,
        subject=payload.subject,
        itinerary_date=payload.itinerary_date,
        start_time=payload.start_time,
        direction=payload.direction,
        stop_count=payload.stop_count,
        route_id=payload.route_id,
        viewpoint_ids=payload.viewpoint_ids,
        dwell_minutes=payload.dwell_minutes,
        is_private=payload.is_private,
    )
    await db.commit()
    return await itinerary_detail(db, itinerary)


@router.get("/itineraries/{itinerary_id}")
async def get_photo_itinerary(
    itinerary_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    itinerary = await _owned_itinerary(db, itinerary_id, user)
    return await itinerary_detail(db, itinerary)


@router.patch("/itineraries/{itinerary_id}")
async def update_photo_itinerary(
    itinerary_id: str,
    payload: PhotoItineraryUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    itinerary = await _owned_itinerary(db, itinerary_id, user, write=True)
    if payload.title is not None:
        itinerary.title = payload.title
    if payload.is_private is not None:
        if itinerary.status == PhotoItineraryStatus.published and payload.is_private:
            raise AppError(
                422,
                "published_itinerary_cannot_be_private",
                "A published photo route cannot be made private. Archive it or keep it public.",
            )
        itinerary.is_private = payload.is_private
    if payload.dwell_minutes is not None:
        await recompute_itinerary(db, itinerary, payload.dwell_minutes)
    await db.commit()
    return await itinerary_detail(db, itinerary)


@router.post("/itineraries/{itinerary_id}/publish")
async def publish_photo_itinerary(
    itinerary_id: str,
    payload: PhotoItineraryPublish,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    itinerary = await _owned_itinerary(db, itinerary_id, user, write=True)
    if itinerary.published_route_id is not None:
        raise AppError(409, "already_published", "This photo itinerary already has a published route")
    stops = (
        await db.execute(
            select(PhotoItineraryStop)
            .where(PhotoItineraryStop.itinerary_id == itinerary.id)
            .order_by(PhotoItineraryStop.sequence)
        )
    ).scalars().all()
    if len(stops) < 2:
        raise AppError(422, "too_few_stops", "A published photo route needs at least two stops")
    route = await db.get(Route, itinerary.route_id) if itinerary.route_id else None
    if route is None:
        raise AppError(422, "route_required", "This itinerary is not linked to a published route")
    route_create_stops = []
    for stop in stops:
        viewpoint = await db.get(Viewpoint, stop.viewpoint_id)
        if viewpoint is None:
            continue
        location = to_geojson(viewpoint.location) or {}
        ride_point = to_geojson(viewpoint.ride_line_point) or location
        route_create_stops.append(
            RouteStopCreate(
                sequence=stop.sequence,
                stop_kind=RouteStopKind.viewpoint,
                title=viewpoint.name,
                description=(
                    f"Photography stop. {viewpoint.safety_notes or ''} "
                    f"Permissions: {viewpoint.photography_permissions or 'check before publishing'}"
                ),
                location=location,
                ride_line_point=ride_point,
                safe_stop=True,
                stopping_guidance=(
                    "Stop first. Do not block the path. Park your bicycle safely. Do not trespass."
                ),
                access_notes=viewpoint.entrance_notes,
                photo_permission_notes=viewpoint.photography_permissions,
                public_area_label=None,
                is_public_location=True,
            )
        )
    itinerary.photo_permission_confirmed = True
    itinerary.status = PhotoItineraryStatus.published
    itinerary.is_private = False
    published = await create_route(
        db,
        RouteCreate(
            title=payload.title or itinerary.title,
            kind=RouteKind.photo,
            themes=[itinerary.theme],
            summary=(
                f"{itinerary.subject}. A rider-published photo itinerary with {len(route_create_stops)} viewpoints. "
                "Arrival times and sun positions are estimates; access and permissions must be rechecked."
            ),
            description=(
                "Riding instructions and photography stopping points are separate. "
                f"Publisher permission notes: {payload.permission_notes or 'not provided'}. "
                "Do not block paths, park bicycles safely and do not trespass."
            ),
            geometry=to_geojson(route.geometry),
            is_loop=route.is_loop,
            status=RouteStatus.published,
            stops=route_create_stops,
            evidence=[
                RouteEvidenceCreate(
                    evidence_category=EvidenceCategory.manual_curation,
                    evidence_status=EvidenceStatus.not_reviewed,
                    title="Photo permissions confirmed by publisher",
                    description=payload.permission_notes or "No additional permission notes supplied.",
                    limitations=(
                        "This is a user attestation. RideScapes does not independently verify photo permissions, "
                        "no-drone rules, tripod restrictions or private-property boundaries."
                    ),
                ),
                RouteEvidenceCreate(
                    evidence_category=EvidenceCategory.product_estimate,
                    evidence_status=EvidenceStatus.unverified,
                    title="Sun and arrival-time calculations",
                    description="Astronomical sun calculation plus route-based arrival estimates.",
                    limitations="Estimates only; weather, closures and site access can change.",
                ),
            ],
            source_note="Published from a private photo itinerary by the owner.",
        ),
        user=user,
    )
    itinerary.published_route_id = published.id
    await db.commit()
    return {
        "itinerary": await itinerary_detail(db, itinerary),
        "published_route": await route_detail(db, published),
        "moderation_note": "Published routes can be reported and hidden by moderators if permissions or safety are challenged.",
    }


@router.get("/itineraries/{itinerary_id}/sun-conditions")
async def itinerary_sun_conditions(
    itinerary_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    itinerary = await _owned_itinerary(db, itinerary_id, user)
    stops = (
        await db.execute(
            select(PhotoItineraryStop)
            .where(PhotoItineraryStop.itinerary_id == itinerary.id)
            .order_by(PhotoItineraryStop.sequence)
        )
    ).scalars().all()
    lat, lng = 1.283, 103.851
    if stops:
        first = await db.get(Viewpoint, stops[0].viewpoint_id)
        if first is not None:
            lat, lng = _location_lat_lng(first)
    return {
        "itinerary_id": str(itinerary.id),
        "itinerary_date": itinerary.itinerary_date.isoformat(),
        "basis": "first photography viewpoint",
        "conditions": sun_conditions(itinerary.itinerary_date, lat, lng),
        "per_stop": itinerary.arrival_estimates.get("stops", []),
        "limitations": [
            "Astronomical calculations do not account for buildings, trees, haze or weather.",
            "Golden- and blue-hour windows are sun-altitude estimates for the photographing point only.",
        ],
    }


@router.get("/itineraries/{itinerary_id}/weather-preview")
async def itinerary_weather(
    itinerary_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    itinerary = await _owned_itinerary(db, itinerary_id, user)
    stops = (
        await db.execute(
            select(PhotoItineraryStop)
            .where(PhotoItineraryStop.itinerary_id == itinerary.id)
            .order_by(PhotoItineraryStop.sequence)
        )
    ).scalars().all()
    lat, lng = 1.283, 103.851
    if stops:
        first = await db.get(Viewpoint, stops[0].viewpoint_id)
        if first is not None:
            lat, lng = _location_lat_lng(first)
    if itinerary.itinerary_date != datetime.now(SINGAPORE_TZ).date():
        return {
            "available": False,
            "reason": (
                "NEA's public forecast is a 2-hour nowcast. It is not available for this itinerary date; "
                "check again on the day and confirm conditions at each viewpoint."
            ),
            "itinerary_id": str(itinerary.id),
            "itinerary_date": itinerary.itinerary_date.isoformat(),
            "applies_to": "first photography viewpoint area",
            "disclaimer": "RideScapes does not present a current nowcast as a forecast for a future date.",
        }
    preview = await weather_preview(lat, lng)
    return {
        **preview,
        "itinerary_id": str(itinerary.id),
        "itinerary_date": itinerary.itinerary_date.isoformat(),
        "applies_to": "first photography viewpoint area",
        "disclaimer": (
            "Current 2-hour NEA nowcast for the start area, not a prediction for your itinerary start time "
            "or each viewpoint. Check again before departure."
        ),
    }
