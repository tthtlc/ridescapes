"""Social ride request schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class SocialRideCreate(BaseModel):
    title: str = Field(min_length=4, max_length=200)
    description: str = Field(min_length=20, max_length=4000)
    theme: str = Field(default="neighbourhood", max_length=80)
    meet_area_label: str = Field(min_length=3, max_length=160)
    meet_area_lat: float = Field(ge=-90, le=90)
    meet_area_lng: float = Field(ge=-180, le=180)
    exact_meeting_lat: float | None = Field(default=None, ge=-90, le=90)
    exact_meeting_lng: float | None = Field(default=None, ge=-180, le=180)
    exact_meeting_notes: str | None = Field(default=None, max_length=1000)
    start_time: datetime
    end_time: datetime
    pace_preference: Literal["relaxed", "conversational", "steady"] = "conversational"
    experience_level: str = "all"
    route_id: str | None = None
    distance_km: float | None = Field(default=None, ge=1, le=200)
    break_frequency_minutes: int | None = Field(default=None, ge=5, le=240)
    group_size_max: int = Field(default=8, ge=2, le=20)
    beginner_friendly: bool = True
    no_drop: bool = True
    route_familiarity_required: bool = False
    accessibility_notes: str | None = Field(default=None, max_length=2000)
    expectations: str = Field(min_length=10, max_length=4000)
    fallback_route_notes: str | None = Field(default=None, max_length=2000)
    regroup_points: list[str] = Field(default_factory=list)
    visibility: Literal["public_approximate", "unlisted", "invite_only"] = "public_approximate"
    chat_enabled: bool = True

    @model_validator(mode="after")
    def _times_valid(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        if (self.exact_meeting_lat is None) != (self.exact_meeting_lng is None):
            raise ValueError("Provide both exact meeting coordinates or neither")
        if self.no_drop and self.experience_level not in {"all", "new", "returning"}:
            # No-drop is still allowed for experienced groups, but not as a
            # substitute for an explicit expectation. This is only a sanity check.
            pass
        return self


class SocialRideUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=4, max_length=200)
    description: str | None = Field(default=None, min_length=20, max_length=4000)
    meet_area_label: str | None = Field(default=None, min_length=3, max_length=160)
    start_time: datetime | None = None
    end_time: datetime | None = None
    pace_preference: Literal["relaxed", "conversational", "steady"] | None = None
    group_size_max: int | None = Field(default=None, ge=2, le=20)
    accessibility_notes: str | None = Field(default=None, max_length=2000)
    expectations: str | None = Field(default=None, min_length=10, max_length=4000)
    status: Literal["draft", "published", "cancelled", "completed", "hidden"] | None = None
    chat_enabled: bool | None = None
    no_drop: bool | None = None
    beginner_friendly: bool | None = None


class JoinRideRequest(BaseModel):
    message: str | None = Field(default=None, max_length=500)


class ParticipantDecision(BaseModel):
    approved: bool
    note: str | None = Field(default=None, max_length=500)


class MessageCreate(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


class LocationShareRequest(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    share_precise: bool = False
    hours: float = Field(default=2, ge=0.25, le=12)
    consent_version: str = "2026-11-01"


class LeaderChecklistRequest(BaseModel):
    route_reviewed: bool = False
    participant_briefing: bool = False
    fallback_route: bool = False
    regroup_points: bool = False
    emergency_contact_policy: bool = False
    contact_consent_collected: bool = False
    emergency_contact_note: str | None = Field(default=None, max_length=1000)


class RideReportCreate(BaseModel):
    reason_category: Literal[
        "harassment", "unsafe_conduct", "discrimination", "spam", "false_information", "other"
    ]
    details: str = Field(min_length=10, max_length=2000)


class MatchRefreshRequest(BaseModel):
    max_distance_km: float | None = Field(default=None, ge=1, le=100)
    interests: list[str] | None = None
