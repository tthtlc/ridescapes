"""Unmanned-aircraft flying zones and pre-generated bicycle access routes.

This is a planning layer, not an airspace-clearance service. Every response
states the snapshot date and points to OneMap Drone Query as the authoritative
check. Temporary restrictions are not inferred.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db.session import get_db
from app.models.enums import UavRestrictionStatus, UavZoneKind
from app.models.network import DataSource
from app.models.route import Route
from app.models.uav import UavFlyingZone, UavZoneAccessRoute, UavZoneVersion
from app.services.geo import to_geojson

router = APIRouter(prefix="/uav", tags=["Unmanned aircraft"])

AUTHORITATIVE_URL = "https://www.onemap.gov.sg/droneQuery"
DISCLAIMER = (
    "This is a point-in-time planning snapshot, not a permit and not legal advice. It is not "
    "exhaustive and temporary restrictions can change at any time. Check OneMap Drone Query "
    "before every flight."
)


def _active_versions():
    return select(UavZoneVersion.id).where(UavZoneVersion.status == "active")


def _current_condition():
    now = datetime.now(UTC)
    return or_(UavFlyingZone.effective_to.is_(None), UavFlyingZone.effective_to > now)


def _parse_bbox(value: str) -> tuple[float, float, float, float]:
    try:
        parts = [float(item) for item in value.split(",")]
    except ValueError as exc:
        raise AppError(422, "invalid_bbox", "bbox must be minLng,minLat,maxLng,maxLat") from exc
    if len(parts) != 4 or not (
        -180 <= parts[0] < parts[2] <= 180 and -90 <= parts[1] < parts[3] <= 90
    ):
        raise AppError(422, "invalid_bbox", "bbox must be minLng,minLat,maxLng,maxLat within valid ranges")
    return tuple(parts)  # type: ignore[return-value]


async def _access_routes_by_zone(
    db: AsyncSession, zone_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[dict[str, Any]]]:
    if not zone_ids:
        return {}
    rows = (
        await db.execute(
            select(UavZoneAccessRoute, Route)
            .outerjoin(Route, Route.id == UavZoneAccessRoute.route_id)
            .where(UavZoneAccessRoute.zone_id.in_(zone_ids))
            .order_by(UavZoneAccessRoute.distance_m.nulls_last(), UavZoneAccessRoute.landmark_name)
        )
    ).all()
    grouped: dict[uuid.UUID, list[dict[str, Any]]] = {}
    for access, route in rows:
        grouped.setdefault(access.zone_id, []).append(
            {
                "id": str(access.id),
                "route_id": str(access.route_id) if access.route_id else None,
                "route_slug": route.slug if route else None,
                "route_title": route.title if route else None,
                "landmark": {
                    "name": access.landmark_name,
                    "kind": access.landmark_kind,
                    "lat": access.landmark_lat,
                    "lng": access.landmark_lng,
                    "source_url": access.landmark_source_url,
                },
                "access_mode": access.access_mode,
                "distance_m": access.distance_m,
                "duration_min_low": access.duration_min_low,
                "duration_min_high": access.duration_min_high,
                "generator": access.generator,
                "generated_at": access.generated_at.isoformat(),
                "evidence_status": access.evidence_status.value,
                "notes": access.notes,
                "route_url": f"/api/v1/routes/{access.route_id}" if access.route_id else None,
                "gpx_url": f"/api/v1/routes/{access.route_id}/gpx" if access.route_id else None,
                "geometry": to_geojson(route.geometry) if route is not None else None,
            }
        )
    return grouped


def _serialize_zone(
    zone: UavFlyingZone,
    *,
    access_routes: list[dict[str, Any]],
    include_geometry: bool,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": str(zone.id),
        "name": zone.name,
        "zone_kind": zone.zone_kind.value,
        "restriction_status": zone.restriction_status.value,
        "authority": zone.authority,
        "description": zone.description,
        "restriction_text": zone.restriction_text,
        "altitude_limit_ft": zone.altitude_limit_ft,
        "source_url": zone.source_url,
        "source_layer": zone.source_layer,
        "effective_from": zone.effective_from.isoformat() if zone.effective_from else None,
        "effective_to": zone.effective_to.isoformat() if zone.effective_to else None,
        "source_updated_at": zone.source_updated_at.isoformat() if zone.source_updated_at else None,
        "retrieved_at": zone.retrieved_at.isoformat(),
        "is_current": zone.effective_to is None or zone.effective_to > datetime.now(UTC),
        "is_official": zone.is_official,
        "notes": zone.notes,
        "label": (
            {"lat": zone.label_lat, "lng": zone.label_lng}
            if zone.label_lat is not None and zone.label_lng is not None
            else None
        ),
        "access_routes": access_routes,
        "check_url": AUTHORITATIVE_URL,
        "disclaimer": DISCLAIMER,
    }
    if include_geometry:
        payload["geometry"] = to_geojson(zone.geom)
    return payload


async def _snapshot(db: AsyncSession) -> dict[str, Any]:
    versions = (
        await db.execute(
            select(UavZoneVersion, DataSource)
            .join(DataSource, DataSource.id == UavZoneVersion.data_source_id)
            .where(UavZoneVersion.status == "active")
            .order_by(DataSource.name)
        )
    ).all()
    return {
        "authoritative_url": AUTHORITATIVE_URL,
        "disclaimer": DISCLAIMER,
        "generated_at": datetime.now(UTC).isoformat(),
        "sources": [
            {
                "publisher": source.publisher,
                "name": source.name,
                "version_label": version.version_label,
                "retrieved_at": version.retrieved_at.isoformat(),
                "feature_count": version.feature_count,
                "attribution": source.attribution,
                "source_url": source.source_url,
            }
            for version, source in versions
        ],
        "note": (
            "Zone counts are snapshot row counts, not an airspace clearance. "
            "Absence of a mapped zone does not mean flying is allowed."
        ),
    }


@router.get("/zones")
async def list_zones(
    kind: UavZoneKind | None = None,
    restriction_status: UavRestrictionStatus | None = None,
    bbox: str | None = Query(default=None, description="minLng,minLat,maxLng,maxLat"),
    include_expired: bool = False,
    include_geometry: bool = False,
    limit: int = Query(default=400, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    conditions = [UavFlyingZone.version_id.in_(_active_versions())]
    if not include_expired:
        conditions.append(_current_condition())
    if kind:
        conditions.append(UavFlyingZone.zone_kind == kind)
    if restriction_status:
        conditions.append(UavFlyingZone.restriction_status == restriction_status)
    if bbox:
        env = _parse_bbox(bbox)
        conditions.append(
            func.ST_Intersects(
                UavFlyingZone.geom,
                func.ST_MakeEnvelope(env[0], env[1], env[2], env[3], 4326),
            )
        )

    total = int(
        (await db.execute(select(func.count(UavFlyingZone.id)).where(*conditions))).scalar_one()
    )
    ordering = case(
        (UavFlyingZone.restriction_status == UavRestrictionStatus.recommended, 0),
        (UavFlyingZone.restriction_status == UavRestrictionStatus.conditional, 1),
        (UavFlyingZone.restriction_status == UavRestrictionStatus.permit_required, 2),
        (UavFlyingZone.restriction_status == UavRestrictionStatus.prohibited, 3),
        else_=4,
    )
    zones = (
        await db.execute(
            select(UavFlyingZone)
            .where(*conditions)
            .order_by(ordering, UavFlyingZone.name)
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()
    access = await _access_routes_by_zone(db, [zone.id for zone in zones])
    count_conditions = [UavFlyingZone.version_id.in_(_active_versions())]
    if not include_expired:
        count_conditions.append(_current_condition())
    counts_by_status = (
        await db.execute(
            select(UavFlyingZone.restriction_status, func.count(UavFlyingZone.id))
            .where(*count_conditions)
            .group_by(UavFlyingZone.restriction_status)
        )
    ).all()
    counts_by_kind = (
        await db.execute(
            select(UavFlyingZone.zone_kind, func.count(UavFlyingZone.id))
            .where(*count_conditions)
            .group_by(UavFlyingZone.zone_kind)
        )
    ).all()
    return {
        "items": [
            _serialize_zone(
                zone,
                access_routes=access.get(zone.id, []),
                include_geometry=include_geometry,
            )
            for zone in zones
        ],
        "limit": limit,
        "offset": offset,
        "total": total,
        "counts_by_status": {
            status.value if hasattr(status, "value") else str(status): count
            for status, count in counts_by_status
        },
        "counts_by_kind": {
            kind_.value if hasattr(kind_, "value") else str(kind_): count
            for kind_, count in counts_by_kind
        },
        "snapshot": await _snapshot(db),
    }


@router.get("/zones/{zone_id}")
async def zone_detail(zone_id: str, db: AsyncSession = Depends(get_db)):
    try:
        uid = uuid.UUID(zone_id)
    except ValueError as exc:
        raise AppError(404, "uav_zone_not_found", "UAV zone not found") from exc
    zone = await db.get(UavFlyingZone, uid)
    if zone is None:
        raise AppError(404, "uav_zone_not_found", "UAV zone not found")
    active = (
        await db.execute(
            select(func.count(UavZoneVersion.id)).where(
                UavZoneVersion.id == zone.version_id,
                UavZoneVersion.status == "active",
            )
        )
    ).scalar_one()
    if not active:
        raise AppError(404, "uav_zone_not_found", "UAV zone not found")
    access = await _access_routes_by_zone(db, [zone.id])
    payload = _serialize_zone(
        zone, access_routes=access.get(zone.id, []), include_geometry=True
    )
    payload["snapshot"] = await _snapshot(db)
    return payload


@router.get("/summary")
async def summary(db: AsyncSession = Depends(get_db)):
    return await _snapshot(db)
