"""Official NParks reference datasets: catalogue and viewport features.

These layers are contextual reference data (parks, gardens, trees, habitat and
park tracks). They are not routed over, and a mapped boundary, tree or track is
not a field verification of access, condition or cycling permission.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db.session import get_db
from app.models.enums import NparksDatasetKind
from app.models.network import DataSource, ParkConnectorSegment, ParkConnectorVersion
from app.models.nparks import NparksReferenceFeature, NparksReferenceVersion
from app.models.uav import UavFlyingZone, UavZoneVersion
from app.services.geo import to_geojson
from app.services.nparks import (
    LICENSE,
    NPARKS_DATASETS,
    NPARKS_DATASETS_BY_KIND,
    NparksDatasetDefinition,
)

router = APIRouter(prefix="/nparks", tags=["NParks reference data"])

DISCLAIMER = (
    "Official mapped reference data, not a field inspection. A mapped park boundary, habitat "
    "polygon, tree or track is not an access, safety, opening-hours or cycling-permission "
    "statement. Planning and reference layers are never used by the route planner."
)

HANDLED_ELSEWHERE = (
    {
        "kind": "park_connector_loop",
        "name": "Park Connector Loop",
        "dataset_id": "d_a69ef89737379f231d2ae93fd1c5707f",
        "source_url": "https://data.gov.sg/datasets/d_a69ef89737379f231d2ae93fd1c5707f/view",
        "map_layer": "park_connectors",
        "ingest_command": "pcn",
        "api": "/api/v1/map/features?layers=park_connectors",
        "note": (
            "Imported through its own versioned line layer. The Park Connector Loop is an "
            "indicative network representation and is separate from the LTA cycling-path "
            "routing graph."
        ),
    },
    {
        "kind": "prohibited_drone_areas",
        "name": "Prohibited Drone flying areas at NParks Nature Reserves, Nature Parks and Gardens",
        "dataset_id": "d_15457a8f67905fb6ed890fca2ebac5f7",
        "source_url": "https://data.gov.sg/datasets/d_15457a8f67905fb6ed890fca2ebac5f7/view",
        "map_layer": "uav_flying_zones",
        "ingest_command": "uav-zones",
        "api": "/api/v1/uav/zones?kind=nparks_prohibited",
        "note": (
            "Imported as prohibited-area zones in the UAV snapshot, where each park boundary "
            "is a restriction. OneMap Drone Query remains the authoritative pre-flight check."
        ),
    },
)


def _serialize_version(
    version: NparksReferenceVersion | None,
) -> dict[str, Any] | None:
    if version is None:
        return None
    return {
        "version_label": version.version_label,
        "checksum": version.checksum,
        "feature_count": version.feature_count,
        "retrieved_at": version.retrieved_at.isoformat(),
        "ingested_at": version.ingested_at.isoformat(),
        "source_dataset_version": version.source_dataset_version,
        "provenance": version.provenance,
    }


async def _active_versions(
    db: AsyncSession,
) -> dict[NparksDatasetKind, NparksReferenceVersion]:
    rows = (
        await db.execute(
            select(NparksReferenceVersion)
            .where(NparksReferenceVersion.status == "active")
            .order_by(NparksReferenceVersion.ingested_at.desc())
        )
    ).scalars().all()
    active: dict[NparksDatasetKind, NparksReferenceVersion] = {}
    for version in rows:
        active.setdefault(version.dataset_kind, version)
    return active


async def _pcn_version(db: AsyncSession) -> ParkConnectorVersion | None:
    return (
        await db.execute(
            select(ParkConnectorVersion)
            .where(ParkConnectorVersion.status == "active")
            .order_by(ParkConnectorVersion.ingested_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()


async def _nparks_uav_count(db: AsyncSession) -> int:
    return int(
        (
            await db.execute(
                select(func.count(UavFlyingZone.id))
                .join(UavZoneVersion, UavZoneVersion.id == UavFlyingZone.version_id)
                .join(DataSource, DataSource.id == UavZoneVersion.data_source_id)
                .where(
                    DataSource.slug == "nparks_uav_prohibited",
                    UavZoneVersion.status == "active",
                )
            )
        ).scalar_one()
    )


@router.get("/datasets")
async def list_datasets(db: AsyncSession = Depends(get_db)):
    active = await _active_versions(db)
    pcn_version = await _pcn_version(db)
    pcn_count = 0
    if pcn_version is not None:
        pcn_count = int(
            (
                await db.execute(
                    select(func.count(ParkConnectorSegment.id)).where(
                        ParkConnectorSegment.version_id == pcn_version.id,
                        ParkConnectorSegment.is_operational.is_(True),
                    )
                )
            ).scalar_one()
        )
    nparks_uav_count = await _nparks_uav_count(db)

    datasets = []
    for definition in NPARKS_DATASETS:
        version = active.get(definition.kind)
        datasets.append(
            {
                "kind": definition.kind.value,
                "name": definition.name,
                "description": definition.description,
                "dataset_id": definition.dataset_id,
                "source_url": definition.source_url,
                "license": LICENSE,
                "attribution": definition.attribution,
                "limitations": definition.limitations,
                "update_frequency": definition.update_frequency,
                "geometry_kind": definition.geometry_kind,
                "map_layer": definition.map_layer,
                "map_layer_name": definition.map_layer_name,
                "ingest_command": f"nparks-reference --dataset {definition.kind.value}",
                "imported": version is not None,
                "feature_count": version.feature_count if version else None,
                "active_version": _serialize_version(version),
            }
        )

    elsewhere = []
    for item in HANDLED_ELSEWHERE:
        entry = dict(item)
        if item["map_layer"] == "park_connectors":
            entry["imported"] = pcn_version is not None
            entry["feature_count"] = pcn_count if pcn_version else None
            entry["active_version"] = (
                {
                    "version_label": pcn_version.version_label,
                    "checksum": pcn_version.checksum,
                    "feature_count": pcn_version.feature_count,
                    "retrieved_at": pcn_version.retrieved_at.isoformat(),
                    "ingested_at": pcn_version.ingested_at.isoformat(),
                }
                if pcn_version
                else None
            )
        else:
            entry["imported"] = nparks_uav_count > 0
            entry["feature_count"] = nparks_uav_count
            entry["active_version"] = None
        elsewhere.append(entry)

    return {
        "publisher": "National Parks Board",
        "license": LICENSE,
        "generated_at": datetime.now(UTC).isoformat(),
        "disclaimer": DISCLAIMER,
        "datasets": datasets,
        "handled_elsewhere": elsewhere,
        "note": (
            "Counts are current active-version row counts, not coverage or completeness "
            "measures. Multi-part source lines are counted as individual rows."
        ),
    }


def _parse_bbox(value: str) -> tuple[float, float, float, float]:
    try:
        parts = [float(item) for item in value.split(",")]
    except ValueError as exc:
        raise AppError(422, "invalid_bbox", "bbox must be minLng,minLat,maxLng,maxLat") from exc
    if len(parts) != 4 or not (
        -180 <= parts[0] < parts[2] <= 180 and -90 <= parts[1] < parts[3] <= 90
    ):
        raise AppError(
            422, "invalid_bbox", "bbox must be minLng,minLat,maxLng,maxLat within valid ranges"
        )
    return tuple(parts)  # type: ignore[return-value]


def _feature_payload(
    feature: NparksReferenceFeature,
    version: NparksReferenceVersion,
    definition: NparksDatasetDefinition,
    *,
    include_geometry: bool,
    include_source_attributes: bool = False,
) -> dict[str, Any]:
    properties: dict[str, Any] = {
        "layer": definition.map_layer,
        "dataset_kind": definition.kind.value,
        "dataset_name": definition.name,
        "title": feature.name,
        "source_category": "official_mapped",
        "evidence_status": "unverified",
        "geometry_type": feature.geometry_type,
        "description": feature.description,
        "park_name": feature.park_name,
        "feature_type": feature.feature_type,
        "road_name": feature.road_name,
        "habitat_type": feature.habitat_type,
        "region": feature.region,
        "path_width": feature.path_width,
        "allow_walking": feature.allow_walking,
        "allow_cycling": feature.allow_cycling,
        "allow_wheeling": feature.allow_wheeling,
        "allow_pmd": feature.allow_pmd,
        "is_nature_reserve": feature.is_nature_reserve,
        "hyperlink": feature.hyperlink,
        "more_info": feature.more_info,
        "label": (
            {"lat": feature.label_lat, "lng": feature.label_lng}
            if feature.label_lat is not None and feature.label_lng is not None
            else None
        ),
        "source_updated_at": feature.source_updated_at.isoformat()
        if feature.source_updated_at
        else None,
        "retrieved_at": feature.retrieved_at.isoformat(),
        "dataset_version": version.version_label,
        "source_url": definition.source_url,
        "url": f"/api/v1/nparks/features/{feature.id}",
        "note": definition.limitations,
    }
    if include_source_attributes:
        properties["source_attributes"] = feature.source_attributes
    payload: dict[str, Any] = {
        "type": "Feature",
        "id": str(feature.id),
        "properties": properties,
    }
    if include_geometry:
        payload["geometry"] = to_geojson(feature.geom)
    return payload


@router.get("/features")
async def list_features(
    dataset: NparksDatasetKind | None = Query(
        default=None, description="Limit to one NParks reference dataset"
    ),
    bbox: str | None = Query(default=None, description="minLng,minLat,maxLng,maxLat"),
    geometry_type: str | None = Query(default=None, description="Point, LineString, Polygon or MultiPolygon"),
    allow_cycling: bool | None = Query(
        default=None, description="Filter NParks tracks by the source ALLOW_CYCLING flag"
    ),
    q: str | None = Query(default=None, min_length=2, max_length=120, description="Name search"),
    include_geometry: bool = True,
    limit: int = Query(default=500, ge=1, le=2000),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    active = await _active_versions(db)
    if dataset is not None and dataset not in active:
        raise AppError(
            404,
            "nparks_dataset_not_imported",
            f"No active snapshot exists for the {dataset.value} dataset",
        )
    kinds = [dataset] if dataset is not None else list(active)
    if not kinds:
        return {
            "type": "FeatureCollection",
            "features": [],
            "properties": {
                "datasets": [],
                "total": 0,
                "returned": 0,
                "limit": limit,
                "offset": offset,
                "disclaimer": DISCLAIMER,
                "generated_at": datetime.now(UTC).isoformat(),
            },
        }

    conditions = [
        NparksReferenceFeature.version_id.in_([active[kind].id for kind in kinds])
    ]
    if dataset is not None:
        conditions.append(NparksReferenceFeature.dataset_kind == dataset)
    if bbox:
        env = _parse_bbox(bbox)
        conditions.append(
            func.ST_Intersects(
                NparksReferenceFeature.geom,
                func.ST_MakeEnvelope(env[0], env[1], env[2], env[3], 4326),
            )
        )
    if geometry_type:
        conditions.append(NparksReferenceFeature.geometry_type == geometry_type)
    if allow_cycling is not None:
        conditions.append(NparksReferenceFeature.allow_cycling.is_(allow_cycling))
    if q:
        conditions.append(NparksReferenceFeature.name.ilike(f"%{q}%"))

    total = int(
        (
            await db.execute(
                select(func.count(NparksReferenceFeature.id)).where(*conditions)
            )
        ).scalar_one()
    )
    rows = (
        await db.execute(
            select(NparksReferenceFeature)
            .where(*conditions)
            .order_by(NparksReferenceFeature.name, NparksReferenceFeature.id)
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()
    features = [
        _feature_payload(
            row,
            active[row.dataset_kind],
            NPARKS_DATASETS_BY_KIND[row.dataset_kind],
            include_geometry=include_geometry,
        )
        for row in rows
    ]
    return {
        "type": "FeatureCollection",
        "features": features,
        "properties": {
            "datasets": [kind.value for kind in kinds],
            "bbox": _parse_bbox(bbox) if bbox else None,
            "total": total,
            "returned": len(features),
            "limit": limit,
            "offset": offset,
            "truncated": offset + len(features) < total,
            "disclaimer": DISCLAIMER,
            "generated_at": datetime.now(UTC).isoformat(),
            "note": (
                "Features keep their source access flags where the dataset provides them. "
                "A mapped track is not a guaranteed cycling route."
            ),
        },
    }


@router.get("/features/{feature_id}")
async def feature_detail(feature_id: str, db: AsyncSession = Depends(get_db)):
    try:
        uid = uuid.UUID(feature_id)
    except ValueError as exc:
        raise AppError(404, "nparks_feature_not_found", "NParks feature not found") from exc
    feature = await db.get(NparksReferenceFeature, uid)
    if feature is None:
        raise AppError(404, "nparks_feature_not_found", "NParks feature not found")
    version = (
        await db.execute(
            select(NparksReferenceVersion).where(
                NparksReferenceVersion.id == feature.version_id,
                NparksReferenceVersion.status == "active",
            )
        )
    ).scalar_one_or_none()
    if version is None:
        raise AppError(404, "nparks_feature_not_found", "NParks feature not found")
    definition = NPARKS_DATASETS_BY_KIND[feature.dataset_kind]
    payload = _feature_payload(
        feature,
        version,
        definition,
        include_geometry=True,
        include_source_attributes=True,
    )
    payload["properties"]["source_geometry_type"] = feature.geometry_type
    return payload


@router.get("/layers")
async def layer_catalogue():
    """Map-layer slugs for the eight NParks reference datasets."""
    return {
        "publisher": "National Parks Board",
        "license": LICENSE,
        "disclaimer": DISCLAIMER,
        "layers": [
            {
                "slug": definition.map_layer,
                "name": definition.map_layer_name,
                "dataset_kind": definition.kind.value,
                "geometry_kind": definition.geometry_kind,
                "source_url": definition.source_url,
                "limitations": definition.limitations,
            }
            for definition in NPARKS_DATASETS
        ],
    }
