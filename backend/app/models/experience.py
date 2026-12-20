"""Heritage storytelling, nature observation and photo-itinerary models."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time
from typing import Any

import sqlalchemy as sa
from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin, enum_column
from app.models.enums import (
    HeritageProgressStatus,
    ObservationReviewStatus,
    PhotoItineraryStatus,
    ReviewStatus,
    SensitivityLevel,
    ViewpointStatus,
)


class HeritageStory(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "heritage_stories"

    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    slug: Mapped[str] = mapped_column(String(140), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    themes: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    short_text: Mapped[str] = mapped_column(Text, nullable=False)
    long_text: Mapped[str] = mapped_column(Text, nullable=False)
    factual_content: Mapped[str] = mapped_column(Text, nullable=False)
    editorial_interpretation: Mapped[str | None] = mapped_column(Text, nullable=True)
    transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    languages: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    audio_media_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("media_assets.id", ondelete="SET NULL"), nullable=True
    )
    short_audio_media_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("media_assets.id", ondelete="SET NULL"), nullable=True
    )
    review_status: Mapped[ReviewStatus] = mapped_column(
        enum_column(ReviewStatus, "heritage_story_review_status"), default=ReviewStatus.draft, nullable=False
    )
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class HeritageStop(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "heritage_stops"

    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    route_stop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("route_stops.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    story_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("heritage_stories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    short_text: Mapped[str] = mapped_column(Text, nullable=False)
    long_text: Mapped[str] = mapped_column(Text, nullable=False)
    transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    languages: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    audio_media_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("media_assets.id", ondelete="SET NULL"), nullable=True
    )
    short_audio_media_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("media_assets.id", ondelete="SET NULL"), nullable=True
    )
    image_media_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("media_assets.id", ondelete="SET NULL"), nullable=True
    )
    opening_hours: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    admission_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    accessibility_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    bicycle_parking_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    review_status: Mapped[ReviewStatus] = mapped_column(
        enum_column(ReviewStatus, "heritage_stop_review_status"), default=ReviewStatus.draft, nullable=False
    )
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (UniqueConstraint("route_id", "sequence", name="uq_heritage_stops_route_sequence"),)


class HeritageStopSource(UUIDMixin, Base):
    __tablename__ = "heritage_stop_sources"

    stop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("heritage_stops.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    publisher: Mapped[str] = mapped_column(String(200), nullable=False)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    citation: Mapped[str | None] = mapped_column(Text, nullable=True)
    supports_claim: Mapped[str | None] = mapped_column(Text, nullable=True)
    accessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


class HeritageStopProgress(UUIDMixin, TimestampMixin, Base):
    """Server-side proof that a rider reached a stop before audio unlocks."""

    __tablename__ = "heritage_stop_progress"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    stop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("heritage_stops.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[HeritageProgressStatus] = mapped_column(
        enum_column(HeritageProgressStatus, "heritage_progress_status"),
        default=HeritageProgressStatus.unlocked,
        nullable=False,
    )
    distance_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    playback_token_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    unlocked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    stopped_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (UniqueConstraint("user_id", "stop_id", name="uq_heritage_progress_user_stop"),)


class NatureGuidance(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "nature_guidance"

    route_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="CASCADE"), nullable=True, index=True
    )
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    publisher: Mapped[str | None] = mapped_column(String(200), nullable=True)
    review_status: Mapped[ReviewStatus] = mapped_column(
        enum_column(ReviewStatus, "nature_guidance_review_status"), default=ReviewStatus.approved, nullable=False
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class NatureStop(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "nature_stops"

    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    route_stop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("route_stops.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(240), nullable=False)
    habitat: Mapped[str | None] = mapped_column(String(200), nullable=True)
    observation_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    seasonal_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    conservation_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    sensitivity: Mapped[SensitivityLevel] = mapped_column(
        enum_column(SensitivityLevel, "nature_stop_sensitivity"),
        default=SensitivityLevel.public,
        nullable=False,
    )
    public_location: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    public_area_label: Mapped[str | None] = mapped_column(String(160), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    __table_args__ = (UniqueConstraint("route_id", "sequence", name="uq_nature_stops_route_sequence"),)


class ObservationCategory(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "observation_categories"

    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    icon: Mapped[str | None] = mapped_column(String(40), nullable=True)
    sensitivity_default: Mapped[SensitivityLevel] = mapped_column(
        enum_column(SensitivityLevel, "observation_category_sensitivity"),
        default=SensitivityLevel.approximate,
        nullable=False,
    )
    requires_review: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    seasonal_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class NatureObservation(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "nature_observations"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("observation_categories.id", ondelete="SET NULL"), nullable=True
    )
    route_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="SET NULL"), nullable=True
    )
    nature_stop_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("nature_stops.id", ondelete="SET NULL"), nullable=True
    )
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    # Precise point is owner/moderator-only. Public responses always use approximate_location.
    location: Mapped[Any | None] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=True)
    approximate_location: Mapped[Any | None] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=False), nullable=True
    )
    public_area_label: Mapped[str | None] = mapped_column(String(160), nullable=True)
    note: Mapped[str] = mapped_column(Text, nullable=False)
    photo_media_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("media_assets.id", ondelete="SET NULL"), nullable=True
    )
    review_status: Mapped[ObservationReviewStatus] = mapped_column(
        enum_column(ObservationReviewStatus, "observation_review_status"),
        default=ObservationReviewStatus.not_reviewed,
        nullable=False,
        index=True,
    )
    sensitivity: Mapped[SensitivityLevel] = mapped_column(
        enum_column(SensitivityLevel, "observation_sensitivity"),
        default=SensitivityLevel.approximate,
        nullable=False,
    )
    public_precision_m: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    consent_record_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consent_records.id", ondelete="SET NULL"), nullable=True
    )
    data_use_acknowledged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    moderated_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    moderated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    moderation_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("ix_nature_observations_location", "location", postgresql_using="gist"),
        Index("ix_nature_observations_public_status", "is_public", "review_status"),
    )


class Viewpoint(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "viewpoints"

    slug: Mapped[str] = mapped_column(String(140), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    themes: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    subject_tags: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    location: Mapped[Any] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False)
    ride_line_point: Mapped[Any | None] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=False), nullable=True
    )
    access_hours: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    entrance_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    bicycle_parking_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("bicycle_parking.id", ondelete="SET NULL"), nullable=True
    )
    photography_permissions: Mapped[str | None] = mapped_column(Text, nullable=True)
    drone_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    tripod_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    private_property_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    safety_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    best_light_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[ViewpointStatus] = mapped_column(
        enum_column(ViewpointStatus, "viewpoint_status"), default=ViewpointStatus.draft, nullable=False
    )
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source_attribution: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    evidence_status: Mapped[str] = mapped_column(String(40), default="not_reviewed", nullable=False)

    __table_args__ = (Index("ix_viewpoints_location", "location", postgresql_using="gist"),)


class PhotoItinerary(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "photo_itineraries"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    theme: Mapped[str] = mapped_column(String(80), nullable=False)
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    itinerary_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    direction: Mapped[str | None] = mapped_column(String(40), nullable=True)
    stop_count: Mapped[int] = mapped_column(Integer, nullable=False)
    is_private: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    route_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="SET NULL"), nullable=True
    )
    published_route_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="SET NULL"), nullable=True
    )
    geometry: Mapped[Any | None] = mapped_column(Geometry("LINESTRING", srid=4326, spatial_index=False), nullable=True)
    arrival_estimates: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    photo_permission_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[PhotoItineraryStatus] = mapped_column(
        enum_column(PhotoItineraryStatus, "photo_itinerary_status"),
        default=PhotoItineraryStatus.draft,
        nullable=False,
    )

    __table_args__ = (Index("ix_photo_itineraries_user_date", "user_id", "itinerary_date"),)


class PhotoItineraryStop(UUIDMixin, Base):
    __tablename__ = "photo_itinerary_stops"

    itinerary_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("photo_itineraries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    viewpoint_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("viewpoints.id", ondelete="RESTRICT"), nullable=False
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    arrival_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    dwell_minutes: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    riding_instruction: Mapped[str | None] = mapped_column(Text, nullable=True)
    photography_instruction: Mapped[str | None] = mapped_column(Text, nullable=True)
    sun_azimuth_deg: Mapped[float | None] = mapped_column(Float, nullable=True)
    sun_altitude_deg: Mapped[float | None] = mapped_column(Float, nullable=True)
    daylight_phase: Mapped[str | None] = mapped_column(String(40), nullable=True)
    safety_prompt: Mapped[str] = mapped_column(
        Text,
        default="Stop first. Do not block the path, park your bicycle safely, and do not trespass.",
        nullable=False,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)

    __table_args__ = (UniqueConstraint("itinerary_id", "sequence", name="uq_photo_itinerary_stops_sequence"),)
