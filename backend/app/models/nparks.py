"""Official NParks reference layers.

Parks and nature reserves, playgardens, community gardens, park tracks,
heritage road green buffers, coastal/marine habitat, tree conservation areas
and heritage trees are contextual reference layers. They are versioned per
dataset, retain the source attributes and source geometry, and store a
separately validated display geometry. None of these layers is part of the
operational cycling routing graph.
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

from app.db.base import Base, UUIDMixin, enum_column
from app.models.enums import NparksDatasetKind


class NparksReferenceVersion(UUIDMixin, Base):
    """Immutable snapshot of one NParks reference dataset."""

    __tablename__ = "nparks_reference_versions"

    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    dataset_kind: Mapped[NparksDatasetKind] = mapped_column(
        enum_column(NparksDatasetKind, "nparks_dataset_kind"), nullable=False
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
        UniqueConstraint(
            "data_source_id", "version_label", name="uq_nparks_reference_versions_source_label"
        ),
    )


class NparksReferenceFeature(UUIDMixin, Base):
    """One mapped park, garden, tree, habitat polygon or park track.

    ``source_geometry`` retains the published geometry. ``geom`` is the
    validated geometry used for display; a repaired geometry never replaces
    the source. MultiLineString features are split into one row per part so
    every display row has a LineString geometry.
    """

    __tablename__ = "nparks_reference_features"

    version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("nparks_reference_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dataset_kind: Mapped[NparksDatasetKind] = mapped_column(
        enum_column(NparksDatasetKind, "nparks_feature_dataset_kind"), nullable=False, index=True
    )
    source_record_id: Mapped[str] = mapped_column(String(120), nullable=False)
    name: Mapped[str] = mapped_column(String(240), nullable=False)
    geometry_type: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    park_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    feature_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    road_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    habitat_type: Mapped[str | None] = mapped_column(String(160), nullable=True)
    region: Mapped[str | None] = mapped_column(String(160), nullable=True)
    hyperlink: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    more_info: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    path_width: Mapped[str | None] = mapped_column(String(40), nullable=True)
    allow_walking: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    allow_cycling: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    allow_wheeling: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    allow_pmd: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    is_nature_reserve: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    label_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    label_lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    source_geometry: Mapped[Any] = mapped_column(
        Geometry("GEOMETRY", srid=4326, spatial_index=False), nullable=False
    )
    geom: Mapped[Any] = mapped_column(
        Geometry("GEOMETRY", srid=4326, spatial_index=False), nullable=False
    )
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "version_id", "source_record_id", name="uq_nparks_reference_features_version_record"
        ),
        Index("ix_nparks_reference_features_source_geom", "source_geometry", postgresql_using="gist"),
        Index("ix_nparks_reference_features_geom", "geom", postgresql_using="gist"),
    )
