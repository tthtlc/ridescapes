"""Authentication, profile, preference, consent and privacy schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import ConsentType, UserRole


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=256)
    display_name: str = Field(min_length=2, max_length=60)
    client_type: Literal["web", "mobile"] = "web"
    accept_terms: bool = Field(default=True, description="Demo terms acknowledgement")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)
    client_type: Literal["web", "mobile"] = "web"


class RefreshRequest(BaseModel):
    refresh_token: str | None = Field(default=None, description="Required for native clients")
    client_type: Literal["web", "mobile"] = "web"


class OAuthCallbackRequest(BaseModel):
    code: str
    state: str
    client_type: Literal["web", "mobile"] = "web"


class TokenPayload(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    refresh_token: str | None = Field(default=None, description="Returned only to native clients")
    csrf_token: str | None = Field(default=None, description="Browser clients echo this in X-CSRF-Token")
    user: UserSummary


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    display_name: str
    email: EmailStr | None = None
    role: UserRole
    public_area: str | None = None


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    bio: str | None = None
    avatar_media_id: str | None = None
    home_area: str | None = None
    public_area: str | None = None
    public_profile: bool = False
    languages: list[Any] = Field(default_factory=list)
    cycling_experience: str | None = None
    accessibility_notes: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    emergency_contact_consent: bool = False


class UserDetail(BaseModel):
    id: str
    email: EmailStr
    display_name: str
    role: UserRole
    is_active: bool
    created_at: datetime
    profile: ProfileOut | None = None
    preferences: dict[str, Any] | None = None


class MeUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=2, max_length=60)
    bio: str | None = Field(default=None, max_length=1000)
    home_area: str | None = Field(default=None, max_length=120)
    public_area: str | None = Field(default=None, max_length=120)
    public_profile: bool | None = None
    languages: list[str] | None = None
    cycling_experience: str | None = Field(default=None, max_length=80)
    accessibility_notes: str | None = Field(default=None, max_length=1000)
    emergency_contact_name: str | None = Field(default=None, max_length=120)
    emergency_contact_phone: str | None = Field(default=None, max_length=40)
    emergency_contact_consent: bool | None = None

    @field_validator("display_name")
    @classmethod
    def _display_name_not_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("display_name cannot be blank")
        return value


class PreferencesUpdate(BaseModel):
    pace_preference: Literal["relaxed", "conversational", "steady"] | None = None
    experience_level: Literal["new", "returning", "experienced"] | None = None
    distance_min_km: float | None = Field(default=None, ge=0, le=300)
    distance_max_km: float | None = Field(default=None, ge=0, le=300)
    break_frequency_minutes: int | None = Field(default=None, ge=5, le=240)
    interests: list[str] | None = None
    group_size_preference: Literal["solo", "small", "medium", "large"] | None = None
    beginner_friendly: bool | None = None
    no_drop: bool | None = None
    route_familiarity: Literal["familiar", "explore", "either"] | None = None
    accessibility_needs: list[str] | None = None
    avoid_steep_climbs: bool | None = None
    max_gradient_preference_pct: float | None = Field(default=None, ge=0, le=30)
    prefers_quiet_paths: bool | None = None
    avoids_roads: bool | None = None
    preferred_languages: list[str] | None = None


class ConsentCreate(BaseModel):
    consent_type: ConsentType
    granted: bool
    consent_version: str = Field(default="2026-11-01", max_length=40)
    context: dict[str, Any] = Field(default_factory=dict)


class ConsentOut(BaseModel):
    id: str
    consent_type: ConsentType
    consent_version: str
    granted: bool
    granted_at: datetime | None
    revoked_at: datetime | None
    context: dict[str, Any]
    created_at: datetime


class BlockCreate(BaseModel):
    user_id: str
    reason: str | None = Field(default=None, max_length=500)


class BlockOut(BaseModel):
    id: str
    blocked_user_id: str
    display_name: str | None = None
    reason: str | None = None
    created_at: datetime


class NotificationOut(BaseModel):
    id: str
    kind: str
    title: str
    body: str
    data: dict[str, Any]
    read_at: datetime | None
    created_at: datetime


class LocationRecordCreate(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    accuracy_m: float | None = Field(default=None, ge=0, le=10000)
    recorded_at: datetime
    ride_id: str | None = None


class LocationRecordOut(BaseModel):
    id: str
    lat: float
    lng: float
    accuracy_m: float | None
    recorded_at: datetime
    expires_at: datetime


class MediaOut(BaseModel):
    id: str
    kind: str
    mime_type: str
    width: int | None = None
    height: int | None = None
    license: str | None = None
    attribution: str | None = None
    alt_text: str | None = None
    is_public: bool
    access_policy: str
    url: str | None = None


TokenPayload.model_rebuild()
