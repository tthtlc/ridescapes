"""Route planning, route creation and elevation preview schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from app.models.enums import (
    EvidenceCategory,
    EvidenceStatus,
    RouteKind,
    RouteSectionKind,
    RouteStatus,
    RouteStopKind,
)
from app.schemas.common import LineStringGeometry, LocationIn, PointGeometry


class RoutePreferences(BaseModel):
    pace: Literal["relaxed", "conversational", "steady"] = "conversational"
    avoid_steep_climbs: bool = False
    max_gradient_pct: float | None = Field(default=6.0, ge=1, le=25)
    avoid_unverified_connectors: bool = False
    accessibility_needs: list[str] = Field(default_factory=list)
    prefer_quiet_paths: bool = True
    interests: list[str] = Field(default_factory=list)


class RoutePreviewRequest(BaseModel):
    start: LocationIn
    end: LocationIn | None = None
    is_loop: bool = False
    loop_distance_km: float | None = Field(default=None, ge=3, le=80)
    preferences: RoutePreferences = Field(default_factory=RoutePreferences)

    @model_validator(mode="after")
    def _destination_or_loop(self):
        if self.is_loop and self.loop_distance_km is None:
            raise ValueError("loop_distance_km is required for a loop preview")
        if not self.is_loop and self.end is None:
            raise ValueError("end is required for a point-to-point preview")
        return self


class PreviewReviewCreate(BaseModel):
    """A rider's review of one route-preview section."""

    route_start: LocationIn
    route_end: LocationIn
    section_name: str = Field(min_length=1, max_length=240)
    section_kind: str = Field(min_length=1, max_length=60)
    source_category: str = Field(min_length=1, max_length=60)
    source_segment_ids: list[str] = Field(default_factory=list, max_length=50)
    geometry: LineStringGeometry | None = None
    verdict: Literal["passable", "issue"]
    issue_category: str | None = Field(default=None, max_length=80)
    note: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def _issue_details(self):
        if self.verdict == "issue":
            if not self.note or not self.note.strip():
                raise ValueError("Describe the issue so a moderator can check it")
            if not self.issue_category:
                self.issue_category = "other"
        return self


class RouteStopCreate(BaseModel):
    sequence: int = Field(ge=1)
    stop_kind: RouteStopKind
    title: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    location: PointGeometry
    ride_line_point: PointGeometry | None = None
    safe_stop: bool = False
    stopping_guidance: str | None = Field(default=None, max_length=1000)
    access_notes: str | None = Field(default=None, max_length=2000)
    photo_permission_notes: str | None = Field(default=None, max_length=2000)
    public_area_label: str | None = Field(default=None, max_length=160)
    is_public_location: bool = True


class RouteSectionCreate(BaseModel):
    sequence: int = Field(ge=1)
    name: str = Field(min_length=2, max_length=200)
    section_kind: RouteSectionKind
    geometry: LineStringGeometry
    source_category: EvidenceCategory = EvidenceCategory.manual_curation
    evidence_status: EvidenceStatus = EvidenceStatus.not_reviewed
    source_segment_ids: list[str] = Field(default_factory=list)
    notes: str | None = Field(default=None, max_length=2000)


class RouteEvidenceCreate(BaseModel):
    evidence_category: EvidenceCategory
    evidence_status: EvidenceStatus
    title: str = Field(min_length=2, max_length=240)
    description: str | None = Field(default=None, max_length=4000)
    source_url: str | None = Field(default=None, max_length=1000)
    dataset_version: str | None = Field(default=None, max_length=120)
    confidence: str | None = Field(default=None, max_length=40)
    limitations: str | None = Field(default=None, max_length=2000)


class RouteCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    kind: RouteKind
    themes: list[str] = Field(default_factory=list)
    summary: str = Field(min_length=10, max_length=1000)
    description: str | None = Field(default=None, max_length=8000)
    geometry: LineStringGeometry
    is_loop: bool = False
    status: RouteStatus = RouteStatus.draft
    slug: str | None = Field(default=None, max_length=140, pattern=r"^[a-z0-9-]+$")
    stops: list[RouteStopCreate] = Field(default_factory=list)
    sections: list[RouteSectionCreate] = Field(default_factory=list)
    evidence: list[RouteEvidenceCreate] = Field(default_factory=list)
    source_note: str | None = Field(default=None, max_length=2000)


class RouteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    summary: str | None = Field(default=None, min_length=10, max_length=1000)
    description: str | None = Field(default=None, max_length=8000)
    themes: list[str] | None = None
    status: RouteStatus | None = None
    source_note: str | None = Field(default=None, max_length=2000)


class ElevationPreviewRequest(BaseModel):
    route_id: str | None = None
    geometry: LineStringGeometry | None = None
    sample_spacing_m: float = Field(default=50, ge=10, le=500)

    @model_validator(mode="after")
    def _route_or_geometry(self):
        if (self.route_id is None) == (self.geometry is None):
            raise ValueError("Provide exactly one of route_id or geometry")
        return self


class VariantOut(BaseModel):
    id: str
    name: str
    description: str | None
    distance_m: float | None
    geometry: dict[str, Any] | None
    is_default: bool
    tags: list[str]


class RouteStopOut(BaseModel):
    id: str
    sequence: int
    stop_kind: RouteStopKind
    title: str
    description: str | None
    location: PointGeometry | None
    ride_line_point: PointGeometry | None
    safe_stop: bool
    stopping_guidance: str | None
    access_notes: str | None
    photo_permission_notes: str | None
    public_area_label: str | None


class RouteSummaryOut(BaseModel):
    id: str
    slug: str | None
    title: str
    kind: RouteKind
    themes: list[str]
    summary: str
    status: RouteStatus
    distance_m: float | None
    estimated_duration_min_low: int | None
    estimated_duration_min_high: int | None
    is_loop: bool
    is_demo: bool
    data_status: str
    geometry: dict[str, Any] | None = None
    start_point: dict[str, Any] | None = None
    end_point: dict[str, Any] | None = None
    evidence_summary: str | None
    source_note: str | None
    route_version_id: str
    published_at: datetime | None


class RouteDetailOut(RouteSummaryOut):
    description: str | None
    stops: list[RouteStopOut]
    sections: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    variants: list[VariantOut]
    elevation: dict[str, Any] | None = None
    lighting_evidence: dict[str, Any] | None = None
    route_card: dict[str, Any] | None = None
