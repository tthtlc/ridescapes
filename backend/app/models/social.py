"""Social rides, participants, leader workflows, private messaging and location sharing."""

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

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin, enum_column
from app.models.enums import (
    ParticipantRole,
    ParticipantStatus,
    SocialRideStatus,
)


class RideLeader(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "ride_leaders"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    experience_years: Mapped[int | None] = mapped_column(Integer, nullable=True)
    languages: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    moderation_summary: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)


class SocialRide(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "social_rides"

    host_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    leader_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    route_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("routes.id", ondelete="SET NULL"), nullable=True
    )
    route_variant_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("route_variants.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    theme: Mapped[str] = mapped_column(String(80), default="neighbourhood", nullable=False)
    # Public discovery sees meet_area_label + coarse meet_area only.
    meet_area_label: Mapped[str] = mapped_column(String(160), nullable=False)
    meet_area: Mapped[Any] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False)
    exact_meeting_point: Mapped[Any | None] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=False), nullable=True
    )
    exact_meeting_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pace_preference: Mapped[str] = mapped_column(String(40), default="conversational", nullable=False)
    experience_level: Mapped[str] = mapped_column(String(40), default="all", nullable=False)
    distance_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    break_frequency_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    group_size_max: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    beginner_friendly: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    no_drop: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    route_familiarity_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    accessibility_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    expectations: Mapped[str] = mapped_column(Text, nullable=False)
    fallback_route_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    regroup_points: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    visibility: Mapped[str] = mapped_column(String(40), default="public_approximate", nullable=False)
    status: Mapped[SocialRideStatus] = mapped_column(
        enum_column(SocialRideStatus, "social_ride_status"), default=SocialRideStatus.draft, nullable=False
    )
    chat_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_social_rides_status_start", "status", "start_time"),
        Index("ix_social_rides_meet_area", "meet_area", postgresql_using="gist"),
    )


class RideParticipant(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "ride_participants"

    ride_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("social_rides.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[ParticipantRole] = mapped_column(
        enum_column(ParticipantRole, "ride_participant_role"),
        default=ParticipantRole.participant,
        nullable=False,
    )
    status: Mapped[ParticipantStatus] = mapped_column(
        enum_column(ParticipantStatus, "ride_participant_status"),
        default=ParticipantStatus.requested,
        nullable=False,
    )
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    joined_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    left_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (UniqueConstraint("ride_id", "user_id", name="uq_ride_participants_ride_user"),)


class RideReport(UUIDMixin, Base):
    __tablename__ = "ride_reports"

    ride_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("social_rides.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reporter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reason_category: Mapped[str] = mapped_column(String(80), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="submitted", nullable=False)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


class SocialRideMessage(UUIDMixin, SoftDeleteMixin, Base):
    __tablename__ = "social_ride_messages"

    ride_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("social_rides.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sender_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True
    )
    deleted_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


class RideLocationShare(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "ride_location_shares"

    ride_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("social_rides.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    consent_record_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consent_records.id", ondelete="RESTRICT"), nullable=False
    )
    sharing_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    approximate_location: Mapped[Any | None] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=False), nullable=True
    )
    precise_location: Mapped[Any | None] = mapped_column(
        Geometry("POINT", srid=4326, spatial_index=False), nullable=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (UniqueConstraint("ride_id", "user_id", name="uq_ride_location_shares_ride_user"),)


class LeaderChecklist(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "leader_checklists"

    ride_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("social_rides.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    leader_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    route_reviewed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    participant_briefing: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fallback_route: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    regroup_points: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    emergency_contact_policy: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    contact_consent_collected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    emergency_contact_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RideMatch(UUIDMixin, Base):
    __tablename__ = "ride_matches"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ride_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("social_rides.id", ondelete="CASCADE"), nullable=False, index=True
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    reasons: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)

    __table_args__ = (UniqueConstraint("user_id", "ride_id", name="uq_ride_matches_user_ride"),)
