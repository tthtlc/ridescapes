"""Media upload, EXIF stripping, scanning hooks and signed content access."""

from __future__ import annotations

import io
import socket
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError
from PIL import Image, UnidentifiedImageError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import AppError
from app.core.logging import get_logger
from app.core.security import sha256_bytes, sign_media_url, verify_media_signature
from app.models.enums import MediaAccessPolicy, MediaKind, MediaScanStatus
from app.models.media import MediaAsset
from app.models.user import User

logger = get_logger(__name__)

ALLOWED_IMAGE_MIME = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_AUDIO_MIME = {"audio/mpeg", "audio/mp4", "audio/ogg", "audio/wav", "audio/webm"}


@dataclass
class StoredObject:
    key: str
    mime_type: str
    byte_size: int
    sha256: str
    width: int | None = None
    height: int | None = None
    duration: float | None = None
    exif_stripped: bool = False


def _extension(mime: str) -> str:
    return {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "audio/mpeg": ".mp3",
        "audio/mp4": ".m4a",
        "audio/ogg": ".ogg",
        "audio/wav": ".wav",
        "audio/webm": ".webm",
    }.get(mime, ".bin")


def _strip_image(data: bytes) -> tuple[bytes, str, int, int]:
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.load()
            width, height = image.size
            if width > 12000 or height > 12000:
                raise AppError(422, "image_too_large", "Image dimensions exceed the supported limit")
            if getattr(image, "is_animated", False):
                raise AppError(422, "animated_image_unsupported", "Animated images are not accepted")
            output = io.BytesIO()
            if image.mode in {"RGBA", "LA"}:
                image.convert("RGBA").save(output, format="PNG", optimize=True)
                mime = "image/png"
            else:
                image.convert("RGB").save(output, format="JPEG", quality=90, optimize=True)
                mime = "image/jpeg"
            return output.getvalue(), mime, width, height
    except UnidentifiedImageError as exc:
        raise AppError(422, "invalid_image", "The uploaded file is not a valid image") from exc


def _sniff_audio(data: bytes) -> bool:
    if data.startswith(b"ID3") or data[:2] == b"\xff\xfb" or data.startswith(b"OggS"):
        return True
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return True
    if data[4:8] == b"ftyp":
        return True
    if data[:4] == b"\x1aE\xdf\xa3":
        return True
    return False


def scan_bytes(data: bytes, filename: str) -> tuple[MediaScanStatus, str]:
    """Virus-scanning hook.

    Production requires a ClamAV daemon. Development can opt out explicitly;
    the scan engine is recorded on the asset so the choice is auditable.
    """
    if settings.clamav_host:
        try:
            with socket.create_connection((settings.clamav_host, settings.clamav_port), timeout=5) as sock:
                sock.sendall(b"zINSTREAM\0")
                chunk = 8192
                for start in range(0, len(data), chunk):
                    block = data[start : start + chunk]
                    sock.sendall(len(block).to_bytes(4, "big") + block)
                sock.sendall((0).to_bytes(4, "big"))
                response = sock.recv(1024).decode("utf-8", errors="replace").strip("\0\n")
            if response.endswith("OK"):
                return MediaScanStatus.clean, "clamav"
            return MediaScanStatus.rejected, f"clamav:{response[:200]}"
        except OSError as exc:
            logger.warning("clamav_scan_failed", error=str(exc), filename=filename)
            return MediaScanStatus.rejected, "clamav_unreachable"
    if settings.media_skip_scan:
        return MediaScanStatus.clean, "dev-skip"
    return MediaScanStatus.pending, "no_scanner"


def _local_path(key: str) -> Path:
    root = settings.media_path
    path = (root / key).resolve()
    if not str(path).startswith(str(root.resolve()) + "/"):
        raise AppError(400, "invalid_storage_key", "Invalid media storage path")
    return path


def _s3_client():
    import boto3

    return boto3.client(
        "s3",
        region_name=settings.s3_region,
        endpoint_url=settings.s3_endpoint_url,
        aws_access_key_id=settings.s3_access_key or None,
        aws_secret_access_key=settings.s3_secret_key or None,
    )


async def store_upload(
    db: AsyncSession,
    *,
    user: User | None,
    filename: str,
    mime_type: str,
    data: bytes,
    kind_hint: str | None = None,
    license_name: str | None = None,
    attribution: str | None = None,
    alt_text: str | None = None,
    is_public: bool = False,
    access_policy: MediaAccessPolicy = MediaAccessPolicy.private,
) -> MediaAsset:
    if not data:
        raise AppError(422, "empty_file", "The uploaded file is empty")
    kind = MediaKind(kind_hint) if kind_hint in {k.value for k in MediaKind} else None
    if kind is None:
        kind = MediaKind.audio if mime_type in ALLOWED_AUDIO_MIME else MediaKind.image
    max_mb = settings.media_max_audio_mb if kind == MediaKind.audio else settings.media_max_image_mb
    if len(data) > max_mb * 1024 * 1024:
        raise AppError(413, "file_too_large", f"Uploads are limited to {max_mb} MB for this media type")

    width = height = None
    exif_stripped = False
    if kind == MediaKind.image:
        if mime_type not in ALLOWED_IMAGE_MIME:
            raise AppError(422, "unsupported_media_type", "Only JPEG, PNG and WebP images are accepted")
        data, mime_type, width, height = _strip_image(data)
        exif_stripped = True
        if is_public and not (alt_text and alt_text.strip()):
            raise AppError(422, "alt_text_required", "Public images need alt text")
    elif kind == MediaKind.audio:
        if mime_type not in ALLOWED_AUDIO_MIME:
            raise AppError(422, "unsupported_media_type", "Only MP3, M4A, Ogg, WAV and WebM audio are accepted")
        if not _sniff_audio(data):
            raise AppError(422, "invalid_audio", "The uploaded file does not look like supported audio")
        if access_policy == MediaAccessPolicy.public:
            # Audio for heritage stories must remain gated by a stop unlock.
            access_policy = MediaAccessPolicy.stop_unlocked

    scan_status, scan_engine = scan_bytes(data, filename)
    if scan_status == MediaScanStatus.rejected:
        raise AppError(422, "scan_rejected", "The uploaded file did not pass the security scan")

    key = f"{datetime.now(UTC).strftime('%Y/%m/%d')}/{uuid.uuid4().hex}{_extension(mime_type)}"
    if settings.media_storage == "s3":
        try:
            client = _s3_client()
            client.put_object(
                Bucket=settings.s3_bucket,
                Key=key,
                Body=data,
                ContentType=mime_type,
                Metadata={"sha256": sha256_bytes(data), "scan": scan_status.value},
            )
        except (BotoCoreError, ClientError) as exc:
            logger.error("s3_upload_failed", error=str(exc))
            raise AppError(503, "storage_unavailable", "Media storage is temporarily unavailable") from exc
    else:
        path = _local_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    asset = MediaAsset(
        owner_id=user.id if user else None,
        kind=kind,
        storage_key=key,
        mime_type=mime_type,
        byte_size=len(data),
        sha256=sha256_bytes(data),
        width=width,
        height=height,
        license=license_name,
        attribution=attribution,
        alt_text=alt_text,
        is_public=is_public,
        access_policy=access_policy,
        scan_status=scan_status,
        scan_engine=scan_engine,
        exif_stripped=exif_stripped,
        metadata_json={"original_filename": Path(filename).name[:200]},
    )
    db.add(asset)
    await db.flush()
    return asset


async def read_media(asset: MediaAsset) -> bytes:
    if settings.media_storage == "s3":
        try:
            client = _s3_client()
            response = client.get_object(Bucket=settings.s3_bucket, Key=asset.storage_key)
            return response["Body"].read()
        except (BotoCoreError, ClientError) as exc:
            logger.error("s3_read_failed", error=str(exc))
            raise AppError(503, "storage_unavailable", "Media storage is temporarily unavailable") from exc
    path = _local_path(asset.storage_key)
    if not path.exists():
        raise AppError(404, "media_not_found", "Media file is missing")
    return path.read_bytes()


def verify_signed_access(asset_id: uuid.UUID, exp: int, policy: str, sig: str) -> bool:
    if policy not in {p.value for p in MediaAccessPolicy}:
        return False
    return verify_media_signature(str(asset_id), exp, policy, sig)


def media_url(asset: MediaAsset, *, override_policy: str | None = None) -> str:
    policy = override_policy or asset.access_policy.value
    expires = int(datetime.now(UTC).timestamp()) + settings.media_signed_url_ttl_seconds
    signature = sign_media_url(str(asset.id), datetime.fromtimestamp(expires, UTC), policy)
    return (
        f"{settings.api_v1_prefix}/media/{asset.id}/content"
        f"?exp={expires}&policy={policy}&sig={signature}"
    )


def media_summary(asset: MediaAsset, *, include_url: bool = True) -> dict[str, Any]:
    return {
        "id": str(asset.id),
        "kind": asset.kind.value,
        "mime_type": asset.mime_type,
        "width": asset.width,
        "height": asset.height,
        "license": asset.license,
        "attribution": asset.attribution,
        "alt_text": asset.alt_text,
        "is_public": asset.is_public,
        "access_policy": asset.access_policy.value,
        "url": media_url(asset) if include_url else None,
    }
