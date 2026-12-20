"""Official dataset provenance and the Singapore path-network model.

Source features are immutable: the raw source attributes and original source
geometry are retained, while any cleaned geometry lives in a separate column.
Planning layers are never mixed into the operational routing network.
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
    DatasetLayerType,
    EvidenceCategory,
    EvidenceStatus,
    ImportJobStatus,
)


class DataSource(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "data_sources"

    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    publisher: Mapped[str] = mapped_column(String(200), nullable=False)
    dataset_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    license: Mapped[str | None] = mapped_column(String(300), nullable=True)
    attribution: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    update_frequency: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_official: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    limitations: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB, default=dict, nullable=False)


class DataImportJob(UUIDMixin, Base):
    __tablename__ = "data_import_jobs"

    data_source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True, index=True
    )
    adapter: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[ImportJobStatus] = mapped_column(
        enum_column(ImportJobStatus, "import_job_status"), default=ImportJobStatus.queued, nullable=False
    )
    version_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    checksum: Mapped[str | None] = mapped_column(String(128), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    records_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_created: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_updated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_failed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    validation_errors: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    triggered_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


class CyclingPathVersion(UUIDMixin, Base):
    __tablename__ = "cycling_path_versions"

    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    version_label: Mapped[str] = mapped_column(String(120), nullable=False)
    source_dataset_version: Mapped[str | None] = mapped_column(String(120), nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)
    checksum: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    feature_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    __table_args__ = (
        UniqueConstraint("data_source_id", "version_label", name="uq_cycling_path_versions_source_label"),
    )


class CyclingPathSegment(UUIDMixin, Base):
    __tablename__ = "cycling_path_segments"

    version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cycling_path_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_objectid: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    source_class: Mapped[str | None] = mapped_column(String(160), nullable=True)
    name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    agency_maint: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    source_geometry: Mapped[Any] = mapped_column(
        Geometry("LINESTRING", srid=4326, spatial_index=False), nullable=False
    )
    derived_geometry: Mapped[Any] = mapped_column(
        Geometry("LINESTRING", srid=4326, spatial_index=False), nullable=False
    )
    length_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)
    is_operational: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        Index("ix_cycling_path_segments_source_geom", "source_geometry", postgresql_using="gist"),
        Index("ix_cycling_path_segments_derived_geom", "derived_geometry", postgresql_using="gist"),
        UniqueConstraint("version_id", "source_objectid", name="uq_cycling_path_segments_version_objectid"),
    )


class ParkConnectorVersion(UUIDMixin, Base):
    """Immutable snapshot of the NParks Park Connector Loop dataset."""

    __tablename__ = "park_connector_versions"

    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    version_label: Mapped[str] = mapped_column(String(120), nullable=False)
    source_dataset_version: Mapped[str | None] = mapped_column(String(120), nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)
    checksum: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    feature_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    __table_args__ = (
        UniqueConstraint("data_source_id", "version_label", name="uq_park_connector_versions_source_label"),
    )


class ParkConnectorSegment(UUIDMixin, Base):
    """Mapped NParks park-connector segment.

    These lines are shown as an official mapped layer but are deliberately not
    added to the route-planner graph: the source is an indicative network
    representation, not a verified cycling route.
    """

    __tablename__ = "park_connector_segments"

    version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("park_connector_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_objectid: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    park_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    pcn_loop: Mapped[str | None] = mapped_column(String(160), nullable=True)
    more_info: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source_attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    source_geometry: Mapped[Any] = mapped_column(
        Geometry("LINESTRING", srid=4326, spatial_index=False), nullable=False
    )
    derived_geometry: Mapped[Any] = mapped_column(
        Geometry("LINESTRING", srid=4326, spatial_index=False), nullable=False
    )
    length_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)
    is_operational: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        Index("ix_park_connector_segments_source_geom", "source_geometry", postgresql_using="gist"),
        Index("ix_park_connector_segments_derived_geom", "derived_geometry", postgresql_using="gist"),
        UniqueConstraint("version_id", "source_objectid", name="uq_park_connector_segments_version_objectid"),
    )


class VerifiedConnector(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "verified_connectors"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    geom: Mapped[Any] = mapped_column(Geometry("LINESTRING", srid=4326, spatial_index=False), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="unverified", nullable=False)
    verified_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    evidence_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    evidence_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    access_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_operational: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    source_attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    __table_args__ = (Index("ix_verified_connectors_geom", "geom", postgresql_using="gist"),)


class LampPost(UUIDMixin, Base):
    """Mapped lamp assets.

    Rows from different providers (LTA and OSM) are retained separately and are
    never merged. Presence only supports a "mapped lamp nearby" indicator; it is
    not evidence that a path is illuminated or safe at night.
    """

    __tablename__ = "lamp_posts"

    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    source_record_id: Mapped[str] = mapped_column(String(120), nullable=False)
    source_variant: Mapped[str] = mapped_column(String(40), nullable=False)
    location: Mapped[Any] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False)
    source_attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    version_label: Mapped[str] = mapped_column(String(120), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("data_source_id", "source_record_id", name="uq_lamp_posts_source_record"),
        Index("ix_lamp_posts_location", "location", postgresql_using="gist"),
    )


class PlannedPath(UUIDMixin, Base):
    """Under-construction or URA planning geometry. Never routed over."""

    __tablename__ = "planned_paths"

    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    layer_type: Mapped[DatasetLayerType] = mapped_column(
        enum_column(DatasetLayerType, "planned_path_layer_type"), nullable=False
    )
    source_objectid: Mapped[str | None] = mapped_column(String(80), nullable=True)
    name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status_text: Mapped[str | None] = mapped_column(String(120), nullable=True)
    expected_completion: Mapped[str | None] = mapped_column(String(80), nullable=True)
    geom: Mapped[Any] = mapped_column(Geometry("GEOMETRY", srid=4326, spatial_index=False), nullable=False)
    source_attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    version_label: Mapped[str] = mapped_column(String(120), nullable=False)
    public_note: Mapped[str] = mapped_column(
        String(500),
        default="Planned or under-construction infrastructure. Not a currently rideable route.",
        nullable=False,
    )
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)

    __table_args__ = (
        Index("ix_planned_paths_geom", "geom", postgresql_using="gist"),
        UniqueConstraint("data_source_id", "source_objectid", name="uq_planned_paths_source_objectid"),
    )


class BikeParking(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "bicycle_parking"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    location: Mapped[Any] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False)
    capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    parking_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    covered: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    secure: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    lighting_note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    source_category: Mapped[EvidenceCategory] = mapped_column(
        enum_column(EvidenceCategory, "bike_parking_source_category"),
        default=EvidenceCategory.manual_curation,
        nullable=False,
    )
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    evidence_status: Mapped[EvidenceStatus] = mapped_column(
        enum_column(EvidenceStatus, "bike_parking_evidence_status"),
        default=EvidenceStatus.not_reviewed,
        nullable=False,
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Provenance for imported official rack records. Existing hand-curated demo
    # rows keep these fields null.
    data_source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("data_sources.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_record_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source_attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    version_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    ingested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint("data_source_id", "source_record_id", name="uq_bicycle_parking_source_record"),
        Index("ix_bike_parking_location", "location", postgresql_using="gist"),
    )


class Amenity(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "amenities"

    kind: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    location: Mapped[Any] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False)
    opening_hours: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    accessibility_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_category: Mapped[EvidenceCategory] = mapped_column(
        enum_column(EvidenceCategory, "amenity_source_category"),
        default=EvidenceCategory.manual_curation,
        nullable=False,
    )
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    evidence_status: Mapped[EvidenceStatus] = mapped_column(
        enum_column(EvidenceStatus, "amenity_evidence_status"),
        default=EvidenceStatus.not_reviewed,
        nullable=False,
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    bicycle_parking_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("bicycle_parking.id", ondelete="SET NULL"), nullable=True
    )
    source_attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    __table_args__ = (Index("ix_amenities_location", "location", postgresql_using="gist"),)


class AccessPoint(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "access_points"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[str] = mapped_column(String(60), nullable=False)
    location: Mapped[Any] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_status: Mapped[EvidenceStatus] = mapped_column(
        enum_column(EvidenceStatus, "access_point_verification_status"),
        default=EvidenceStatus.not_reviewed,
        nullable=False,
    )
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source_attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    __table_args__ = (Index("ix_access_points_location", "location", postgresql_using="gist"),)


class MapLayer(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "map_layers"

    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    layer_type: Mapped[DatasetLayerType] = mapped_column(
        enum_column(DatasetLayerType, "map_layer_type"), nullable=False
    )
    source_category: Mapped[EvidenceCategory] = mapped_column(
        enum_column(EvidenceCategory, "map_layer_source_category"), nullable=False
    )
    data_source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True
    )
    style: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    layer_metadata: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB, default=dict, nullable=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
