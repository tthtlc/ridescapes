"""Private saved places, reusable as Route Planner start and destination points."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import client_ip, get_current_user
from app.core.errors import AppError
from app.core.security import hash_ip
from app.db.session import get_db
from app.models.user import SavedPlace, User
from app.schemas.saved_places import SavedPlaceCreate, SavedPlaceUpdate
from app.services.audit import record_audit

router = APIRouter(prefix="/me/saved-places", tags=["Saved places"])

MAX_SAVED_PLACES = 200
PRIVACY_NOTE = (
    "Saved places are private to your account. They are not published on the public map, "
    "shared with other riders, or included in social rides."
)


def _serialize(place: SavedPlace) -> dict:
    return {
        "id": str(place.id),
        "name": place.name,
        "note": place.note,
        "lat": place.lat,
        "lng": place.lng,
        "source_layer": place.source_layer,
        "source_feature_id": place.source_feature_id,
        "source_url": place.source_url,
        "evidence_category": place.evidence_category.value if place.evidence_category else None,
        "evidence_status": place.evidence_status.value if place.evidence_status else None,
        "created_at": place.created_at.isoformat(),
        "updated_at": place.updated_at.isoformat(),
    }


async def _owned_place(db: AsyncSession, user: User, place_id: str) -> SavedPlace:
    try:
        saved_id = uuid.UUID(place_id)
    except ValueError as exc:
        raise AppError(404, "saved_place_not_found", "Saved place not found") from exc
    place = await db.get(SavedPlace, saved_id)
    if place is None or place.user_id != user.id:
        # Another user's place is reported as missing rather than forbidden so
        # the endpoint never confirms that an identifier exists.
        raise AppError(404, "saved_place_not_found", "Saved place not found")
    return place


def _audit_context(request: Request) -> dict:
    return {
        "request_id": request.headers.get(settings.request_id_header),
        "ip_hash": hash_ip(client_ip(request)),
    }


@router.get("")
async def list_saved_places(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = (
        await db.execute(
            select(SavedPlace)
            .where(SavedPlace.user_id == user.id)
            .order_by(SavedPlace.created_at.desc(), SavedPlace.name)
        )
    ).scalars().all()
    return {
        "items": [_serialize(place) for place in rows],
        "limit": MAX_SAVED_PLACES,
        "remaining": max(0, MAX_SAVED_PLACES - len(rows)),
        "note": PRIVACY_NOTE,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_saved_place(
    payload: SavedPlaceCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    count = (
        await db.execute(
            select(func.count()).select_from(SavedPlace).where(SavedPlace.user_id == user.id)
        )
    ).scalar_one()
    if count >= MAX_SAVED_PLACES:
        raise AppError(
            409,
            "saved_place_limit",
            f"You can save up to {MAX_SAVED_PLACES} places. Delete one before saving another.",
        )
    place = SavedPlace(user_id=user.id, **payload.model_dump())
    db.add(place)
    await db.flush()
    await record_audit(
        db,
        actor_id=user.id,
        action="saved_place.create",
        entity_type="saved_place",
        entity_id=place.id,
        after=_serialize(place),
        **_audit_context(request),
    )
    await db.commit()
    await db.refresh(place)
    return {
        **_serialize(place),
        "remaining": max(0, MAX_SAVED_PLACES - count - 1),
        "message": "Saved to your places.",
    }


@router.patch("/{place_id}")
async def update_saved_place(
    place_id: str,
    payload: SavedPlaceUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    place = await _owned_place(db, user, place_id)
    data = payload.model_dump(exclude_unset=True)
    if not data:
        return _serialize(place)
    before = _serialize(place)
    for field, value in data.items():
        setattr(place, field, value)
    await db.flush()
    # updated_at is refreshed from the server after the UPDATE; serialising an
    # expired attribute would trigger lazy IO outside the async greenlet.
    await db.refresh(place)
    await record_audit(
        db,
        actor_id=user.id,
        action="saved_place.update",
        entity_type="saved_place",
        entity_id=place.id,
        before=before,
        after=_serialize(place),
        **_audit_context(request),
    )
    await db.commit()
    await db.refresh(place)
    return _serialize(place)


@router.delete("/{place_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_saved_place(
    place_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    place = await _owned_place(db, user, place_id)
    before = _serialize(place)
    await db.delete(place)
    await record_audit(
        db,
        actor_id=user.id,
        action="saved_place.delete",
        entity_type="saved_place",
        entity_id=place.id,
        before=before,
        **_audit_context(request),
    )
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
