"""Route discovery, planning, details and exports."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import get_current_user, get_editor, optional_user
from app.core.errors import AppError
from app.db.session import get_db
from app.models.enums import RouteKind, RouteStatus, UserRole
from app.models.route import PreviewReview, Route, RouteStop, RouteVariant
from app.models.user import User
from app.schemas.route import PreviewReviewCreate, RouteCreate, RoutePreviewRequest, RouteUpdate
from app.services.audit import record_audit
from app.services.content_policy import assert_public_copy_allowed
from app.services.elevation import profile_for_route
from app.services.geo import haversine_m, to_geojson, wkt_line
from app.services.route_planner import preview_route
from app.services.route_service import (
    create_route,
    get_route,
    get_route_by_slug,
    route_detail,
    route_geojson,
    route_gpx,
    route_lighting,
    serialize_route_summary,
    serialize_stop,
)
from app.services.weather import weather_preview

router = APIRouter(prefix="/routes", tags=["Routes"])


@router.post("/preview")
async def preview(
    payload: RoutePreviewRequest,
    db: AsyncSession = Depends(get_db),
):
    preferences = payload.preferences
    start = (payload.start.lat, payload.start.lng)
    end = (payload.end.lat, payload.end.lng) if payload.end else start
    return await preview_route(
        db,
        start=start,
        end=end,
        is_loop=payload.is_loop,
        loop_distance_km=payload.loop_distance_km,
        pace=preferences.pace,
        avoid_steep_climbs=preferences.avoid_steep_climbs,
        max_gradient_pct=preferences.max_gradient_pct,
        avoid_unverified=preferences.avoid_unverified_connectors
        or "avoid_unverified_connectors" in preferences.accessibility_needs,
    )


@router.post("/preview/reviews", status_code=status.HTTP_201_CREATED)
async def submit_preview_review(
    payload: PreviewReviewCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Store a rider's review of an ephemeral route-preview section.

    Preview routes are not saved, so the review keeps a snapshot of the section
    and a hash of its geometry. Sign-in is required.
    """
    coords = payload.geometry.coordinates if payload.geometry else None
    geometry = wkt_line(coords) if coords else None
    geometry_hash = (
        hashlib.sha256(
            json.dumps(coords, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        if coords
        else None
    )
    review = PreviewReview(
        user_id=user.id,
        route_start_lat=payload.route_start.lat,
        route_start_lng=payload.route_start.lng,
        route_end_lat=payload.route_end.lat,
        route_end_lng=payload.route_end.lng,
        section_name=payload.section_name,
        section_kind=payload.section_kind,
        source_category=payload.source_category,
        source_segment_ids=payload.source_segment_ids,
        geometry_hash=geometry_hash,
        geometry=geometry,
        verdict=payload.verdict,
        issue_category=payload.issue_category,
        note=payload.note.strip() if payload.note else None,
    )
    db.add(review)
    await db.flush()
    await record_audit(
        db,
        actor_id=user.id,
        action="route_preview.review",
        entity_type="preview_review",
        entity_id=review.id,
        after={
            "verdict": review.verdict,
            "issue_category": review.issue_category,
            "section_kind": review.section_kind,
            "source_segment_ids": review.source_segment_ids,
        },
    )
    await db.commit()
    return {
        "id": str(review.id),
        "created_at": review.created_at.isoformat(),
        "verdict": review.verdict,
        "message": (
            "Review submitted. It helps moderators prioritise evidence checks; "
            "it does not verify the section by itself."
        ),
    }


@router.get("")
async def list_routes(
    kind: RouteKind | None = None,
    theme: str | None = Query(default=None, max_length=80),
    near_lat: float | None = Query(default=None, ge=-90, le=90),
    near_lng: float | None = Query(default=None, ge=-180, le=180),
    radius_m: float = Query(default=10000, ge=100, le=50000),
    include_geometry: bool = False,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(optional_user),
):
    stmt = select(Route).where(
        Route.deleted_at.is_(None),
        Route.status == RouteStatus.published,
    )
    if user is not None and user.role in {
        UserRole.content_editor,
        UserRole.moderator,
        UserRole.admin,
    }:
        # Staff can ask for drafts via status filter; public callers only see published.
        pass
    if kind:
        stmt = stmt.where(Route.kind == kind)
    if theme:
        stmt = stmt.where(Route.themes.contains([theme]))
    if near_lat is not None and near_lng is not None:
        point = func.ST_SetSRID(func.ST_MakePoint(near_lng, near_lat), 4326)
        stmt = stmt.where(func.ST_DWithin(Route.start_point, point, radius_m / 111_320))
    stmt = stmt.order_by(Route.published_at.desc().nullslast(), Route.title).limit(limit).offset(offset)
    routes = (await db.execute(stmt)).scalars().all()
    items = []
    for route in routes:
        item = serialize_route_summary(route, include_geometry=include_geometry)
        if near_lat is not None and near_lng is not None:
            start = to_geojson(route.start_point) or {}
            coords = start.get("coordinates")
            if coords:
                item["distance_from_you_m"] = round(haversine_m(near_lat, near_lng, coords[1], coords[0]), 1)
        items.append(item)
    return {
        "items": items,
        "limit": limit,
        "offset": offset,
        "has_more": len(items) == limit,
        "note": "Only published routes are listed. Evidence status is shown per route; mapped geometry is not a safety claim.",
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_new_route(
    payload: RouteCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_editor),
):
    route = await create_route(db, payload, user=user)
    await db.commit()
    return await route_detail(db, route)


@router.get("/by-slug/{slug}")
async def get_route_slug(slug: str, db: AsyncSession = Depends(get_db)):
    route = await get_route_by_slug(db, slug)
    return await route_detail(db, route)


@router.get("/{route_id}")
async def get_route_detail(route_id: str, db: AsyncSession = Depends(get_db)):
    route = await get_route(db, route_id)
    if route.status != RouteStatus.published:
        raise AppError(404, "route_not_found", "Route not found")
    return await route_detail(db, route)


@router.patch("/{route_id}")
async def update_route(
    route_id: str,
    payload: RouteUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_editor),
):
    route = await get_route(db, route_id, include_archived=True)
    data = payload.model_dump(exclude_unset=True)
    for field in ("summary", "description"):
        if field in data:
            assert_public_copy_allowed(data[field], field=field)
    if data.get("status") == RouteStatus.published:
        from app.models.route import RouteEvidence

        evidence_count = (
            await db.execute(select(func.count(RouteEvidence.id)).where(RouteEvidence.route_id == route.id))
        ).scalar_one()
        if evidence_count == 0:
            raise AppError(422, "evidence_required", "Published routes require at least one evidence source")
        route.published_at = route.published_at or datetime.now(UTC)
    for field, value in data.items():
        setattr(route, field, value)
    await db.commit()
    return await route_detail(db, route)


@router.post("/{route_id}/publish")
async def publish_route(
    route_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_editor),
):
    route = await get_route(db, route_id, include_archived=True)
    assert_public_copy_allowed(route.summary, field="summary")
    assert_public_copy_allowed(route.description, field="description")
    from app.models.route import RouteEvidence

    evidence_count = (
        await db.execute(select(func.count(RouteEvidence.id)).where(RouteEvidence.route_id == route.id))
    ).scalar_one()
    if evidence_count == 0:
        raise AppError(422, "evidence_required", "Published routes require at least one evidence source")
    route.status = RouteStatus.published
    route.published_at = datetime.now(UTC)
    await db.commit()
    return await route_detail(db, route)


@router.get("/{route_id}/gpx")
async def download_gpx(route_id: str, db: AsyncSession = Depends(get_db)):
    route = await get_route(db, route_id)
    stops = (
        await db.execute(select(RouteStop).where(RouteStop.route_id == route.id).order_by(RouteStop.sequence))
    ).scalars().all()
    content = route_gpx(route, stops)
    return Response(
        content=content,
        media_type="application/gpx+xml",
        headers={
            "Content-Disposition": f'attachment; filename="ridescapes-{route.id}.gpx"',
            "X-Route-Version-Id": str(route.route_version_id),
            "X-Evidence-Summary": (route.evidence_summary or "")[:500],
        },
    )


@router.get("/{route_id}/geojson")
async def download_geojson(route_id: str, db: AsyncSession = Depends(get_db)):
    route = await get_route(db, route_id)
    return await route_geojson(db, route)


@router.get("/{route_id}/elevation")
async def route_elevation(
    route_id: str,
    sample_spacing_m: float = Query(default=50, ge=10, le=500),
    db: AsyncSession = Depends(get_db),
):
    route = await get_route(db, route_id)
    result = await profile_for_route(db, route, spacing_m=sample_spacing_m, persist=True)
    await db.commit()
    result["route_id"] = str(route.id)
    result["route_version_id"] = str(route.route_version_id)
    return result


@router.get("/{route_id}/lighting-evidence")
async def route_lighting_evidence(route_id: str, db: AsyncSession = Depends(get_db)):
    route = await get_route(db, route_id)
    return await route_lighting(db, route)


@router.get("/{route_id}/weather-preview")
async def route_weather(route_id: str, db: AsyncSession = Depends(get_db)):
    route = await get_route(db, route_id)
    point = to_geojson(route.start_point) or {}
    coords = point.get("coordinates", [103.85, 1.29])
    preview = await weather_preview(coords[1], coords[0])
    return {
        **preview,
        "route_id": str(route.id),
        "applies_to": "route start area, not the whole route",
        "disclaimer": "A forecast is not an observation and is not a street-level prediction.",
    }


@router.get("/{route_id}/stops")
async def route_stops(route_id: str, db: AsyncSession = Depends(get_db)):
    route = await get_route(db, route_id)
    stops = (
        await db.execute(select(RouteStop).where(RouteStop.route_id == route.id).order_by(RouteStop.sequence))
    ).scalars().all()
    return {"route_id": str(route.id), "items": [serialize_stop(stop) for stop in stops]}


@router.get("/{route_id}/variants")
async def route_variants(route_id: str, db: AsyncSession = Depends(get_db)):
    route = await get_route(db, route_id)
    variants = (
        await db.execute(select(RouteVariant).where(RouteVariant.route_id == route.id).order_by(RouteVariant.name))
    ).scalars().all()
    return {
        "route_id": str(route.id),
        "items": [
            {
                "id": str(variant.id),
                "name": variant.name,
                "description": variant.description,
                "distance_m": variant.distance_m,
                "difficulty_label": variant.difficulty_label,
                "geometry": to_geojson(variant.geometry),
                "is_default": variant.is_default,
                "tags": variant.tags,
                "provenance": variant.provenance,
            }
            for variant in variants
        ],
    }


@router.get("/{route_id}/offline-package")
async def offline_package(route_id: str, db: AsyncSession = Depends(get_db)):
    route = await get_route(db, route_id)
    detail = await route_detail(db, route)
    stops = (
        await db.execute(select(RouteStop).where(RouteStop.route_id == route.id).order_by(RouteStop.sequence))
    ).scalars().all()
    return {
        "package_version": "2026-11-01",
        "generated_at": datetime.now(UTC).isoformat(),
        "route": detail,
        "stops": [serialize_stop(stop) for stop in stops],
        "geojson": await route_geojson(db, route),
        "gpx_available_at": f"{settings.api_v1_prefix}/routes/{route.id}/gpx",
        "offline_notes": [
            "This package contains route text and public imagery references. Heritage audio remains gated by an in-app stop unlock.",
            "Cache basemap tiles yourself in the client if you need an offline map; OpenStreetMap tile usage policies apply.",
            "Route evidence can change. Re-download before a later ride.",
        ],
        "route_version_id": str(route.route_version_id),
    }
