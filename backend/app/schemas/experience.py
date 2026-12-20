"""Heritage, nature observation and photo-itinerary request schemas."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any

from pydantic import BaseModel, Field, model_validator


class HeritageProgressRequest(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    stopped: bool = Field(description="Rider explicitly confirms they have stopped in a safe place")
    stopped_seconds: int = Field(default=0, ge=0, le=3600)


class ObservationCreate(BaseModel):
    category_slug: str = Field(min_length=2, max_length=80)
    note: str = Field(min_length=5, max_length=2000)
    observed_at: datetime
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    route_id: str | None = None
    nature_stop_id: str | None = None
    photo_media_id: str | None = None
    publish_requested: bool = False
    data_use_acknowledged: bool = False
    consent_version: str = "2026-11-01"
    public_area_label: str | None = Field(default=None, max_length=160)

    @model_validator(mode="after")
    def _both_coords(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Provide both lat and lng, or neither")
        return self


class ObservationUpdate(BaseModel):
    note: str | None = Field(default=None, min_length=5, max_length=2000)
    photo_media_id: str | None = None
    public_area_label: str | None = Field(default=None, max_length=160)


class ObservationReportRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=500)
    details: str | None = Field(default=None, max_length=2000)


class PhotoItineraryCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    theme: str = Field(min_length=2, max_length=80)
    subject: str = Field(min_length=2, max_length=200)
    itinerary_date: date
    start_time: time
    direction: str | None = Field(default=None, max_length=40)
    stop_count: int = Field(ge=2, le=8)
    route_id: str
    viewpoint_ids: list[str] | None = None
    dwell_minutes: int = Field(default=20, ge=5, le=120)
    is_private: bool = True


class PhotoItineraryUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    is_private: bool | None = None
    dwell_minutes: int | None = Field(default=None, ge=5, le=120)


class PhotoItineraryPublish(BaseModel):
    photo_permission_confirmed: bool
    permission_notes: str = Field(default="", max_length=2000)
    title: str | None = Field(default=None, min_length=3, max_length=200)

    @model_validator(mode="after")
    def _permission_required(self):
        if not self.photo_permission_confirmed:
            raise ValueError("Published photo routes require confirmed photo permissions")
        return self


class HeritageMediaQuery(BaseModel):
    pass


class NatureObservationOut(BaseModel):
    id: str
    note: str
    observed_at: datetime
    category: dict[str, Any] | None
    location: dict[str, Any] | None
    public_area_label: str | None
    review_status: str
    sensitivity: str
    is_public: bool
    status_label: str
    verified_by_reviewer: bool
    observed_by_user: bool = True
    not_reviewed: bool
    photo: dict[str, Any] | None
    created_at: datetime
