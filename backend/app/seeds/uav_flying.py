"""Additively seed the UAV flying-zone layer and pre-generated access routes.

Unlike ``app.seeds.seed`` this module never truncates tables. It is safe to run
against the demo database that is already serving the public site.

Usage from the backend directory:
    python -m app.seeds.uav_flying
    python -m app.seeds.uav_flying --skip-zones
    python -m app.seeds.uav_flying --only uav-access-dover-road-uafa-from-dover-mrt
"""

from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import configure_logging, get_logger
from app.db.session import AsyncSessionLocal, engine
from app.ingest.base import checksum_bytes
from app.ingest.uav_zones import ingest_uav_zones
from app.models import (
    DataSource,
    MapLayer,
    Route,
    RouteEvidence,
    RouteSection,
    RouteStop,
    RouteVersion,
    UavFlyingZone,
    UavZoneAccessRoute,
    UavZoneVersion,
    User,
)
from app.models.enums import (
    DatasetLayerType,
    EvidenceCategory,
    EvidenceStatus,
    RouteKind,
    RouteSectionKind,
    RouteStopKind,
    UavZoneKind,
    UserRole,
)
from app.seeds.seed import NOW, _finalize_route, _new_route
from app.seeds.uav_access_routes_geometry import UAV_ACCESS_ROUTES
from app.services.geo import wkt_point

logger = get_logger(__name__)

FIXTURES = Path(__file__).resolve().parents[2] / "data" / "fixtures"
UAV_FIXTURE = FIXTURES / "uav_zones_2026-11-27.geojson"
UAV_VERSION_LABEL = "UAV-2026-11-27"
ZONE_SOURCE_SLUG = "caas_uav_zone_layers"
ZONE_LAYER_SLUG = "uav_flying_zones"


async def ensure_uav_layer(db: AsyncSession) -> MapLayer:
    layer = (
        await db.execute(select(MapLayer).where(MapLayer.slug == ZONE_LAYER_SLUG))
    ).scalar_one_or_none()
    if layer is not None:
        return layer
    source = (
        await db.execute(select(DataSource).where(DataSource.slug == ZONE_SOURCE_SLUG))
    ).scalar_one_or_none()
    layer = MapLayer(
        slug=ZONE_LAYER_SLUG,
        name="Unmanned-aircraft flying areas and restricted airspace",
        description=(
            "Point-in-time snapshot of OneMap Drone Query and NParks UAV restrictions. "
            "Not exhaustive; check OneMap before flying."
        ),
        layer_type=DatasetLayerType.uav_flying_zones,
        source_category=EvidenceCategory.official_mapped,
        data_source_id=source.id if source else None,
        style={"colour": "#2F6F4E"},
        layer_metadata={
            "legend": True,
            "authoritative_check": "https://www.onemap.gov.sg/droneQuery",
            "limitations": (
                "A mapped zone is not a permit or legal clearance. Temporary restrictions change."
            ),
        },
        is_public=True,
        display_order=125,
    )
    db.add(layer)
    await db.flush()
    return layer


async def ensure_uav_zones(db: AsyncSession) -> dict[str, Any]:
    """Import the fixture, or refresh it when the committed file changes.

    The check is intentionally content-based: a corrected fixture gets a new
    immutable snapshot version, while an unchanged fixture is a no-op.
    """
    if not UAV_FIXTURE.exists():
        raise RuntimeError(f"UAV fixture missing: {UAV_FIXTURE}")
    expected_checksum = checksum_bytes(UAV_FIXTURE.read_bytes())
    active = (
        await db.execute(
            select(UavZoneVersion.checksum, DataSource.slug)
            .join(DataSource, DataSource.id == UavZoneVersion.data_source_id)
            .where(UavZoneVersion.status == "active")
        )
    ).all()
    expected_slugs = {"caas_uav_zone_layers", "nparks_uav_prohibited", "mha_uav_protected"}
    if (
        active
        and {slug for _checksum, slug in active} == expected_slugs
        and all(checksum == expected_checksum for checksum, _slug in active)
    ):
        return {"status": "already_imported", "checksum": expected_checksum}
    summary = await ingest_uav_zones(
        db, file_path=str(UAV_FIXTURE), version_label=UAV_VERSION_LABEL
    )
    return {"status": "imported", **summary.to_dict()}


async def _active_zones_by_record_id(db: AsyncSession) -> dict[str, UavFlyingZone]:
    rows = (
        await db.execute(
            select(UavFlyingZone).where(
                UavFlyingZone.version_id.in_(
                    select(UavZoneVersion.id).where(UavZoneVersion.status == "active")
                )
            )
        )
    ).scalars().all()
    return {zone.source_record_id: zone for zone in rows}


def _generator(record: dict[str, Any]) -> str:
    return "brouter_osm" if record.get("fallback_used") else "mapped_cycling_network"


def _route_title(record: dict[str, Any]) -> str:
    return f"{record['landmark_name']} to {record['zone_name']} by bicycle"


def _authored_sections(record: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "name": section["name"],
            "kind": section["kind"],
            "coords": section["coords"],
            "notes": section.get("notes")
            or "Pre-generated access route; not field verified.",
        }
        for section in record["sections"]
    ]


def _section_kind(value: str | None) -> RouteSectionKind:
    try:
        return RouteSectionKind(str(value or ""))
    except ValueError:
        return RouteSectionKind.road_link


def _section_category(value: str | None, kind: RouteSectionKind) -> EvidenceCategory:
    try:
        return EvidenceCategory(str(value or ""))
    except ValueError:
        return (
            EvidenceCategory.official_mapped
            if kind == RouteSectionKind.mapped_cycling_path
            else EvidenceCategory.product_estimate
        )


def _apply_recorded_section_kinds(
    sections: list[RouteSection], record: dict[str, Any]
) -> None:
    """Keep the generator's actual provenance.

    The generic section builder re-sniffs mapped-path proximity for hand-authored
    routes. For a pre-generated line the generator is the source of truth: a
    BRouter fallback must not be relabelled as an official mapped segment just
    because it runs alongside one.
    """
    for section, recorded in zip(sections, record["sections"], strict=False):
        kind = _section_kind(recorded.get("kind"))
        section.section_kind = kind
        section.source_category = _section_category(recorded.get("source_category"), kind)
        section.evidence_status = EvidenceStatus.unverified
        section.unverified = True
        note = recorded.get("notes") or "Pre-generated access route; not field verified."
        section.notes = (
            f"{note} Generator: {record.get('provider') or 'RideScapes planner'}. "
            "Not a field inspection."
        )


def _apply_recorded_route_metadata(route: Route, record: dict[str, Any]) -> None:
    route.distance_m = record["distance_m"]
    route.estimated_duration_min_low = record["duration_min_low"]
    route.estimated_duration_min_high = record["duration_min_high"]
    route.evidence_summary = (
        (record.get("evidence_summary") or route.evidence_summary or "").strip()
        + " Access routes are planning aids; the destination is a mapped UAV zone, not a flying "
        "permission."
    )


async def _create_or_get_access_route(
    db: AsyncSession,
    record: dict[str, Any],
    *,
    zone: UavFlyingZone,
    editor: User,
) -> tuple[Route, bool]:
    existing = (
        await db.execute(select(Route).where(Route.slug == record["slug"]))
    ).scalar_one_or_none()
    if existing is not None:
        link = (
            await db.execute(
                select(UavZoneAccessRoute).where(UavZoneAccessRoute.route_id == existing.id)
            )
        ).scalar_one_or_none()
        if link is None:
            db.add(
                UavZoneAccessRoute(
                    zone_id=zone.id,
                    route_id=existing.id,
                    landmark_name=record["landmark_name"],
                    landmark_kind=record["landmark_kind"],
                    landmark_lat=record["landmark_lat"],
                    landmark_lng=record["landmark_lng"],
                    landmark_source_url=record["landmark_source_url"],
                    access_mode="bicycle",
                    distance_m=record["distance_m"],
                    duration_min_low=record["duration_min_low"],
                    duration_min_high=record["duration_min_high"],
                    generator=_generator(record),
                    generated_at=datetime.fromisoformat(record["generated_at"]),
                    evidence_status=EvidenceStatus.unverified,
                    notes=(
                        "Pre-generated access route. Not field verified and not permission to fly "
                        "at the destination."
                    ),
                )
            )
        else:
            link.zone_id = zone.id
            link.distance_m = record["distance_m"]
            link.duration_min_low = record["duration_min_low"]
            link.duration_min_high = record["duration_min_high"]
            link.generator = _generator(record)
        sections = (
            await db.execute(
                select(RouteSection)
                .where(RouteSection.route_id == existing.id)
                .order_by(RouteSection.sequence)
            )
        ).scalars().all()
        _apply_recorded_section_kinds(sections, record)
        _apply_recorded_route_metadata(existing, record)
        if existing.current_route_version_id is not None:
            version = await db.get(RouteVersion, existing.current_route_version_id)
            if version is not None:
                total = sum(section.distance_m or 0 for section in sections)
                mapped = sum(
                    section.distance_m or 0
                    for section in sections
                    if section.section_kind == RouteSectionKind.mapped_cycling_path
                )
                version.summary = {
                    **(version.summary or {}),
                    "pre_generated_access_route": True,
                    "generator": _generator(record),
                    "mapped_cycling_path_coverage_pct": round(mapped / total * 100, 1)
                    if total
                    else None,
                    "unverified_sections": sum(1 for section in sections if section.unverified),
                }
        await db.flush()
        return existing, False

    geometry = [[float(point[0]), float(point[1])] for point in record["geometry"]]
    mapped_pct = record.get("mapped_coverage_pct")
    provider = record.get("provider") or "BRouter"
    distance_km = (record.get("distance_m") or 0) / 1000
    route, sections, _coverage = await _new_route(
        db,
        slug=record["slug"],
        title=_route_title(record),
        kind=RouteKind.general,
        themes=["uav", "drone-flying", "access-route"],
        summary=(
            f"Pre-generated bicycle access route from {record['landmark_name']} to "
            f"{record['zone_name']}, {distance_km:.1f} km. This route reaches the mapped "
            "access point; it does not grant permission to fly."
        ),
        description=(
            f"Generated by RideScapes on {record['generated_at'][:10]} to help a rider reach the "
            f"{record['zone_name']} access point from {record['landmark_name']}. The line is a "
            "planning aid assembled from mapped cycling geometry or, where the mapped network is "
            "not connected, a general OpenStreetMap cycling router. It is not a field-verified "
            "route card. Check the UAV zone's current restrictions on OneMap before travelling; "
            "the UAFA or designated-area status is not a flying clearance."
        ),
        geometry=geometry,
        authored_sections=_authored_sections(record),
        user=editor,
        is_loop=False,
    )
    route.source_note = (
        "Pre-generated bicycle access route. Not field verified. The destination is a mapped "
        "UAV-zone access point, not a flying permission."
    )
    route.data_status = "pre_generated_access_route"
    _apply_recorded_section_kinds(sections, record)
    evidence_rows: list[RouteEvidence] = []
    if mapped_pct and mapped_pct > 0:
        evidence_rows.append(
            RouteEvidence(
                route_id=route.id,
                evidence_category=EvidenceCategory.official_mapped,
                evidence_status=EvidenceStatus.unverified,
                title="Official mapped cycling-path coverage check",
                description=f"{mapped_pct}% of the route follows mapped cycling geometry.",
                source_url="https://data.gov.sg/datasets/d_8f468b25193f64be8a16fa7d8f60f553/view",
                confidence="medium",
                limitations=(
                    "Mapped presence is not field verification of continuity, access or condition."
                ),
                observed_at=NOW,
            )
        )
    evidence_rows.append(
        RouteEvidence(
            route_id=route.id,
            evidence_category=EvidenceCategory.product_estimate,
            evidence_status=EvidenceStatus.unverified,
            title=f"Pre-generated access route ({provider} over OpenStreetMap)",
            description=(
                "Generated once by the RideScapes planner. The mapped cycling network could not "
                "connect the endpoints, so this line is a general road-router fallback."
                if record.get("fallback_used")
                else "Generated once by the RideScapes planner from mapped cycling geometry."
            ),
            source_url="https://brouter.de/brouter" if record.get("fallback_used") else None,
            confidence="low" if record.get("fallback_used") else "medium",
            limitations=(
                "May use roads or paths unsuitable for cycling. The router snaps endpoints to the "
                "nearest routable way. Not field verified."
            ),
            observed_at=NOW,
        )
    )
    if zone.source_url:
        evidence_rows.append(
            RouteEvidence(
                route_id=route.id,
                evidence_category=EvidenceCategory.official_mapped,
                evidence_status=EvidenceStatus.unverified,
                title="UAV zone source",
                description=f"{zone.name}: {zone.authority}.",
                source_url=zone.source_url,
                confidence="high",
                limitations=zone.notes
                or "Point-in-time snapshot. OneMap Drone Query is the authoritative check.",
                observed_at=zone.retrieved_at,
            )
        )
    for evidence in evidence_rows:
        db.add(evidence)

    start_lat, start_lng = record["landmark_lat"], record["landmark_lng"]
    end_lat, end_lng = record["zone_lat"], record["zone_lng"]
    stops = [
        (
            RouteStopKind.start,
            f"{record['landmark_name']} (start)",
            start_lat,
            start_lng,
            (
                "Pre-generated access route start at the mapped landmark point. Confirm the "
                "entrance and bicycle access on site; this is not a field-verified meeting point."
            ),
        ),
        (
            RouteStopKind.end,
            f"{record['zone_name']} access point",
            end_lat,
            end_lng,
            (
                "Mapped access point for the UAV zone. This is not a flying permission and not a "
                "field-verified launch spot. Check OneMap Drone Query and landowner rules before "
                "flying."
            ),
        ),
    ]
    for sequence, (kind, title, lat, lng, guidance) in enumerate(stops, start=1):
        db.add(
            RouteStop(
                route_id=route.id,
                sequence=sequence,
                stop_kind=kind,
                title=title,
                description=guidance,
                location=wkt_point(lat, lng),
                ride_line_point=wkt_point(lat, lng),
                safe_stop=False,
                stopping_guidance=guidance,
                public_area_label=None,
                is_public_location=True,
            )
        )
    await _finalize_route(db, route, user=editor, sections=sections, evidence_rows=evidence_rows)
    _apply_recorded_route_metadata(route, record)
    db.add(
        UavZoneAccessRoute(
            zone_id=zone.id,
            route_id=route.id,
            landmark_name=record["landmark_name"],
            landmark_kind=record["landmark_kind"],
            landmark_lat=record["landmark_lat"],
            landmark_lng=record["landmark_lng"],
            landmark_source_url=record["landmark_source_url"],
            access_mode="bicycle",
            distance_m=record["distance_m"],
            duration_min_low=record["duration_min_low"],
            duration_min_high=record["duration_min_high"],
            generator=_generator(record),
            generated_at=datetime.fromisoformat(record["generated_at"]),
            evidence_status=EvidenceStatus.unverified,
            notes=(
                "Pre-generated access route. Not field verified and not permission to fly at the "
                "destination."
            ),
        )
    )
    await db.flush()
    return route, True


async def seed_uav_access_routes(
    db: AsyncSession, *, editor: User, only: str | None = None
) -> dict[str, Any]:
    zones = await _active_zones_by_record_id(db)
    created: list[str] = []
    skipped: list[str] = []
    missing: list[str] = []
    for record in UAV_ACCESS_ROUTES:
        if only and record["slug"] != only:
            continue
        zone = zones.get(record["zone_source_record_id"])
        if zone is None:
            missing.append(record["slug"])
            logger.warning("uav_access_zone_missing", slug=record["slug"])
            continue
        if zone.zone_kind not in {UavZoneKind.open_uafa, UavZoneKind.community_uafa}:
            missing.append(record["slug"])
            logger.warning("uav_access_zone_not_a_flying_area", slug=record["slug"])
            continue
        route, was_created = await _create_or_get_access_route(
            db, record, zone=zone, editor=editor
        )
        (created if was_created else skipped).append(record["slug"])
    await db.flush()
    return {
        "created": created,
        "skipped_existing": skipped,
        "unmatched": missing,
        "access_route_count": len(UAV_ACCESS_ROUTES),
    }


async def _editor(db: AsyncSession) -> User:
    for role in (UserRole.content_editor, UserRole.admin):
        user = (
            await db.execute(
                select(User).where(User.role == role, User.is_active.is_(True)).order_by(User.created_at)
            )
        ).scalars().first()
        if user is not None:
            return user
    raise RuntimeError("No active content editor or administrator account exists to own seeded routes")


async def main_async(args: argparse.Namespace) -> None:
    configure_logging()
    async with AsyncSessionLocal() as db:
        try:
            result: dict[str, Any] = {}
            if not args.skip_zones:
                result["zones"] = await ensure_uav_zones(db)
                await ensure_uav_layer(db)
            if not args.skip_routes:
                editor = await _editor(db)
                result["access_routes"] = await seed_uav_access_routes(
                    db, editor=editor, only=args.only
                )
            await db.commit()
        except Exception:
            await db.rollback()
            raise
    print(json.dumps(result, indent=2, default=str))


def main() -> None:
    parser = argparse.ArgumentParser(description="Additively seed UAV flying zones")
    parser.add_argument("--skip-zones", action="store_true", help="Do not import the zone fixture")
    parser.add_argument("--skip-routes", action="store_true", help="Do not seed access routes")
    parser.add_argument("--only", help="Seed only one access-route slug")
    args = parser.parse_args()

    async def _run() -> None:
        try:
            await main_async(args)
        finally:
            await engine.dispose()

    asyncio.run(_run())


if __name__ == "__main__":
    main()
