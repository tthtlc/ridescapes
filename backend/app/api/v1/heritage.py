"""Heritage story routes, sourced stops, offline packages and stop-gated audio."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, optional_user
from app.core.errors import AppError
from app.db.session import get_db
from app.models.enums import ReviewStatus, RouteKind, RouteStatus
from app.models.experience import HeritageStop, HeritageStopProgress, HeritageStory
from app.models.media import MediaAsset
from app.models.route import Route, RouteStop
from app.models.user import User
from app.schemas.experience import HeritageProgressRequest
from app.services.geo import to_geojson
from app.services.heritage import (
    active_progress,
    get_stop,
    heritage_stop_payload_for_route,
    playback_token_matches,
    progress_valid,
    stop_detail,
    stop_media_payload,
    stop_sources,
    unlock_stop,
)
from app.services.media import media_url
from app.services.route_service import get_route, route_detail

router = APIRouter(prefix="/heritage", tags=["Heritage"])


def _route_summary(route: Route, story_count: int, stop_count: int) -> dict:
    return {
        "id": str(route.id),
        "slug": route.slug,
        "title": route.title,
        "summary": route.summary,
        "themes": route.themes,
        "distance_m": route.distance_m,
        "duration_min_low": route.estimated_duration_min_low,
        "duration_min_high": route.estimated_duration_min_high,
        "is_loop": route.is_loop,
        "stop_count": stop_count,
        "story_count": story_count,
        "evidence_summary": route.evidence_summary,
        "route_version_id": str(route.route_version_id),
        "data_status": route.data_status,
        "published_at": route.published_at.isoformat() if route.published_at else None,
    }


async def _published_heritage_routes(db: AsyncSession) -> list[Route]:
    return (
        await db.execute(
            select(Route)
            .where(
                Route.kind == RouteKind.heritage,
                Route.status == RouteStatus.published,
                Route.deleted_at.is_(None),
            )
            .order_by(Route.published_at.desc().nullslast(), Route.title)
        )
    ).scalars().all()


@router.get("/themes")
async def heritage_themes(db: AsyncSession = Depends(get_db)):
    routes = await _published_heritage_routes(db)
    counter: Counter[str] = Counter()
    for route in routes:
        for theme in route.themes or []:
            counter[theme] += 1
    return {
        "themes": [
            {
                "slug": theme,
                "name": theme.replace("-", " ").title(),
                "route_count": count,
            }
            for theme, count in sorted(counter.items())
        ],
        "note": "Themes are editorial groupings, not official heritage classifications.",
    }


@router.get("/routes")
async def list_heritage_routes(db: AsyncSession = Depends(get_db)):
    routes = await _published_heritage_routes(db)
    items = []
    for route in routes:
        story_count = len(
            (
                await db.execute(
                    select(HeritageStory.id).where(
                        HeritageStory.route_id == route.id,
                        HeritageStory.review_status == ReviewStatus.approved,
                    )
                )
            ).scalars().all()
        )
        stop_count = len(
            (
                await db.execute(
                    select(HeritageStop.id).where(
                        HeritageStop.route_id == route.id,
                        HeritageStop.review_status == ReviewStatus.approved,
                    )
                )
            ).scalars().all()
        )
        items.append(_route_summary(route, story_count, stop_count))
    return {
        "items": items,
        "note": "Each narrative stop carries its own source list. Audio is unlocked only when stopped at the stop.",
    }


@router.get("/routes/{route_id}")
async def get_heritage_route(route_id: str, db: AsyncSession = Depends(get_db)):
    route = await get_route(db, route_id)
    if route.kind != RouteKind.heritage or route.status != RouteStatus.published:
        raise AppError(404, "heritage_route_not_found", "Heritage route not found")
    stops = await heritage_stop_payload_for_route(db, route.id)
    return {
        "route": await route_detail(db, route),
        "stops": stops,
        "review_before_departure": True,
        "audio_policy": {
            "requires_stopped_confirmation": True,
            "requires_stop_proximity_m": 75,
            "playback_requires_explicit_tap": True,
            "no_screen_while_riding_mode": "Show only a minimal route card and next-stop direction; require an explicit tap to open narrative.",
        },
        "content_note": "Factual content and editorial interpretation are separated in each stop detail.",
    }


@router.get("/routes/{route_id}/stops")
async def list_heritage_stops(route_id: str, db: AsyncSession = Depends(get_db)):
    route = await get_route(db, route_id)
    if route.kind != RouteKind.heritage or route.status != RouteStatus.published:
        raise AppError(404, "heritage_route_not_found", "Heritage route not found")
    stops = await heritage_stop_payload_for_route(db, route.id)
    return {"route_id": str(route.id), "items": stops}


@router.get("/stops/{stop_id}")
async def get_heritage_stop(
    stop_id: str,
    playback_token: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(optional_user),
):
    return await stop_detail(db, stop_id, user=user, playback_token_value=playback_token)


@router.get("/stops/{stop_id}/media")
async def get_heritage_stop_media(
    stop_id: str,
    playback_token: str | None = Query(default=None),
    x_playback_token: str | None = Header(default=None, alias="X-Playback-Token"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    token = playback_token or x_playback_token
    if not token:
        raise AppError(
            403,
            "playback_locked",
            "Audio media is locked. Arrive at the stop, confirm you have stopped, then request a playback token.",
        )
    stop, _rs, _story, _route = await get_stop(db, stop_id)
    progress = await active_progress(db, user.id, stop.id)
    if not progress_valid(progress):
        raise AppError(403, "playback_locked", "No active stop unlock. Confirm your arrival at the stop first.")
    if not playback_token_matches(progress, token):
        raise AppError(403, "playback_locked", "This playback token is invalid or has expired. Confirm your stop again.")
    return await stop_media_payload(db, stop_id, user=user, playback_token_value=token)


@router.post("/stops/{stop_id}/progress")
async def record_heritage_progress(
    stop_id: str,
    payload: HeritageProgressRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await unlock_stop(
        db,
        user,
        stop_id,
        lat=payload.lat,
        lng=payload.lng,
        stopped=payload.stopped,
        stopped_seconds=payload.stopped_seconds,
    )
    await db.commit()
    return result


@router.get("/routes/{route_id}/progress")
async def route_progress(
    route_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    route = await get_route(db, route_id)
    rows = (
        await db.execute(
            select(HeritageStopProgress, HeritageStop)
            .join(HeritageStop, HeritageStop.id == HeritageStopProgress.stop_id)
            .where(
                HeritageStopProgress.route_id == route.id,
                HeritageStopProgress.user_id == user.id,
            )
            .order_by(HeritageStop.sequence)
        )
    ).all()
    return {
        "route_id": str(route.id),
        "items": [
            {
                "stop_id": str(stop.id),
                "stop_title": stop.title,
                "status": progress.status.value,
                "unlocked_until": progress.unlocked_until.isoformat() if progress.unlocked_until else None,
                "audio_available": progress_valid(progress),
                "completed_at": progress.completed_at.isoformat() if progress.completed_at else None,
            }
            for progress, stop in rows
        ],
    }


@router.get("/routes/{route_id}/offline-package")
async def heritage_offline_package(route_id: str, db: AsyncSession = Depends(get_db)):
    route = await get_route(db, route_id)
    if route.kind != RouteKind.heritage:
        raise AppError(404, "heritage_route_not_found", "Heritage route not found")
    detail = await route_detail(db, route)
    stops = (
        await db.execute(
            select(HeritageStop, RouteStop)
            .join(RouteStop, RouteStop.id == HeritageStop.route_stop_id)
            .where(
                HeritageStop.route_id == route.id,
                HeritageStop.review_status == ReviewStatus.approved,
            )
            .order_by(HeritageStop.sequence)
        )
    ).all()
    package_stops = []
    for stop, route_stop in stops:
        sources = await stop_sources(db, stop.id)
        image = await db.get(MediaAsset, stop.image_media_id) if stop.image_media_id else None
        package_stops.append(
            {
                "id": str(stop.id),
                "sequence": stop.sequence,
                "title": stop.title,
                "short_text": stop.short_text,
                "long_text": stop.long_text,
                "transcript": stop.transcript,
                "languages": stop.languages,
                "sources": [
                    {
                        "title": source.title,
                        "publisher": source.publisher,
                        "url": source.url,
                        "citation": source.citation,
                        "supports_claim": source.supports_claim,
                        "accessed_at": source.accessed_at.isoformat(),
                    }
                    for source in sources
                ],
                "location": to_geojson(route_stop.location),
                "safe_stop": route_stop.safe_stop,
                "stopping_guidance": route_stop.stopping_guidance,
                "opening_hours": stop.opening_hours,
                "accessibility_notes": stop.accessibility_notes,
                "bicycle_parking_notes": stop.bicycle_parking_notes,
                "image_url": media_url(image) if image else None,
                "audio_included": False,
                "audio_note": "Audio is intentionally excluded from offline packages so stop-gated playback cannot be bypassed.",
            }
        )
    return {
        "package_version": "2026-11-01",
        "generated_at": datetime.now(UTC).isoformat(),
        "route": detail,
        "stops": package_stops,
        "offline_notes": [
            "Text, citations and public images can be cached offline.",
            "Heritage audio remains unavailable until you are at the stop and explicitly confirm you have stopped.",
            "No basemap tiles are bundled; cache tiles in the client according to the tile provider's terms.",
        ],
        "content_review": "All included stops have review_status=approved and a non-empty source list.",
    }
