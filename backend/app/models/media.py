"""Media assets with licensing, attribution and scan metadata."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, SoftDeleteMixin, UUIDMixin, enum_column
from app.models.enums import MediaAccessPolicy, MediaKind, MediaScanStatus


class MediaAsset(UUIDMixin, SoftDeleteMixin, Base):
    __tablename__ = "media_assets"

    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    kind: Mapped[MediaKind] = mapped_column(enum_column(MediaKind, "media_kind"), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), unique=True, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(120), nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(sa.Float, nullable=True)
    license: Mapped[str | None] = mapped_column(String(160), nullable=True)
    attribution: Mapped[str | None] = mapped_column(Text, nullable=True)
    alt_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    access_policy: Mapped[MediaAccessPolicy] = mapped_column(
        enum_column(MediaAccessPolicy, "media_access_policy"),
        default=MediaAccessPolicy.private,
        nullable=False,
    )
    scan_status: Mapped[MediaScanStatus] = mapped_column(
        enum_column(MediaScanStatus, "media_scan_status"), default=MediaScanStatus.pending, nullable=False
    )
    scan_engine: Mapped[str | None] = mapped_column(String(80), nullable=True)
    exif_stripped: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)
