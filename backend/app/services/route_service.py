"""Route persistence, serialization, GPX export and route-card assembly."""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime
from typing import Any
from xml.etree import ElementTree as ET

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models.enums import (
    EvidenceCategory,
    EvidenceStatus,
    RouteSectionKind,
    RouteStatus,
)
from app.models.route import (
    ElevationProfile,
    Route,
    RouteEvidence,
    RouteSection,
    RouteStop,
    RouteVariant,
    RouteVersion,
)
from app.models.user import User
from app.schemas.route import RouteCreate
from app.services.content_policy import assert_public_copy_allowed, evidence_summary_narrative
from app.services.elevation import profile_for_route
from app.services.geo import line_length_m, to_geojson, wkt_line, wkt_point
from app.services.lighting import lighting_evidence, summary_note


def _iso(value) -> str | None:
    return value.isoformat() if value else None


def serialize_stop(stop: RouteStop) -> dict[str, Any]:
    location = to_geojson(stop.location)
    return {
        "id": str(stop.id),
        "sequence": stop.sequence,
        "stop_kind": stop.stop_kind.value,
        "title": stop.title,
        "description": stop.description,
        "location": location,
        "ride_line_point": to_geojson(stop.ride_line_point),
        "safe_stop": stop.safe_stop,
        "stopping_guidance": stop.stopping_guidance,
        "access_notes": stop.access_notes,
        "photo_permission_notes": stop.photo_permission_notes,
        "public_area_label": stop.public_area_label,
        "is_public_location": stop.is_public_location,
    }


def serialize_section(section: RouteSection) -> dict[str, Any]:
    return {
        "id": str(section.id),
        "sequence": section.sequence,
        "name": section.name,
        "section_kind": section.section_kind.value,
        "source_category": section.source_category.value,
        "evidence_status": section.evidence_status.value,
        "distance_m": section.distance_m,
        "source_segment_ids": section.source_segment_ids,
        "unverified": section.unverified,
        "lighting_proximity": section.lighting_proximity,
        "notes": section.notes,
        "geometry": to_geojson(section.geom),
    }


def serialize_evidence(evidence: RouteEvidence) -> dict[str, Any]:
    return {
        "id": str(evidence.id),
        "evidence_category": evidence.evidence_category.value,
        "evidence_status": evidence.evidence_status.value,
        "title": evidence.title,
        "description": evidence.description,
        "source_url": evidence.source_url,
        "dataset_version": evidence.dataset_version,
        "observed_at": _iso(evidence.observed_at),
        "verified_at": _iso(evidence.verified_at),
        "confidence": evidence.confidence,
        "limitations": evidence.limitations,
    }


def serialize_route_summary(route: Route, *, include_geometry: bool = True) -> dict[str, Any]:
    return {
        "id": str(route.id),
        "slug": route.slug,
        "title": route.title,
        "kind": route.kind.value,
        "themes": route.themes or [],
        "summary": route.summary,
        "status": route.status.value,
        "distance_m": route.distance_m,
        "estimated_duration_min_low": route.estimated_duration_min_low,
        "estimated_duration_min_high": route.estimated_duration_min_high,
        "is_loop": route.is_loop,
        "is_demo": route.is_demo,
        "data_status": route.data_status,
        "geometry": to_geojson(route.geometry) if include_geometry else None,
        "start_point": to_geojson(route.start_point),
        "end_point": to_geojson(route.end_point),
        "evidence_summary": route.evidence_summary,
        "source_note": route.source_note,
        "route_version_id": str(route.route_version_id),
        "published_at": _iso(route.published_at),
    }


async def get_route(db: AsyncSession, route_id: str, *, include_archived: bool = False) -> Route:
    try:
        rid = uuid.UUID(route_id)
    except (ValueError, TypeError) as exc:
        raise AppError(404, "route_not_found", "Route not found") from exc
    route = await db.get(Route, rid)
    if route is None or route.deleted_at is not None:
        raise AppError(404, "route_not_found", "Route not found")
    if route.status == RouteStatus.archived and not include_archived:
        raise AppError(404, "route_not_found", "Route not found")
    return route


async def get_route_by_slug(db: AsyncSession, slug: str) -> Route:
    route = (
        await db.execute(
            select(Route).where(
                Route.slug == slug,
                Route.deleted_at.is_(None),
                Route.status != RouteStatus.archived,
            )
        )
    ).scalar_one_or_none()
    if route is None:
        raise AppError(404, "route_not_found", "Route not found")
    return route


async def route_lighting(db: AsyncSession, route: Route) -> dict[str, Any]:
    geometry = to_geojson(route.geometry) or {}
    return await lighting_evidence(db, geometry.get("coordinates", []))


async def route_elevation_cached(db: AsyncSession, route: Route) -> dict[str, Any] | None:
    geometry = to_geojson(route.geometry) or {}
    coords = geometry.get("coordinates", [])
    if not coords:
        return None
    from app.services.elevation import geometry_hash, get_provider

    ghash = geometry_hash(coords)
    provider = get_provider()
    row = (
        await db.execute(
            select(ElevationProfile).where(
                ElevationProfile.route_id == route.id,
                ElevationProfile.route_geometry_hash == ghash,
            ).order_by(ElevationProfile.generated_at.desc()).limit(1)
        )
    ).scalar_one_or_none()
    if row is None:
        return None
    import json
    import zlib

    decoded = json.loads(zlib.decompress(row.profile_blob))
    return {
        "available": True,
        "cached": True,
        "source": row.provider,
        "dataset": row.dem_version,
        "resolution_m": row.resolution_m,
        "sample_date": row.sample_date,
        "confidence": row.confidence,
        "sample_spacing_m": row.sample_spacing_m,
        "ascent_m": row.ascent_m,
        "descent_m": row.descent_m,
        "max_gradient_pct": row.max_gradient_pct,
        "max_sustained_gradient_pct": row.max_sustained_gradient_pct,
        "steepness_class": row.steepness_class,
        "turnaround_points": row.turnaround_points,
        "profile": decoded,
        "limitations": row.limitations,
        "note": "Cached DEM profile. Request /routes/{id}/elevation to recompute if the DEM version changes.",
        "current_dem_provider": provider.meta.name,
    }


async def route_detail(db: AsyncSession, route: Route, *, include_route_card: bool = True) -> dict[str, Any]:
    stops = (
        await db.execute(select(RouteStop).where(RouteStop.route_id == route.id).order_by(RouteStop.sequence))
    ).scalars().all()
    sections = (
        await db.execute(
            select(RouteSection).where(RouteSection.route_id == route.id).order_by(RouteSection.sequence)
        )
    ).scalars().all()
    evidence = (
        await db.execute(
            select(RouteEvidence).where(RouteEvidence.route_id == route.id).order_by(RouteEvidence.created_at)
        )
    ).scalars().all()
    variants = (
        await db.execute(select(RouteVariant).where(RouteVariant.route_id == route.id).order_by(RouteVariant.name))
    ).scalars().all()
    lighting = await route_lighting(db, route)
    elevation = await route_elevation_cached(db, route)
    detail = serialize_route_summary(route)
    unverified = sum(1 for section in sections if section.unverified)
    mapped = sum(section.distance_m or 0 for section in sections if section.section_kind == RouteSectionKind.mapped_cycling_path)
    total = sum(section.distance_m or 0 for section in sections) or (route.distance_m or 0)
    mapped_coverage = round(mapped / total * 100, 1) if total else None
    route_card = None
    if include_route_card:
        route_card = {
            "review_before_departure": True,
            "distance_km": round((route.distance_m or 0) / 1000, 1),
            "duration_min_range": [route.estimated_duration_min_low, route.estimated_duration_min_high],
            "mapped_cycling_path_coverage_pct": mapped_coverage,
            "unverified_connector_count": unverified,
            "lighting": {
                "available": bool(lighting.get("available")),
                "terminology": "mapped-lamp proximity coverage",
                "summary": summary_note(lighting),
                "disclaimer": lighting.get("disclaimer"),
            },
            "elevation": {
                "available": bool(elevation),
                "ascent_m": elevation.get("ascent_m") if elevation else None,
                "steepness_class": elevation.get("steepness_class") if elevation else None,
                "source": elevation.get("source") if elevation else None,
                "limitations": elevation.get("limitations") if elevation else [],
            },
            "checks": [
                "Check current signs, closures and no-riding or dismount instructions.",
                "Review the unverified sections and decide whether they suit your group.",
                "Carry water, a repair kit and a charged phone; plan a fallback route.",
                "Do not use this route card as evidence of safety, accessibility or lighting.",
            ],
            "route_version_id": str(route.route_version_id),
        }
    detail.update(
        {
            "description": route.description,
            "stops": [serialize_stop(stop) for stop in stops],
            "sections": [serialize_section(section) for section in sections],
            "evidence": [serialize_evidence(item) for item in evidence],
            "variants": [
                {
                    "id": str(variant.id),
                    "name": variant.name,
                    "description": variant.description,
                    "distance_m": variant.distance_m,
                    "geometry": to_geojson(variant.geometry),
                    "is_default": variant.is_default,
                    "tags": variant.tags or [],
                }
                for variant in variants
            ],
            "elevation": elevation,
            "lighting_evidence": lighting,
            "route_card": route_card,
            "mapped_cycling_path_coverage_pct": mapped_coverage,
        }
    )
    return detail


def _route_geometry_coords(route: Route) -> list[list[float]]:
    geometry = to_geojson(route.geometry) or {}
    return geometry.get("coordinates", [])


def _evidence_hash(evidence: list[dict[str, Any]]) -> str:
    body = "|".join(sorted(f"{item.get('title')}:{item.get('source_url')}" for item in evidence))
    return hashlib.sha256(body.encode()).hexdigest()


async def create_route(db: AsyncSession, payload: RouteCreate, *, user: User) -> Route:
    coords = payload.geometry.coordinates
    if len(coords) < 2:
        raise AppError(422, "invalid_geometry", "A route needs at least two coordinates")
    assert_public_copy_allowed(payload.summary, field="summary")
    assert_public_copy_allowed(payload.description, field="description")
    if payload.status == RouteStatus.published and not payload.evidence:
        raise AppError(
            422,
            "evidence_required",
            "Published routes require at least one evidence source. Add route evidence before publishing.",
        )
    if payload.slug:
        existing = (
            await db.execute(select(Route.id).where(Route.slug == payload.slug))
        ).scalar_one_or_none()
        if existing:
            raise AppError(409, "slug_in_use", "A route with this slug already exists")
    distance = line_length_m(coords)
    route = Route(
        slug=payload.slug,
        title=payload.title,
        kind=payload.kind,
        themes=payload.themes,
        summary=payload.summary,
        description=payload.description,
        status=payload.status,
        is_loop=payload.is_loop,
        is_demo=False,
        distance_m=round(distance, 1),
        geometry=wkt_line(coords),
        start_point=wkt_point(coords[0][1], coords[0][0]),
        end_point=wkt_point(coords[-1][1], coords[-1][0]),
        source_note=payload.source_note,
        data_status="editor_created",
        created_by=user.id,
        published_at=datetime.now(UTC) if payload.status == RouteStatus.published else None,
    )
    db.add(route)
    await db.flush()

    for stop_payload in payload.stops:
        loc = stop_payload.location.coordinates
        ride_point = (
            stop_payload.ride_line_point.coordinates if stop_payload.ride_line_point else None
        )
        db.add(
            RouteStop(
                route_id=route.id,
                sequence=stop_payload.sequence,
                stop_kind=stop_payload.stop_kind,
                title=stop_payload.title,
                description=stop_payload.description,
                location=wkt_point(loc[1], loc[0]),
                ride_line_point=wkt_point(ride_point[1], ride_point[0]) if ride_point else None,
                safe_stop=stop_payload.safe_stop,
                stopping_guidance=stop_payload.stopping_guidance,
                access_notes=stop_payload.access_notes,
                photo_permission_notes=stop_payload.photo_permission_notes,
                public_area_label=stop_payload.public_area_label,
                is_public_location=stop_payload.is_public_location,
            )
        )
    if not payload.sections:
        db.add(
            RouteSection(
                route_id=route.id,
                sequence=1,
                name="Curated line",
                section_kind=RouteSectionKind.mapped_cycling_path,
                source_category=payload.evidence[0].evidence_category if payload.evidence else EvidenceCategory.manual_curation,
                evidence_status=EvidenceStatus.not_reviewed,
                distance_m=round(distance, 1),
                notes="Default section generated from the submitted line.",
                geom=wkt_line(coords),
            )
        )
    else:
        for section_payload in payload.sections:
            section_coords = section_payload.geometry.coordinates
            db.add(
                RouteSection(
                    route_id=route.id,
                    sequence=section_payload.sequence,
                    name=section_payload.name,
                    section_kind=section_payload.section_kind,
                    source_category=section_payload.source_category,
                    evidence_status=section_payload.evidence_status,
                    distance_m=round(line_length_m(section_coords), 1),
                    source_segment_ids=section_payload.source_segment_ids,
                    unverified=section_payload.evidence_status != EvidenceStatus.verified,
                    notes=section_payload.notes,
                    geom=wkt_line(section_coords),
                )
            )
    for evidence_payload in payload.evidence:
        db.add(
            RouteEvidence(
                route_id=route.id,
                evidence_category=evidence_payload.evidence_category,
                evidence_status=evidence_payload.evidence_status,
                title=evidence_payload.title,
                description=evidence_payload.description,
                source_url=evidence_payload.source_url,
                dataset_version=evidence_payload.dataset_version,
                confidence=evidence_payload.confidence,
                limitations=evidence_payload.limitations,
            )
        )
    db.add(
        RouteVersion(
            route_id=route.id,
            version_number=1,
            geometry=wkt_line(coords),
            distance_m=round(distance, 1),
            evidence_hash=_evidence_hash([item.model_dump() for item in payload.evidence]),
            summary={"status": payload.status.value, "created_by": str(user.id)},
            created_by=user.id,
            published_at=route.published_at,
        )
    )
    await db.flush()
    version_row = (
        await db.execute(
            select(RouteVersion).where(RouteVersion.route_id == route.id, RouteVersion.version_number == 1)
        )
    ).scalar_one()
    route.current_route_version_id = version_row.id
    route.geometry_hash = hashlib.sha256(
        ";".join(f"{c[0]:.6f},{c[1]:.6f}" for c in coords).encode()
    ).hexdigest()
    evidence_summary = evidence_summary_narrative(
        mapped_coverage_pct=100.0 if payload.sections else None,
        unverified_connector_count=sum(
            1 for section in payload.sections if section.evidence_status != EvidenceStatus.verified
        ),
        lighting_available=False,
        lighting_note=None,
        elevation_available=False,
    )
    route.evidence_summary = evidence_summary
    await db.flush()
    return route


def route_gpx(route: Route, stops: list[RouteStop]) -> bytes:
    gpx = ET.Element(
        "gpx",
        {
            "version": "1.1",
            "creator": "RideScapes",
            "xmlns": "http://www.topografix.com/GPX/1/1",
        },
    )
    metadata = ET.SubElement(gpx, "metadata")
    ET.SubElement(metadata, "name").text = route.title
    ET.SubElement(metadata, "desc").text = (
        (route.evidence_summary or route.summary or "")[:1000]
        + " Route version: "
        + str(route.route_version_id)
    )
    trk = ET.SubElement(gpx, "trk")
    ET.SubElement(trk, "name").text = route.title
    seg = ET.SubElement(trk, "trkseg")
    for lng, lat in _route_geometry_coords(route):
        ET.SubElement(seg, "trkpt", {"lat": str(lat), "lon": str(lng)})
    for stop in stops:
        shape = to_geojson(stop.location)
        if not shape:
            continue
        wpt = ET.SubElement(
            gpx,
            "wpt",
            {"lat": str(shape["coordinates"][1]), "lon": str(shape["coordinates"][0])},
        )
        ET.SubElement(wpt, "name").text = f"{stop.sequence}. {stop.title}"
        if stop.stopping_guidance:
            ET.SubElement(wpt, "desc").text = stop.stopping_guidance
    return ET.tostring(gpx, encoding="utf-8", xml_declaration=True)


async def route_geojson(db: AsyncSession, route: Route) -> dict[str, Any]:
    stops = (
        await db.execute(select(RouteStop).where(RouteStop.route_id == route.id).order_by(RouteStop.sequence))
    ).scalars().all()
    features: list[dict[str, Any]] = [
        {
            "type": "Feature",
            "id": f"route:{route.id}",
            "geometry": to_geojson(route.geometry),
            "properties": {
                "title": route.title,
                "kind": route.kind.value,
                "source_category": "product_estimate",
                "route_version_id": str(route.route_version_id),
                "evidence_summary": route.evidence_summary,
            },
        }
    ]
    for stop in stops:
        features.append(
            {
                "type": "Feature",
                "id": f"stop:{stop.id}",
                "geometry": to_geojson(stop.location),
                "properties": {
                    "title": stop.title,
                    "stop_kind": stop.stop_kind.value,
                    "sequence": stop.sequence,
                    "safe_stop": stop.safe_stop,
                },
            }
        )
    return {
        "type": "FeatureCollection",
        "features": features,
        "properties": {
            "route_version_id": str(route.route_version_id),
            "data_status": route.data_status,
            "generated_by": "RideScapes",
        },
    }


async def compute_and_store_elevation(
    db: AsyncSession, route: Route, spacing_m: float | None = None
) -> dict[str, Any]:
    return await profile_for_route(db, route, spacing_m=spacing_m, persist=True)
