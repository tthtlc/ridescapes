"""Elevation sampling, profiles, contours, hillshade and preview."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db.session import get_db
from app.schemas.route import ElevationPreviewRequest
from app.services.elevation import (
    contours,
    hillshade_png,
    point_elevation,
    profile_for_coords,
    profile_for_route,
)
from app.services.route_service import get_route

router = APIRouter(tags=["Elevation and terrain"])


def _bbox(value: str) -> tuple[float, float, float, float]:
    try:
        parts = [float(item) for item in value.split(",")]
    except ValueError as exc:
        raise AppError(422, "invalid_bbox", "bbox must be minLng,minLat,maxLng,maxLat") from exc
    if len(parts) != 4 or not (-180 <= parts[0] < parts[2] <= 180 and -90 <= parts[1] < parts[3] <= 90):
        raise AppError(422, "invalid_bbox", "bbox must be minLng,minLat,maxLng,maxLat within valid ranges")
    return tuple(parts)  # type: ignore[return-value]


@router.get("/elevation")
async def get_elevation(lat: float = Query(ge=-90, le=90), lng: float = Query(ge=-180, le=180)):
    return await point_elevation(lat, lng)


@router.get("/elevation/profile")
async def get_profile(
    route_id: str = Query(),
    sample_spacing_m: float = Query(default=50, ge=10, le=500),
    db: AsyncSession = Depends(get_db),
):
    route = await get_route(db, route_id)
    result = await profile_for_route(db, route, spacing_m=sample_spacing_m, persist=True)
    await db.commit()
    result["route_id"] = str(route.id)
    result["route_version_id"] = str(route.route_version_id)
    return result


@router.get("/elevation/contours")
async def get_contours(
    bbox: str = Query(description="minLng,minLat,maxLng,maxLat"),
    interval_m: float = Query(default=2.0, ge=0.5, le=25),
):
    return await contours(_bbox(bbox), interval_m=interval_m)


@router.get("/elevation/hillshade")
async def get_hillshade(
    bbox: str = Query(description="minLng,minLat,maxLng,maxLat"),
    azimuth: float = Query(default=315, ge=0, le=360),
    altitude: float = Query(default=45, ge=5, le=90),
):
    image, metadata = await hillshade_png(_bbox(bbox), azimuth=azimuth, altitude=altitude)
    return Response(
        content=image,
        media_type="image/png",
        headers={
            "Cache-Control": "public, max-age=3600",
            "X-Elevation-Source": str(metadata.get("source")),
            "X-Elevation-Dataset": str(metadata.get("dataset")),
            "X-Elevation-Resolution-M": str(metadata.get("resolution_m")),
            "X-Elevation-Confidence": str(metadata.get("confidence")),
            "X-Elevation-Bbox": ",".join(str(v) for v in metadata.get("bbox", [])),
            "X-Elevation-Note": "Hillshade is a visual terrain aid, not a safety or accessibility assessment.",
        },
    )


@router.post("/routes/elevation-preview")
async def preview_elevation(
    payload: ElevationPreviewRequest,
    db: AsyncSession = Depends(get_db),
):
    if payload.route_id:
        route = await get_route(db, payload.route_id)
        result = await profile_for_route(db, route, spacing_m=payload.sample_spacing_m, persist=False)
        result["route_id"] = str(route.id)
        result["route_version_id"] = str(route.route_version_id)
        return result
    assert payload.geometry is not None
    result = await profile_for_coords(payload.geometry.coordinates, payload.sample_spacing_m)
    result["route_id"] = None
    result["preview"] = True
    return result
