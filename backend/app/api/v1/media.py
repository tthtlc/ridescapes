"""Media upload and signed content delivery."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, Header, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, optional_user
from app.core.errors import AppError
from app.db.session import get_db
from app.models.enums import MediaAccessPolicy, MediaScanStatus
from app.models.media import MediaAsset
from app.models.user import User
from app.services.heritage import playback_allowed
from app.services.media import (
    media_summary,
    read_media,
    store_upload,
    verify_signed_access,
)

router = APIRouter(prefix="/media", tags=["Media"])


@router.post("", status_code=201)
async def upload_media(
    file: UploadFile = File(...),
    kind: str | None = Form(default=None),
    license_name: str | None = Form(default=None),
    attribution: str | None = Form(default=None),
    alt_text: str | None = Form(default=None),
    is_public: bool = Form(default=False),
    access_policy: str = Form(default="private"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if is_public and not license_name:
        raise AppError(422, "license_required", "Public media needs a license and attribution")
    try:
        policy = MediaAccessPolicy(access_policy)
    except ValueError as exc:
        raise AppError(422, "invalid_access_policy", "Unknown media access policy") from exc
    data = await file.read()
    asset = await store_upload(
        db,
        user=user,
        filename=file.filename or "upload",
        mime_type=file.content_type or "application/octet-stream",
        data=data,
        kind_hint=kind,
        license_name=license_name,
        attribution=attribution,
        alt_text=alt_text,
        is_public=is_public,
        access_policy=policy,
    )
    await db.commit()
    return media_summary(asset)


@router.get("/{media_id}/content")
async def get_media_content(
    media_id: str,
    exp: int = Query(),
    policy: str = Query(),
    sig: str = Query(),
    playback_token: str | None = Query(default=None),
    x_playback_token: str | None = Header(default=None, alias="X-Playback-Token"),
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(optional_user),
):
    try:
        mid = uuid.UUID(media_id)
    except ValueError as exc:
        raise AppError(404, "media_not_found", "Media not found") from exc
    if not verify_signed_access(mid, exp, policy, sig):
        raise AppError(403, "invalid_media_signature", "Media link is invalid or has expired")
    asset = await db.get(MediaAsset, mid)
    if asset is None or asset.deleted_at is not None:
        raise AppError(404, "media_not_found", "Media not found")
    if asset.scan_status == MediaScanStatus.rejected:
        raise AppError(403, "media_rejected", "Media failed security scanning")
    if asset.access_policy == MediaAccessPolicy.stop_unlocked:
        token = playback_token or x_playback_token
        if user is None or not token:
            raise AppError(
                403,
                "playback_locked",
                "Stop-gated audio requires an authenticated request and a stop-unlock playback token.",
            )
        if not await playback_allowed(db, asset.id, user, token):
            raise AppError(
                403,
                "playback_locked",
                "This audio is only available after an active stop unlock at the linked heritage stop.",
            )
    data = await read_media(asset)
    cache = (
        "public, max-age=3600"
        if asset.access_policy == MediaAccessPolicy.public
        else "private, no-store"
    )
    return Response(
        content=data,
        media_type=asset.mime_type,
        headers={
            "Cache-Control": cache,
            "Content-Disposition": f'inline; filename="ridescapes-{asset.id}{_safe_ext(asset.mime_type)}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


def _safe_ext(mime: str) -> str:
    return {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "audio/mpeg": ".mp3",
        "audio/mp4": ".m4a",
        "audio/ogg": ".ogg",
        "audio/wav": ".wav",
        "audio/webm": ".webm",
    }.get(mime, "")
