"""Heritage content serialization and stop-gated audio playback."""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import playback_token
from app.models.enums import HeritageProgressStatus, ReviewStatus, RouteStatus
from app.models.experience import (
    HeritageStop,
    HeritageStopProgress,
    HeritageStopSource,
    HeritageStory,
)
from app.models.media import MediaAsset
from app.models.route import Route, RouteStop
from app.models.user import User
from app.services.geo import point_within_m, to_geojson
from app.services.media import media_summary, media_url


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def serialize_source(source: HeritageStopSource) -> dict[str, Any]:
    return {
        "title": source.title,
        "publisher": source.publisher,
        "url": source.url,
        "citation": source.citation,
        "supports_claim": source.supports_claim,
        "accessed_at": source.accessed_at.isoformat(),
        "is_primary": source.is_primary,
    }


async def get_stop(db: AsyncSession, stop_id: str) -> tuple[HeritageStop, RouteStop, HeritageStory | None, Route]:
    try:
        sid = uuid.UUID(stop_id)
    except ValueError as exc:
        raise AppError(404, "heritage_stop_not_found", "Heritage stop not found") from exc
    stop = await db.get(HeritageStop, sid)
    if stop is None:
        raise AppError(404, "heritage_stop_not_found", "Heritage stop not found")
    route_stop = await db.get(RouteStop, stop.route_stop_id)
    route = await db.get(Route, stop.route_id)
    if route_stop is None or route is None or route.status != RouteStatus.published:
        raise AppError(404, "heritage_stop_not_found", "Heritage stop not found")
    story = await db.get(HeritageStory, stop.story_id) if stop.story_id else None
    return stop, route_stop, story, route


async def stop_sources(db: AsyncSession, stop_id: uuid.UUID) -> list[HeritageStopSource]:
    return (
        await db.execute(
            select(HeritageStopSource)
            .where(HeritageStopSource.stop_id == stop_id)
            .order_by(HeritageStopSource.is_primary.desc(), HeritageStopSource.title)
        )
    ).scalars().all()


async def active_progress(db: AsyncSession, user_id: uuid.UUID, stop_id: uuid.UUID):
    return (
        await db.execute(
            select(HeritageStopProgress).where(
                HeritageStopProgress.user_id == user_id,
                HeritageStopProgress.stop_id == stop_id,
            )
        )
    ).scalar_one_or_none()


def progress_valid(progress: HeritageStopProgress | None) -> bool:
    return bool(
        progress
        and progress.unlocked_until
        and progress.unlocked_until > datetime.now(UTC)
        and progress.playback_token_hash
    )


def playback_token_matches(progress: HeritageStopProgress | None, token: str | None) -> bool:
    if not token or not progress_valid(progress):
        return False
    return progress.playback_token_hash == _hash_token(token)


async def unlock_stop(
    db: AsyncSession,
    user: User,
    stop_id: str,
    *,
    lat: float,
    lng: float,
    stopped: bool,
    stopped_seconds: int,
) -> dict[str, Any]:
    stop, route_stop, story, route = await get_stop(db, stop_id)
    if stop.review_status != ReviewStatus.approved:
        raise AppError(404, "heritage_stop_not_found", "Heritage stop not found")
    sources = await stop_sources(db, stop.id)
    if not sources:
        raise AppError(
            409,
            "content_withheld",
            "This stop has no source attribution, so its narrative and audio are withheld.",
        )
    if not stopped or stopped_seconds < 3:
        raise AppError(
            409,
            "not_stopped",
            "Audio is only available after you stop in a safe place and confirm it for at least 3 seconds.",
        )
    distance = point_within_m(route_stop, lat, lng)
    if distance > settings.heritage_unlock_radius_m:
        raise AppError(
            422,
            "not_at_stop",
            "You are not at this designated stop yet. Audio unlocks only at the stop.",
            details={"distance_m": round(distance, 1), "radius_m": settings.heritage_unlock_radius_m},
        )
    token = playback_token()
    now = datetime.now(UTC)
    expires = now + timedelta(minutes=settings.heritage_unlock_minutes)
    progress = await active_progress(db, user.id, stop.id)
    if progress is None:
        progress = HeritageStopProgress(
            user_id=user.id,
            route_id=stop.route_id,
            stop_id=stop.id,
        )
        db.add(progress)
    progress.status = HeritageProgressStatus.unlocked
    progress.distance_m = round(distance, 1)
    progress.playback_token_hash = _hash_token(token)
    progress.unlocked_until = expires
    progress.stopped_confirmed_at = now
    await db.flush()
    return {
        "stop_id": str(stop.id),
        "route_id": str(stop.route_id),
        "status": "unlocked",
        "playback_token": token,
        "unlocked_until": expires.isoformat(),
        "distance_m": round(distance, 1),
        "message": (
            "Audio unlocked for this stop. RideScapes relies on your explicit stopped confirmation; "
            "it cannot verify that you are stationary. Do not operate the phone while moving."
        ),
        "safety": "Park safely off the path before opening audio controls.",
    }


async def media_for_stop(
    db: AsyncSession, stop: HeritageStop, *, playback_token_value: str | None = None, user: User | None
) -> dict[str, Any]:
    image = await db.get(MediaAsset, stop.image_media_id) if stop.image_media_id else None
    long_audio = await db.get(MediaAsset, stop.audio_media_id) if stop.audio_media_id else None
    short_audio = await db.get(MediaAsset, stop.short_audio_media_id) if stop.short_audio_media_id else None
    unlocked = False
    active_unlock = False
    if user is not None:
        progress = await active_progress(db, user.id, stop.id)
        active_unlock = progress_valid(progress)
        if playback_token_value:
            unlocked = bool(
                active_unlock
                and progress.playback_token_hash == _hash_token(playback_token_value)
            )
    audio = []
    for name, asset in (("long", long_audio), ("short", short_audio)):
        if asset is None:
            continue
        item = media_summary(asset, include_url=False)
        item["variation"] = name
        item["locked"] = not unlocked
        if unlocked:
            url = media_url(asset)
            if playback_token_value:
                url = f"{url}&playback_token={playback_token_value}"
            item["url"] = url
        audio.append(item)
    return {
        "image": media_summary(image) if image else None,
        "audio": audio,
        "audio_locked": not unlocked,
        "audio_unlock_active": active_unlock,
        "unlock_policy": (
            f"Audio unlocks only within {settings.heritage_unlock_radius_m:.0f} m of this designated stop "
            f"and after an explicit stopped confirmation, for {settings.heritage_unlock_minutes} minutes."
        ),
    }


async def stop_detail(
    db: AsyncSession,
    stop_id: str,
    *,
    user: User | None = None,
    playback_token_value: str | None = None,
) -> dict[str, Any]:
    stop, route_stop, story, route = await get_stop(db, stop_id)
    if stop.review_status != ReviewStatus.approved:
        raise AppError(404, "heritage_stop_not_found", "Heritage stop not found")
    sources = await stop_sources(db, stop.id)
    if not sources:
        raise AppError(
            409,
            "content_withheld",
            "This stop has no source attribution, so its narrative is withheld.",
        )
    media = await media_for_stop(
        db, stop, playback_token_value=playback_token_value, user=user
    )
    story_payload = None
    if story is not None:
        story_payload = {
            "id": str(story.id),
            "title": story.title,
            "themes": story.themes,
            "summary": story.summary,
            "short_text": story.short_text,
            "long_text": story.long_text,
            "factual_content": story.factual_content,
            "editorial_interpretation": story.editorial_interpretation,
            "transcript": story.transcript,
            "languages": story.languages,
            "review_status": story.review_status.value,
            "published_at": story.published_at.isoformat() if story.published_at else None,
        }
    return {
        "id": str(stop.id),
        "route_id": str(stop.route_id),
        "route_title": route.title,
        "sequence": stop.sequence,
        "title": stop.title,
        "short_text": stop.short_text,
        "long_text": stop.long_text,
        "transcript": stop.transcript,
        "languages": stop.languages,
        "opening_hours": stop.opening_hours,
        "admission_notes": stop.admission_notes,
        "accessibility_notes": stop.accessibility_notes,
        "bicycle_parking_notes": stop.bicycle_parking_notes,
        "factual_vs_interpretation": {
            "factual_content": story.factual_content if story else stop.long_text,
            "editorial_interpretation": story.editorial_interpretation if story else None,
            "note": "Editorial interpretation is clearly separated from sourced factual content.",
        },
        "sources": [serialize_source(source) for source in sources],
        "review_status": stop.review_status.value,
        "published_at": stop.published_at.isoformat() if stop.published_at else None,
        "location": to_geojson(route_stop.location),
        "route_stop": {
            "id": str(route_stop.id),
            "title": route_stop.title,
            "safe_stop": route_stop.safe_stop,
            "stopping_guidance": route_stop.stopping_guidance,
            "access_notes": route_stop.access_notes,
            "bicycle_parking_notes": stop.bicycle_parking_notes,
        },
        "story": story_payload,
        "media": media,
        "audio_playback_rule": "Audio can only be requested after a server-recorded stop unlock.",
    }


async def stop_media_payload(
    db: AsyncSession, stop_id: str, *, user: User, playback_token_value: str
) -> dict[str, Any]:
    stop, _route_stop, _story, _route = await get_stop(db, stop_id)
    return await media_for_stop(db, stop, playback_token_value=playback_token_value, user=user)


async def playback_allowed(db: AsyncSession, media_id: uuid.UUID, user: User, token: str | None) -> bool:
    if not token:
        return False
    stops = (
        await db.execute(
            select(HeritageStop).where(
                (HeritageStop.audio_media_id == media_id)
                | (HeritageStop.short_audio_media_id == media_id)
            )
        )
    ).scalars().all()
    for stop in stops:
        progress = await active_progress(db, user.id, stop.id)
        if progress_valid(progress) and progress.playback_token_hash == _hash_token(token):
            return True
    return False


async def heritage_stop_payload_for_route(db: AsyncSession, route_id: uuid.UUID) -> list[dict[str, Any]]:
    stops = (
        await db.execute(
            select(HeritageStop, RouteStop)
            .join(RouteStop, RouteStop.id == HeritageStop.route_stop_id)
            .where(HeritageStop.route_id == route_id)
            .order_by(HeritageStop.sequence)
        )
    ).all()
    payload = []
    for stop, route_stop in stops:
        if stop.review_status != ReviewStatus.approved:
            continue
        payload.append(
            {
                "id": str(stop.id),
                "sequence": stop.sequence,
                "title": stop.title,
                "short_text": stop.short_text,
                "long_text": stop.long_text,
                "languages": stop.languages,
                "opening_hours": stop.opening_hours,
                "accessibility_notes": stop.accessibility_notes,
                "bicycle_parking_notes": stop.bicycle_parking_notes,
                "location": to_geojson(route_stop.location),
                "safe_stop": route_stop.safe_stop,
                "stopping_guidance": route_stop.stopping_guidance,
                "has_audio": bool(stop.audio_media_id or stop.short_audio_media_id),
                "audio_unlock_required": True,
            }
        )
    return payload
