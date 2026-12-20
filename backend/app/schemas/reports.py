"""Path reports and moderation schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from app.models.enums import ModerationActionKind, ReportStatus, ReportTargetType


class ReportCreate(BaseModel):
    category_slug: str = Field(min_length=2, max_length=80)
    target_type: ReportTargetType
    target_id: str
    description: str = Field(min_length=5, max_length=2000)
    observed_at: datetime | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    is_public: bool = False

    @model_validator(mode="after")
    def _coords(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Provide both lat and lng, or neither")
        return self


class ReportUpdate(BaseModel):
    status: ReportStatus | None = None
    severity: int | None = Field(default=None, ge=1, le=5)
    is_public: bool | None = None
    resolution_note: str | None = Field(default=None, max_length=2000)
    verification_status: Literal["verified", "unverified", "unavailable", "disputed"] | None = None


class ReportResolve(BaseModel):
    resolution_note: str = Field(min_length=3, max_length=2000)
    is_public: bool = True


class ReportAppeal(BaseModel):
    reason: str = Field(min_length=10, max_length=2000)


class ModerationActionCreate(BaseModel):
    target_type: Literal["nature_observation", "report", "social_ride", "ride_report", "user", "media"]
    target_id: str
    action: ModerationActionKind
    reason: str = Field(min_length=5, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)


class ModerationAppeal(BaseModel):
    reason: str = Field(min_length=10, max_length=2000)


class ModerationQueueItem(BaseModel):
    kind: str
    id: str
    title: str
    summary: str
    status: str
    reported_at: datetime | None
    sensitivity: str | None = None
    links: dict[str, Any] = Field(default_factory=dict)
