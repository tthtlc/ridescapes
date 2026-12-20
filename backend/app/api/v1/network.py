"""Official cycling network, lamp evidence and connector endpoints."""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.db.session import get_db
from app.models.network import (
    CyclingPathSegment,
    CyclingPathVersion,
    DataSource,
    VerifiedConnector,
)
from app.services.geo import to_geojson

router = APIRouter(tags=["Cycling network"])

SOURCE_URL = "https://data.gov.sg/datasets/d_8f468b25193f64be8a16fa7d8f60f553/view"


def parse_bbox(value: str) -> tuple[float, float, float, float]:
    try:
        parts = [float(part) for part in value.split(",")]
    except ValueError as exc:
        raise AppError(422, "invalid_bbox", "bbox must be minLng,minLat,maxLng,maxLat") from exc
    if len(parts) != 4:
        raise AppError(422, "invalid_bbox", "bbox must be minLng,minLat,maxLng,maxLat")
    minx, miny, maxx, maxy = parts
    if not (-180 <= minx < maxx <= 180 and -90 <= miny < maxy <= 90):
        raise AppError(422, "invalid_bbox", "bbox coordinates are outside the valid range")
    return minx, miny, maxx, maxy


async def active_version(db: AsyncSession) -> CyclingPathVersion:
    version = (
        await db.execute(
            select(CyclingPathVersion)
            .where(CyclingPathVersion.status == "active")
            .order_by(CyclingPathVersion.ingested_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if version is None:
        raise AppError(
            503,
            "cycling_network_unavailable",
            "No official cycling-path dataset version is loaded. Run the ingestion job first.",
        )
    return version


async def version_metadata(db: AsyncSession, version: CyclingPathVersion) -> dict:
    source = await db.get(DataSource, version.data_source_id)
    return {
        "version_id": str(version.id),
        "version_label": version.version_label,
        "source_dataset_version": version.source_dataset_version,
        "retrieved_at": version.retrieved_at.isoformat(),
        "ingested_at": version.ingested_at.isoformat(),
        "checksum": version.checksum,
        "feature_count": version.feature_count,
        "source_name": source.name if source else None,
        "publisher": source.publisher if source else None,
        "dataset_id": source.dataset_id if source else None,
        "source_url": source.source_url if source else SOURCE_URL,
        "license": source.license if source else None,
        "attribution": source.attribution if source else None,
        "provenance": version.provenance,
        "notes": [
            "This layer is official mapped geometry, not a field verification that every line is continuously rideable.",
            "Source attributes are preserved exactly and are not treated as completeness claims.",
        ],
    }


def path_feature(segment: CyclingPathSegment, version: CyclingPathVersion, *, distance_m: float | None = None) -> dict:
    props = {
        "name": segment.name,
        "source_objectid": segment.source_objectid,
        "source_class": segment.source_class,
        "agency_maint": segment.agency_maint,
        "length_m": segment.length_m,
        "source_updated_at": segment.source_updated_at.isoformat() if segment.source_updated_at else None,
        "source_attributes": segment.source_attributes,
        "source_category": "official_mapped",
        "evidence_status": "unverified",
        "dataset_version": version.version_label,
        "source_url": SOURCE_URL,
        "note": "Official mapped geometry; continuity, access and condition are not field verified.",
    }
    if distance_m is not None:
        props["distance_m"] = round(distance_m, 1)
    return {
        "type": "Feature",
        "id": str(segment.id),
        "geometry": to_geojson(segment.derived_geometry),
        "properties": props,
    }


@router.get("/cycling-paths")
async def list_cycling_paths(
    bbox: str | None = Query(default=None, description="minLng,minLat,maxLng,maxLat"),
    limit: int = Query(default=1000, ge=1, le=5000),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    version = await active_version(db)
    stmt = select(CyclingPathSegment).where(
        CyclingPathSegment.version_id == version.id,
        CyclingPathSegment.is_operational.is_(True),
    )
    if bbox:
        env = parse_bbox(bbox)
        stmt = stmt.where(
            func.ST_Intersects(
                CyclingPathSegment.derived_geometry,
                func.ST_MakeEnvelope(env[0], env[1], env[2], env[3], 4326),
            )
        )
    stmt = stmt.order_by(CyclingPathSegment.source_objectid).limit(limit).offset(offset)
    segments = (await db.execute(stmt)).scalars().all()
    return {
        "type": "FeatureCollection",
        "features": [path_feature(segment, version) for segment in segments],
        "properties": {
            "returned": len(segments),
            "limit": limit,
            "offset": offset,
            "source_category": "official_mapped",
            "legend_label": "Official mapped cycling-path geometry (not field verified)",
            **await version_metadata(db, version),
        },
    }


@router.get("/cycling-paths/nearby")
async def cycling_paths_nearby(
    lat: float = Query(ge=-90, le=90),
    lng: float = Query(ge=-180, le=180),
    radius_m: float = Query(default=500, ge=10, le=3000),
    limit: int = Query(default=300, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    version = await active_version(db)
    rows = (
        await db.execute(
            text(
                """
                SELECT id, source_objectid, source_class, name, agency_maint, length_m,
                       source_attributes, source_updated_at,
                       ST_AsGeoJSON(derived_geometry) AS geom,
                       ST_Distance(derived_geometry::geography, ST_GeogFromText(:point)) AS distance_m
                FROM cycling_path_segments
                WHERE version_id = :version_id
                  AND is_operational = true
                  AND ST_DWithin(derived_geometry::geography, ST_GeogFromText(:point), :radius)
                ORDER BY distance_m
                LIMIT :limit
                """
            ),
            {
                "point": f"POINT({lng} {lat})",
                "radius": radius_m,
                "version_id": str(version.id),
                "limit": limit,
            },
        )
    ).mappings().all()
    features = []
    for row in rows:
        features.append(
            {
                "type": "Feature",
                "id": str(row["id"]),
                "geometry": json.loads(row["geom"]),
                "properties": {
                    "name": row["name"],
                    "source_objectid": row["source_objectid"],
                    "source_class": row["source_class"],
                    "agency_maint": row["agency_maint"],
                    "length_m": row["length_m"],
                    "source_updated_at": row["source_updated_at"].isoformat() if row["source_updated_at"] else None,
                    "source_attributes": row["source_attributes"],
                    "distance_m": round(row["distance_m"], 1),
                    "source_category": "official_mapped",
                    "evidence_status": "unverified",
                    "dataset_version": version.version_label,
                },
            }
        )
    return {
        "type": "FeatureCollection",
        "features": features,
        "properties": {
            "returned": len(features),
            "radius_m": radius_m,
            "source_category": "official_mapped",
            **await version_metadata(db, version),
        },
    }


@router.get("/cycling-paths/{path_id}")
async def get_cycling_path(path_id: str, db: AsyncSession = Depends(get_db)):
    try:
        pid = uuid.UUID(path_id)
    except ValueError as exc:
        raise AppError(404, "path_not_found", "Cycling path segment not found") from exc
    segment = await db.get(CyclingPathSegment, pid)
    if segment is None:
        raise AppError(404, "path_not_found", "Cycling path segment not found")
    version = await db.get(CyclingPathVersion, segment.version_id)
    if version is None:
        raise AppError(404, "path_not_found", "Cycling path segment not found")
    return {
        "feature": path_feature(segment, version),
        "evidence": {
            "source_category": "official_mapped",
            "evidence_status": "unverified",
            "source_geometry_preserved": True,
            "derived_geometry_note": "The derived geometry is a noding/simplification of the preserved source line.",
            "dataset": await version_metadata(db, version),
            "limitations": [
                "Presence in the dataset means a line is mapped, not that it is continuously rideable or accessible.",
                "A missing source attribute is unknown, not proof that the attribute is false.",
            ],
        },
    }


@router.get("/cycling-paths/{path_id}/evidence")
async def cycling_path_evidence(path_id: str, db: AsyncSession = Depends(get_db)):
    public = await get_cycling_path(path_id, db)
    return public["evidence"]


@router.get("/connectors")
async def list_connectors(
    bbox: str | None = Query(default=None),
    limit: int = Query(default=300, ge=1, le=2000),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(VerifiedConnector).where(VerifiedConnector.is_operational.is_(True))
    if bbox:
        env = parse_bbox(bbox)
        stmt = stmt.where(
            func.ST_Intersects(
                VerifiedConnector.geom,
                func.ST_MakeEnvelope(env[0], env[1], env[2], env[3], 4326),
            )
        )
    stmt = stmt.order_by(VerifiedConnector.name).limit(limit)
    connectors = (await db.execute(stmt)).scalars().all()
    return {
        "type": "FeatureCollection",
        "features": [connector_feature(connector) for connector in connectors],
        "properties": {
            "returned": len(connectors),
            "source_category": "verified_connector",
            "legend_label": "Access links and connectors (verified or requiring review)",
        },
    }


def connector_feature(connector: VerifiedConnector) -> dict:
    return {
        "type": "Feature",
        "id": str(connector.id),
        "geometry": to_geojson(connector.geom),
        "properties": {
            "name": connector.name,
            "description": connector.description,
            "status": connector.status,
            "source_category": "verified_connector",
            "evidence_status": "verified" if connector.status == "verified" else "unverified",
            "verified_at": connector.verified_at.isoformat() if connector.verified_at else None,
            "evidence_url": connector.evidence_url,
            "access_notes": connector.access_notes,
            "evidence_notes": connector.evidence_notes,
        },
    }


@router.get("/connectors/{connector_id}")
async def get_connector(connector_id: str, db: AsyncSession = Depends(get_db)):
    try:
        cid = uuid.UUID(connector_id)
    except ValueError as exc:
        raise AppError(404, "connector_not_found", "Connector not found") from exc
    connector = await db.get(VerifiedConnector, cid)
    if connector is None:
        raise AppError(404, "connector_not_found", "Connector not found")
    return connector_feature(connector)
