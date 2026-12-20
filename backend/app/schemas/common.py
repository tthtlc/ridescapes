"""Shared API schema primitives."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import EvidenceCategory, EvidenceStatus

T = TypeVar("T")


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ErrorDetail(APIModel):
    field: str | None = None
    message: str
    type: str | None = None


class ErrorEnvelope(APIModel):
    code: str
    message: str
    details: list[ErrorDetail] | list[dict[str, Any]] | str | None = None
    request_id: str | None = None


class ErrorResponse(APIModel):
    error: ErrorEnvelope


class LocationIn(APIModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class PointGeometry(APIModel):
    type: Literal["Point"] = "Point"
    coordinates: list[float] = Field(min_length=2, max_length=3)

    @field_validator("coordinates")
    @classmethod
    def _valid_point(cls, value: list[float]) -> list[float]:
        if not -180 <= value[0] <= 180 or not -90 <= value[1] <= 90:
            raise ValueError("Coordinates must be [longitude, latitude]")
        return value


class LineStringGeometry(APIModel):
    type: Literal["LineString"] = "LineString"
    coordinates: list[list[float]] = Field(min_length=2)


class GeoJSONFeature(APIModel):
    type: Literal["Feature"] = "Feature"
    id: str | None = None
    geometry: dict[str, Any] | None = None
    properties: dict[str, Any] = Field(default_factory=dict)


class FeatureCollection(APIModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[GeoJSONFeature]
    properties: dict[str, Any] = Field(default_factory=dict)


class Page(APIModel, Generic[T]):
    items: list[T]
    total: int | None = None
    limit: int
    offset: int
    has_more: bool = False


class EvidenceBadge(APIModel):
    category: EvidenceCategory
    status: EvidenceStatus
    label: str
    source_name: str | None = None
    dataset_version: str | None = None
    observed_at: datetime | None = None
    verified_at: datetime | None = None
    limitations: list[str] = Field(default_factory=list)


class DataVersions(APIModel):
    datasets: list[dict[str, Any]] = Field(default_factory=list)


class HealthResponse(APIModel):
    status: Literal["ok", "degraded", "unavailable"]
    version: str
    checks: dict[str, str] = Field(default_factory=dict)
    time: datetime


class MessageResponse(APIModel):
    message: str


class PaginationParams:
    def __init__(self, limit: int = 25, offset: int = 0) -> None:
        self.limit = min(max(limit, 1), 100)
        self.offset = max(offset, 0)
