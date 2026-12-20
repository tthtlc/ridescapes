"""Unmanned-aircraft flying zones and pre-generated bicycle access routes.

The zone layer is a point-in-time snapshot of official airspace and park
restrictions. It is deliberately separate from the cycling network: a zone
geometry is never routed over, and a mapped zone is not a permit.

Access routes are ordinary published routes linked to a zone and a significant
landmark (for example an MRT station). They are generated once and stored so
the public page does not depend on an external router at request time.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import sqlalchemy as sa
from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDMixin, enum_column
from app.models.enums import (
    EvidenceStatus,
    UavRestrictionStatus,
    UavZoneKind,
)


class UavZoneVersion(UUIDMixin, Base):
    """Immutable snapshot of one publisher's UAV-zone layers."""

    __tablename__ = "uav_zone_versions"

    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    version_label: Mapped[str] = mapped_column(String(120), nullable=False)
    source_dataset_version: Mapped[str | None] = mapped_column(String(120), nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )
    checksum: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    feature_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="importing", nullable=False)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    __table_args__ = (
        UniqueConstraint("data_source_id", "version_label", name="uq_uav_zone_versions_source_label"),
    )


class UavFlyingZone(UUIDMixin, Base):
    """One mapped airspace restriction or designated flying area.

    ``source_geometry`` is retained exactly as published (subject only to JSON
    coordinate normalisation); ``geom`` is the validated geometry used for
    display. Invalid source polygons are repaired into ``geom`` and the source
    geometry remains available for provenance.
    """

    __tablename__ = "uav_flying_zones"

    version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("uav_zone_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_record_id: Mapped[str] = mapped_column(String(160), nullable=False)
    name: Mapped[str] = mapped_column(String(240), nullable=False)
    zone_kind: Mapped[UavZoneKind] = mapped_column(
        enum_column(UavZoneKind, "uav_zone_kind"), nullable=False
    )
    restriction_status: Mapped[UavRestrictionStatus] = mapped_column(
        enum_column(UavRestrictionStatus, "uav_restriction_status"), nullable=False
    )
    authority: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    restriction_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    altitude_limit_ft: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source_layer: Mapped[str | None] = mapped_column(String(100), nullable=True)
    effective_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    label_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    label_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_official: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    source_attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    source_geometry: Mapped[Any] = mapped_column(
        Geometry("GEOMETRY", srid=4326, spatial_index=False), nullable=False
    )
    geom: Mapped[Any] = mapped_column(
        Geometry("GEOMETRY", srid=4326, spatial_index=False), nullable=False
    )
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("version_id", "source_record_id", name="uq_uav_flying_zones_version_record"),
        Index("ix_uav_flying_zones_source_geom", "source_geometry", postgresql_using="gist"),
        Index("ix_uav_flying_zones_geom", "geom", postgresql_using="gist"),
    )


class UavZoneAccessRoute(UUIDMixin, TimestampMixin, Base):
    """A published bicycle route from a landmark to a UAV flying area."""

    __tablename__ = "uav_zone_access_routes"

    zone_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("uav_flying_zones.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    route_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("routes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    landmark_name: Mapped[str] = mapped_column(String(200), nullable=False)
    landmark_kind: Mapped[str] = mapped_column(String(60), nullable=False)
    landmark_lat: Mapped[float] = mapped_column(Float, nullable=False)
    landmark_lng: Mapped[float] = mapped_column(Float, nullable=False)
    landmark_source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    access_mode: Mapped[str] = mapped_column(String(40), default="bicycle", nullable=False)
    distance_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    duration_min_low: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_min_high: Mapped[int | None] = mapped_column(Integer, nullable=True)
    generator: Mapped[str] = mapped_column(String(80), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    evidence_status: Mapped[EvidenceStatus] = mapped_column(
        enum_column(EvidenceStatus, "uav_access_route_evidence_status"),
        default=EvidenceStatus.unverified,
        nullable=False,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint("zone_id", "route_id", name="uq_uav_zone_access_routes_zone_route"),
    )
