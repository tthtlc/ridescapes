"""Route templates, versioned route geometry, sections, stops and evidence."""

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
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin, enum_column
from app.models.enums import (
    EvidenceCategory,
    EvidenceStatus,
    ReviewStatus,
    RouteKind,
    RouteSectionKind,
    RouteStatus,
    RouteStopKind,
    SensitivityLevel,
)


class RouteTemplate(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "route_templates"

    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[RouteKind] = mapped_column(enum_column(RouteKind, "route_template_kind"), nullable=False)
    themes: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    hero_media_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    editor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class Route(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "routes"

    template_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("route_templates.id", ondelete="SET NULL"), nullable=True, index=True
    )
    slug: Mapped[str | None] = mapped_column(String(140), unique=True, nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[RouteKind] = mapped_column(enum_column(RouteKind, "route_kind"), nullable=False, index=True)
    themes: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[RouteStatus] = mapped_column(
        enum_column(RouteStatus, "route_status"), default=RouteStatus.draft, nullable=False, index=True
    )
    is_loop: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    distance_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    estimated_duration_min_low: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_duration_min_high: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ascent_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    descent_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    geometry: Mapped[Any] = mapped_column(Geometry("LINESTRING", srid=4326, spatial_index=False), nullable=False)
    start_point: Mapped[Any] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False)
    end_point: Mapped[Any] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False)
    # Public immutable route-version identifier. Current snapshot lives in route_versions.
    route_version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), default=uuid.uuid4, nullable=False, index=True)
    current_version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    current_route_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    geometry_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    evidence_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    data_status: Mapped[str] = mapped_column(String(40), default="demo_fixture", nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_routes_geom", "geometry", postgresql_using="gist"),
        Index("ix_routes_start_point", "start_point", postgresql_using="gist"),
        Index("ix_routes_kind_status", "kind", "status"),
    )


class RouteVersion(UUIDMixin, Base):
    __tablename__ = "route_versions"

    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    geometry: Mapped[Any] = mapped_column(Geometry("LINESTRING", srid=4326, spatial_index=False), nullable=False)
    distance_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    ascent_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    descent_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    summary: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint("route_id", "version_number", name="uq_route_versions_route_number"),
        Index("ix_route_versions_geom", "geometry", postgresql_using="gist"),
    )


class RouteVariant(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "route_variants"

    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    geometry: Mapped[Any] = mapped_column(Geometry("LINESTRING", srid=4326, spatial_index=False), nullable=False)
    distance_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    difficulty_label: Mapped[str | None] = mapped_column(String(80), nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    tags: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    route_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    __table_args__ = (Index("ix_route_variants_geom", "geometry", postgresql_using="gist"),)


class RouteSection(UUIDMixin, Base):
    __tablename__ = "route_sections"

    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    route_variant_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("route_variants.id", ondelete="CASCADE"), nullable=True
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    section_kind: Mapped[RouteSectionKind] = mapped_column(
        enum_column(RouteSectionKind, "route_section_kind"), nullable=False
    )
    source_category: Mapped[EvidenceCategory] = mapped_column(
        enum_column(EvidenceCategory, "route_section_source_category"), nullable=False
    )
    evidence_status: Mapped[EvidenceStatus] = mapped_column(
        enum_column(EvidenceStatus, "route_section_evidence_status"), nullable=False
    )
    distance_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_segment_ids: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    source_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    unverified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    lighting_proximity: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    geom: Mapped[Any] = mapped_column(Geometry("LINESTRING", srid=4326, spatial_index=False), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("route_id", "sequence", name="uq_route_sections_route_sequence"),
        Index("ix_route_sections_geom", "geom", postgresql_using="gist"),
    )


class RouteStop(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "route_stops"

    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    stop_kind: Mapped[RouteStopKind] = mapped_column(enum_column(RouteStopKind, "route_stop_kind"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    location: Mapped[Any] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False)
    ride_line_point: Mapped[Any | None] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=False), nullable=True
    )
    safe_stop: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    stopping_guidance: Mapped[str | None] = mapped_column(Text, nullable=True)
    access_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    bicycle_parking_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("bicycle_parking.id", ondelete="SET NULL"), nullable=True
    )
    photo_permission_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    sensitivity: Mapped[SensitivityLevel] = mapped_column(
        enum_column(SensitivityLevel, "route_stop_sensitivity"),
        default=SensitivityLevel.public,
        nullable=False,
    )
    public_area_label: Mapped[str | None] = mapped_column(String(160), nullable=True)
    is_public_location: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        UniqueConstraint("route_id", "sequence", name="uq_route_stops_route_sequence"),
        Index("ix_route_stops_location", "location", postgresql_using="gist"),
    )


class RouteEvidence(UUIDMixin, Base):
    __tablename__ = "route_evidence"

    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    route_section_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("route_sections.id", ondelete="SET NULL"), nullable=True
    )
    evidence_category: Mapped[EvidenceCategory] = mapped_column(
        enum_column(EvidenceCategory, "route_evidence_category"), nullable=False
    )
    evidence_status: Mapped[EvidenceStatus] = mapped_column(
        enum_column(EvidenceStatus, "route_evidence_status"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    data_source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True
    )
    dataset_version: Mapped[str | None] = mapped_column(String(120), nullable=True)
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    confidence: Mapped[str | None] = mapped_column(String(40), nullable=True)
    limitations: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)

    __table_args__ = (
        Index("ix_route_evidence_route_category", "route_id", "evidence_category"),
    )


class ElevationProfile(UUIDMixin, Base):
    __tablename__ = "elevation_profiles"

    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    route_variant_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    route_geometry_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    provider: Mapped[str] = mapped_column(String(80), nullable=False)
    dem_version: Mapped[str] = mapped_column(String(120), nullable=False)
    resolution_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    sample_date: Mapped[str | None] = mapped_column(String(120), nullable=True)
    sample_spacing_m: Mapped[float] = mapped_column(Float, nullable=False)
    point_count: Mapped[int] = mapped_column(Integer, nullable=False)
    profile_blob: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    ascent_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    descent_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_gradient_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_sustained_gradient_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    steepness_class: Mapped[str | None] = mapped_column(String(60), nullable=True)
    turnaround_points: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    confidence: Mapped[str] = mapped_column(String(40), default="low", nullable=False)
    limitations: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "route_id",
            "route_geometry_hash",
            "dem_version",
            "sample_spacing_m",
            name="uq_elevation_profiles_route_geom_dem_spacing",
        ),
    )


class RouteReviewNote(UUIDMixin, Base):
    """Editorial review trail for routes and stories."""

    __tablename__ = "route_review_notes"

    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reviewer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    review_status: Mapped[ReviewStatus] = mapped_column(enum_column(ReviewStatus, "route_review_status"), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


class PreviewReview(UUIDMixin, TimestampMixin, Base):
    """A rider-submitted review of an ephemeral route-preview section.

    Previews are not persisted routes, so reviews are attached to the preview's
    section snapshot and source segment ids. Moderators can use them to
    prioritise evidence checks; a review does not itself verify a path.
    """

    __tablename__ = "preview_reviews"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    route_start_lat: Mapped[float] = mapped_column(Float, nullable=False)
    route_start_lng: Mapped[float] = mapped_column(Float, nullable=False)
    route_end_lat: Mapped[float] = mapped_column(Float, nullable=False)
    route_end_lng: Mapped[float] = mapped_column(Float, nullable=False)
    section_name: Mapped[str] = mapped_column(String(240), nullable=False)
    section_kind: Mapped[str] = mapped_column(String(60), nullable=False)
    source_category: Mapped[str] = mapped_column(String(60), nullable=False)
    source_segment_ids: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    geometry_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    geometry: Mapped[Any | None] = mapped_column(Geometry("LINESTRING", srid=4326), nullable=True)
    verdict: Mapped[str] = mapped_column(String(20), nullable=False)
    issue_category: Mapped[str | None] = mapped_column(String(80), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
