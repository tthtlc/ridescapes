"""Users, profiles, preferences, consents, sessions and privacy-related records."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import sqlalchemy as sa
from geoalchemy2 import Geometry
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDMixin, enum_column
from app.models.enums import (
    ConsentType,
    EvidenceCategory,
    EvidenceStatus,
    MediaChannel,
    NotificationKind,
    UserRole,
)


class User(UUIDMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(512), nullable=True)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        enum_column(UserRole, "user_role"), default=UserRole.rider, nullable=False, index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    __table_args__ = (Index("ix_users_active_role", "is_active", "role"),)


class Profile(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    avatar_media_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    # Deliberately approximate: a planning area or neighbourhood, never a street address.
    home_area: Mapped[str | None] = mapped_column(String(120), nullable=True)
    public_area: Mapped[str | None] = mapped_column(String(120), nullable=True)
    public_profile: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    languages: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    cycling_experience: Mapped[str | None] = mapped_column(String(80), nullable=True)
    accessibility_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    emergency_contact_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    emergency_contact_phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    emergency_contact_consent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (Index("ix_profiles_public_area", "public_area"),)


class RiderPreference(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "rider_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    pace_preference: Mapped[str] = mapped_column(String(40), default="conversational", nullable=False)
    experience_level: Mapped[str] = mapped_column(String(40), default="returning", nullable=False)
    distance_min_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    distance_max_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    break_frequency_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    interests: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    group_size_preference: Mapped[str] = mapped_column(String(40), default="small", nullable=False)
    beginner_friendly: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    no_drop: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    route_familiarity: Mapped[str] = mapped_column(String(40), default="explore", nullable=False)
    accessibility_needs: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)
    avoid_steep_climbs: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    max_gradient_preference_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    prefers_quiet_paths: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    avoids_roads: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    preferred_languages: Mapped[list[Any]] = mapped_column(JSONB, default=list, nullable=False)

    __table_args__ = (
        sa.CheckConstraint(
            "distance_min_km IS NULL OR distance_max_km IS NULL OR distance_min_km <= distance_max_km",
            name="ck_rider_preferences_distance_range",
        ),
    )


class RefreshToken(UUIDMixin, Base):
    __tablename__ = "refresh_tokens"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    family_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), default=uuid.uuid4, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    replaced_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(400), nullable=True)
    ip_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


class OAuthIdentity(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "oauth_identities"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(60), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (UniqueConstraint("provider", "subject", name="uq_oauth_identities_provider_subject"),)


class UserBlock(UUIDMixin, Base):
    __tablename__ = "user_blocks"

    blocker_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    blocked_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("blocker_id", "blocked_id", name="uq_user_blocks_pair"),
        sa.CheckConstraint("blocker_id <> blocked_id", name="ck_user_blocks_not_self"),
    )


class ConsentRecord(UUIDMixin, Base):
    __tablename__ = "consent_records"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    consent_type: Mapped[ConsentType] = mapped_column(enum_column(ConsentType, "consent_type"), nullable=False)
    consent_version: Mapped[str] = mapped_column(String(40), nullable=False)
    granted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    granted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    context: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    ip_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)

    __table_args__ = (Index("ix_consent_records_user_type_created", "user_id", "consent_type", "created_at"),)


class Notification(UUIDMixin, Base):
    __tablename__ = "notifications"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[NotificationKind] = mapped_column(enum_column(NotificationKind, "notification_kind"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    data: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    channel: Mapped[MediaChannel] = mapped_column(
        enum_column(MediaChannel, "notification_channel"), default=MediaChannel.in_app, nullable=False
    )
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)

    __table_args__ = (Index("ix_notifications_user_read", "user_id", "read_at"),)


class LocationRecord(UUIDMixin, Base):
    """Minimal, user-deletable ride location history.

    Browser sessions never write continuous traces. Android foreground ride
    recording may write points while a visible notification is active. Rows
    expire automatically and can be deleted by the owner at any time.
    """

    __tablename__ = "location_records"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ride_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("social_rides.id", ondelete="SET NULL"), nullable=True
    )
    source: Mapped[str] = mapped_column(String(30), default="android_foreground", nullable=False)
    location: Mapped[Any] = mapped_column(Geometry("POINT", srid=4326, spatial_index=False), nullable=False)
    accuracy_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=sa.func.now(), nullable=False)

    __table_args__ = (Index("ix_location_records_geom", "location", postgresql_using="gist"),)


class SavedPlace(UUIDMixin, TimestampMixin, Base):
    """A private map point the owner can reuse as a Route Planner endpoint.

    Saved places are personal planning aids. They are never published on the
    public map, shared with other riders, or attached to social rides.
    """

    __tablename__ = "saved_places"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    # Provenance for a point saved from Map Explorer; null for a dropped pin.
    source_layer: Mapped[str | None] = mapped_column(String(60), nullable=True)
    source_feature_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    evidence_category: Mapped[EvidenceCategory | None] = mapped_column(
        enum_column(EvidenceCategory, "saved_place_evidence_category"), nullable=True
    )
    evidence_status: Mapped[EvidenceStatus | None] = mapped_column(
        enum_column(EvidenceStatus, "saved_place_evidence_status"), nullable=True
    )

    __table_args__ = (
        sa.CheckConstraint("lat >= -90 AND lat <= 90", name="lat_range"),
        sa.CheckConstraint("lng >= -180 AND lng <= 180", name="lng_range"),
        Index("ix_saved_places_user_created", "user_id", "created_at"),
    )
