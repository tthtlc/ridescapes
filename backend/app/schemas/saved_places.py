"""Private saved-place bookmarks reusable as Route Planner endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from app.models.enums import EvidenceCategory, EvidenceStatus


class SavedPlaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    note: str | None = Field(default=None, max_length=500)
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    source_layer: str | None = Field(default=None, max_length=60)
    source_feature_id: str | None = Field(default=None, max_length=120)
    source_url: str | None = Field(default=None, max_length=500)
    evidence_category: EvidenceCategory | None = None
    evidence_status: EvidenceStatus | None = None

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("name cannot be blank")
        return stripped


class SavedPlaceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    note: str | None = Field(default=None, max_length=500)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("name cannot be blank")
        return stripped


class SavedPlaceOut(BaseModel):
    id: str
    name: str
    note: str | None
    lat: float
    lng: float
    source_layer: str | None
    source_feature_id: str | None
    source_url: str | None
    evidence_category: str | None
    evidence_status: str | None
    created_at: str
    updated_at: str


class SavedPlaceListOut(BaseModel):
    items: list[SavedPlaceOut]
    limit: int
    remaining: int
    note: str
