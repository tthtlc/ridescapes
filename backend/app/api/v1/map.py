"""Map configuration, layer catalogue, viewport features and geocoding."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from shapely.geometry import mapping, shape
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import AppError
from app.db.session import get_db
from app.models.enums import (
    ObservationReviewStatus,
    ReviewStatus,
    RouteStatus,
    SensitivityLevel,
    SocialRideStatus,
    ViewpointStatus,
)
from app.models.experience import (
    HeritageStop,
    NatureObservation,
    NatureStop,
    Viewpoint,
)
from app.models.moderation import Report
from app.models.network import (
    BikeParking,
    CyclingPathSegment,
    CyclingPathVersion,
    LampPost,
    MapLayer,
    ParkConnectorSegment,
    ParkConnectorVersion,
    PlannedPath,
)
from app.models.nparks import NparksReferenceFeature, NparksReferenceVersion
from app.models.route import Route, RouteStop
from app.models.social import SocialRide
from app.models.uav import UavFlyingZone, UavZoneVersion
from app.services.geo import to_geojson
from app.services.geocoding import reverse_geocode, search_places
from app.services.nparks import NPARKS_DATASETS, NPARKS_DATASETS_BY_MAP_LAYER
from app.services.weather import weather_preview

router = APIRouter(tags=["Map"])

AVAILABLE_LAYERS = {
    "cycling_paths": "Official mapped cycling paths",
    "park_connectors": "NParks Park Connector Loop (indicative)",
    "nparks_parks": "NParks parks & nature reserves",
    "nparks_tracks": "NParks tracks (source access flags)",
    "nparks_playgardens": "Nature playgardens",
    "nparks_community_gardens": "Community gardens",
    "nparks_heritage_roads": "Heritage road green buffers",
    "nparks_tree_conservation": "Tree conservation areas",
    "nparks_coastal_habitat": "Coastal & marine habitat (2010/2011)",
    "nparks_heritage_trees": "Heritage trees",
    "planned_paths": "HDB under-construction paths (not rideable)",
    "planning_paths": "URA planning layer (indicative only)",
    "lamp_posts": "Mapped lamp assets (LTA / OSM, separate)",
    "heritage_stops": "Curated heritage stops",
    "nature_stops": "Curated nature stops",
    "viewpoints": "Curated photography viewpoints",
    "curated_routes": "Curated route lines",
    "public_reports": "Verified/resolved public path reports",
    "nature_observations": "Moderated public observations (approximate)",
    "social_rides": "Public social-ride approximate areas",
    "bicycle_parking": "Bicycle parking (evidence status shown)",
    "uav_flying_zones": "Unmanned-aircraft flying areas and restricted airspace (snapshot)",
}

LEGEND = [
    {
        "key": "official_mapped",
        "label": "Official mapped data",
        "description": "Geometry published by a government source. Mapped does not mean field verified or continuously rideable.",
        "colour": "#4E6F5B",
    },
    {
        "key": "verified",
        "label": "Verified access / connector",
        "description": "A connector with a dated review and evidence link.",
        "colour": "#2E7D6B",
    },
    {
        "key": "user_observation",
        "label": "User observation",
        "description": "Reported by a rider, with review state shown. Not an official record.",
        "colour": "#B7743A",
    },
    {
        "key": "product_estimate",
        "label": "Product-generated estimate",
        "description": "Calculated by RideScapes, for example a DEM profile or an inferred link.",
        "colour": "#8A6FA8",
    },
    {
        "key": "planning_information",
        "label": "Planned / under construction",
        "description": "Planning information only. Never a currently rideable route.",
        "colour": "#9C8B72",
    },
]


def _active_uav_versions():
    return select(UavZoneVersion.id).where(UavZoneVersion.status == "active")


def _current_uav_zone_condition():
    now = datetime.now(UTC)
    return or_(UavFlyingZone.effective_to.is_(None), UavFlyingZone.effective_to > now)


def _viewport_geojson(geometry, tolerance_deg: float) -> dict | None:
    """Simplify presentation polygons without changing the source geometry."""
    data = to_geojson(geometry)
    if not data:
        return None
    if data.get("type") not in {"Polygon", "MultiPolygon"}:
        return data
    simplified = mapping(shape(data).simplify(tolerance_deg, preserve_topology=True))

    def rounded(value):
        if isinstance(value, (list, tuple)):
            return [rounded(item) for item in value]
        if isinstance(value, float):
            return round(value, 5)
        return value

    return {"type": simplified["type"], "coordinates": rounded(simplified["coordinates"])}


def _parse_bbox(value: str) -> tuple[float, float, float, float]:
    try:
        parts = [float(item) for item in value.split(",")]
    except ValueError as exc:
        raise AppError(422, "invalid_bbox", "bbox must be minLng,minLat,maxLng,maxLat") from exc
    if len(parts) != 4 or not (-180 <= parts[0] < parts[2] <= 180 and -90 <= parts[1] < parts[3] <= 90):
        raise AppError(422, "invalid_bbox", "bbox must be minLng,minLat,maxLng,maxLat within valid ranges")
    return tuple(parts)  # type: ignore[return-value]


def _feature(
    *,
    layer: str,
    feature_id: str,
    geometry: dict | None,
    title: str,
    source_category: str,
    evidence_status: str | None,
    extra: dict[str, Any] | None = None,
) -> dict:
    properties = {
        "layer": layer,
        "title": title,
        "source_category": source_category,
        "evidence_status": evidence_status,
        **(extra or {}),
    }
    return {"type": "Feature", "id": feature_id, "geometry": geometry, "properties": properties}


@router.get("/map/config")
async def map_config(db: AsyncSession = Depends(get_db)):
    layers = (
        await db.execute(select(MapLayer).where(MapLayer.is_public.is_(True)).order_by(MapLayer.display_order))
    ).scalars().all()
    return {
        "tile_provider": {
            "name": "OpenStreetMap-compatible XYZ raster",
            "url_template": settings.map_tile_url,
            "attribution": settings.map_tile_attribution,
            "subdomains": settings.map_tile_subdomains,
            "max_zoom": settings.map_max_zoom,
            "note": settings.map_attribution_note,
            "abstraction": "The frontend reads this configuration and can point at any XYZ or style provider without code changes.",
        },
        "layers": [
            {
                "slug": layer.slug,
                "name": layer.name,
                "description": layer.description,
                "source_category": layer.source_category.value,
                "style": layer.style,
                "metadata": layer.layer_metadata,
                "display_order": layer.display_order,
            }
            for layer in layers
        ],
        "available_layers": AVAILABLE_LAYERS,
        "legend": LEGEND,
        "location_policy": {
            "browser_coarse_default": True,
            "precise_requires_explicit_consent": True,
            "continuous_browser_tracking": False,
            "manual_location_fallback": True,
            "public_precision": "Approximate areas only. Precise home and workplace locations are never published.",
        },
        "attribution": [
            settings.map_tile_attribution,
            "Cycling Path Network © Land Transport Authority, via data.gov.sg",
            "Park Connector Loop © National Parks Board, via data.gov.sg",
            "NParks reference layers (parks, tracks, gardens, trees, habitat) © National Parks Board, via data.gov.sg",
            "Lamp Post © Land Transport Authority, via data.gov.sg",
            "OneMap © Singapore Land Authority",
            "Drone flying areas: CAAS, NParks and MHA layer snapshots via OneMap Drone Query; NParks dataset via data.gov.sg",
            "Weather forecasts: Meteorological Service Singapore via data.gov.sg",
        ],
    }


@router.get("/map/layers")
async def map_layers(db: AsyncSession = Depends(get_db)):
    version = (
        await db.execute(
            select(CyclingPathVersion)
            .where(CyclingPathVersion.status == "active")
            .order_by(CyclingPathVersion.ingested_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    pcn_version = (
        await db.execute(
            select(ParkConnectorVersion)
            .where(ParkConnectorVersion.status == "active")
            .order_by(ParkConnectorVersion.ingested_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    counts: dict[str, int | None] = {}
    if version:
        counts["cycling_paths"] = (
            await db.execute(
                select(func.count(CyclingPathSegment.id)).where(
                    CyclingPathSegment.version_id == version.id,
                    CyclingPathSegment.is_operational.is_(True),
                )
            )
        ).scalar_one()
    if pcn_version:
        counts["park_connectors"] = (
            await db.execute(
                select(func.count(ParkConnectorSegment.id)).where(
                    ParkConnectorSegment.version_id == pcn_version.id,
                    ParkConnectorSegment.is_operational.is_(True),
                )
            )
        ).scalar_one()
    nparks_versions = (
        await db.execute(
            select(NparksReferenceVersion)
            .where(NparksReferenceVersion.status == "active")
            .order_by(NparksReferenceVersion.ingested_at.desc())
        )
    ).scalars().all()
    nparks_active: dict = {}
    for nparks_version in nparks_versions:
        nparks_active.setdefault(nparks_version.dataset_kind, nparks_version)
    if nparks_active:
        nparks_counts = (
            await db.execute(
                select(NparksReferenceFeature.version_id, func.count(NparksReferenceFeature.id))
                .where(
                    NparksReferenceFeature.version_id.in_(
                        [version.id for version in nparks_active.values()]
                    )
                )
                .group_by(NparksReferenceFeature.version_id)
            )
        ).all()
        counts_by_version = {version_id: count for version_id, count in nparks_counts}
        for definition in NPARKS_DATASETS:
            nparks_version = nparks_active.get(definition.kind)
            if nparks_version is not None:
                counts[definition.map_layer] = counts_by_version.get(nparks_version.id, 0)
    counts["planned_paths"] = (
        await db.execute(select(func.count(PlannedPath.id)).where(PlannedPath.layer_type == "under_construction_paths"))
    ).scalar_one()
    counts["planning_paths"] = (
        await db.execute(select(func.count(PlannedPath.id)).where(PlannedPath.layer_type == "planning_paths"))
    ).scalar_one()
    counts["lamp_posts"] = (await db.execute(select(func.count(LampPost.id)))).scalar_one()
    counts["heritage_stops"] = (
        await db.execute(
            select(func.count(HeritageStop.id)).where(HeritageStop.review_status == ReviewStatus.approved)
        )
    ).scalar_one()
    counts["nature_stops"] = (
        await db.execute(
            select(func.count(NatureStop.id)).where(NatureStop.sensitivity != SensitivityLevel.restricted)
        )
    ).scalar_one()
    counts["viewpoints"] = (
        await db.execute(select(func.count(Viewpoint.id)).where(Viewpoint.status == ViewpointStatus.published))
    ).scalar_one()
    counts["curated_routes"] = (
        await db.execute(
            select(func.count(Route.id)).where(
                Route.status == RouteStatus.published, Route.deleted_at.is_(None)
            )
        )
    ).scalar_one()
    counts["public_reports"] = (
        await db.execute(
            select(func.count(Report.id)).where(
                Report.is_public.is_(True),
                Report.status.in_(["verified", "resolved"]),
                Report.deleted_at.is_(None),
            )
        )
    ).scalar_one()
    counts["nature_observations"] = (
        await db.execute(
            select(func.count(NatureObservation.id)).where(
                NatureObservation.is_public.is_(True),
                NatureObservation.review_status == ObservationReviewStatus.approved,
                NatureObservation.deleted_at.is_(None),
            )
        )
    ).scalar_one()
    counts["social_rides"] = (
        await db.execute(
            select(func.count(SocialRide.id)).where(
                SocialRide.status == SocialRideStatus.published,
                SocialRide.visibility == "public_approximate",
                SocialRide.deleted_at.is_(None),
            )
        )
    ).scalar_one()
    counts["bicycle_parking"] = (
        await db.execute(select(func.count(BikeParking.id)))
    ).scalar_one()
    counts["uav_flying_zones"] = (
        await db.execute(
            select(func.count(UavFlyingZone.id)).where(
                UavFlyingZone.version_id.in_(_active_uav_versions()),
                _current_uav_zone_condition(),
            )
        )
    ).scalar_one()
    entries = []
    for slug, name in AVAILABLE_LAYERS.items():
        source_category = {
            "cycling_paths": "official_mapped",
            "park_connectors": "official_mapped",
            "planned_paths": "planning_information",
            "planning_paths": "planning_information",
            "lamp_posts": "official_mapped",
            "heritage_stops": "manual_curation",
            "nature_stops": "manual_curation",
            "viewpoints": "manual_curation",
            "curated_routes": "product_estimate",
            "public_reports": "user_observation",
            "nature_observations": "user_observation",
            "social_rides": "user_observation",
            "bicycle_parking": "official_mapped",
            "uav_flying_zones": "official_mapped",
            **{definition.map_layer: "official_mapped" for definition in NPARKS_DATASETS},
        }.get(slug, "product_estimate")
        entries.append(
            {
                "slug": slug,
                "name": name,
                "source_category": source_category,
                "record_count": counts.get(slug),
                "available": (counts.get(slug) or 0) > 0,
                "limitations": _layer_limitations(slug),
            }
        )
    return {
        "layers": entries,
        "legend": LEGEND,
        "cycling_dataset_version": version.version_label if version else None,
        "park_connector_dataset_version": pcn_version.version_label if pcn_version else None,
        "note": "Layer counts are current dataset row counts, not coverage or completeness measures.",
    }


def _layer_limitations(slug: str) -> list[str]:
    limitations = {
        "cycling_paths": [
            "Official symbolic line representation; not a verified continuous or accessible route.",
            "Absence of an attribute is unknown, not false.",
        ],
        "park_connectors": [
            "Indicative Park Connector Loop segments published by NParks; not field verified.",
            "A mapped connector does not confirm continuous rideability, access, lighting or traffic conditions.",
            "The park-connector layer is separate from the LTA cycling-path routing graph.",
        ],
        "planned_paths": ["Under construction or planned. Never use as a currently rideable route."],
        "planning_paths": ["Indicative URA planning information, not an operational path."],
        "lamp_posts": [
            "A mapped lamp is not proof of illumination, maintenance or night safety.",
            "LTA and OSM lamp features are separate and not merged.",
        ],
        "public_reports": ["User observations with moderation state; not an official inspection."],
        "nature_observations": [
            "Approximate public locations only. Sensitive wildlife locations are never published.",
            "Approval means the note passed moderation, not that a species identification is verified.",
        ],
        "social_rides": ["Approximate public area only; exact meeting points are revealed after joining."],
        "bicycle_parking": [
            "Mapped rack locations only; capacity is the source rack count, not live availability.",
            "A mapped rack is not proof that it is present, usable, secure, covered or undamaged today.",
            "LTA and OSM bicycle-parking features are separate and not merged.",
        ],
        "uav_flying_zones": [
            "Point-in-time snapshot of OneMap Drone Query and NParks layers; not exhaustive.",
            "Not a permit and not legal advice. Temporary restrictions can change at any time.",
            "OneMap Drone Query is the authoritative check before flying.",
        ],
    }
    for definition in NPARKS_DATASETS:
        limitations[definition.map_layer] = [
            definition.limitations,
            "Official reference layer only; never used by the route planner as a rideable route.",
        ]
    return limitations.get(slug, [])


@router.get("/map/features")
async def map_features(
    bbox: str = Query(description="minLng,minLat,maxLng,maxLat"),
    layers: str = Query(
        default="cycling_paths,park_connectors,planned_paths,heritage_stops,nature_stops,viewpoints,curated_routes"
    ),
    limit_per_layer: int = Query(default=500, ge=1, le=2000),
    db: AsyncSession = Depends(get_db),
):
    env = _parse_bbox(bbox)
    requested = [part.strip() for part in layers.split(",") if part.strip()]
    unknown = [item for item in requested if item not in AVAILABLE_LAYERS]
    if unknown:
        raise AppError(422, "unknown_layer", f"Unknown map layers: {', '.join(unknown)}")
    envelope = func.ST_MakeEnvelope(env[0], env[1], env[2], env[3], 4326)
    simplification_tolerance = max(0.00002, max(env[2] - env[0], env[3] - env[1]) / 2000)
    features: list[dict] = []
    truncated: list[str] = []

    if "cycling_paths" in requested:
        version = (
            await db.execute(
                select(CyclingPathVersion)
                .where(CyclingPathVersion.status == "active")
                .order_by(CyclingPathVersion.ingested_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if version:
            rows = (
                await db.execute(
                    select(CyclingPathSegment)
                    .where(
                        CyclingPathSegment.version_id == version.id,
                        CyclingPathSegment.is_operational.is_(True),
                        func.ST_Intersects(CyclingPathSegment.derived_geometry, envelope),
                    )
                    .limit(limit_per_layer)
                )
            ).scalars().all()
            if len(rows) == limit_per_layer:
                truncated.append("cycling_paths")
            for segment in rows:
                features.append(
                    _feature(
                        layer="cycling_paths",
                        feature_id=str(segment.id),
                        geometry=to_geojson(segment.derived_geometry),
                        title=segment.name or "Mapped cycling path",
                        source_category="official_mapped",
                        evidence_status="unverified",
                        extra={
                            "agency_maint": segment.agency_maint,
                            "source_class": segment.source_class,
                            "dataset_version": version.version_label,
                            "length_m": segment.length_m,
                        },
                    )
                )

    if "park_connectors" in requested:
        pcn_version = (
            await db.execute(
                select(ParkConnectorVersion)
                .where(ParkConnectorVersion.status == "active")
                .order_by(ParkConnectorVersion.ingested_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if pcn_version:
            rows = (
                await db.execute(
                    select(ParkConnectorSegment)
                    .where(
                        ParkConnectorSegment.version_id == pcn_version.id,
                        ParkConnectorSegment.is_operational.is_(True),
                        func.ST_Intersects(ParkConnectorSegment.derived_geometry, envelope),
                    )
                    .limit(limit_per_layer)
                )
            ).scalars().all()
            if len(rows) == limit_per_layer:
                truncated.append("park_connectors")
            for segment in rows:
                features.append(
                    _feature(
                        layer="park_connectors",
                        feature_id=str(segment.id),
                        geometry=to_geojson(segment.derived_geometry),
                        title=segment.park_name or segment.pcn_loop or "Park connector",
                        source_category="official_mapped",
                        evidence_status="unverified",
                        extra={
                            "park": segment.park_name,
                            "pcn_loop": segment.pcn_loop,
                            "more_info": segment.more_info,
                            "dataset_version": pcn_version.version_label,
                            "length_m": segment.length_m,
                            "note": (
                                "Indicative park-connector line; not field verified and not a guaranteed "
                                "cycling route."
                            ),
                        },
                    )
                )

    requested_nparks = [
        slug for slug in requested if slug in NPARKS_DATASETS_BY_MAP_LAYER
    ]
    if requested_nparks:
        nparks_versions = (
            await db.execute(
                select(NparksReferenceVersion)
                .where(NparksReferenceVersion.status == "active")
                .order_by(NparksReferenceVersion.ingested_at.desc())
            )
        ).scalars().all()
        active_by_kind: dict = {}
        for nparks_version in nparks_versions:
            active_by_kind.setdefault(nparks_version.dataset_kind, nparks_version)
        for slug in requested_nparks:
            definition = NPARKS_DATASETS_BY_MAP_LAYER[slug]
            nparks_version = active_by_kind.get(definition.kind)
            if nparks_version is None:
                continue
            rows = (
                await db.execute(
                    select(NparksReferenceFeature)
                    .where(
                        NparksReferenceFeature.version_id == nparks_version.id,
                        func.ST_Intersects(NparksReferenceFeature.geom, envelope),
                    )
                    .order_by(NparksReferenceFeature.name, NparksReferenceFeature.id)
                    .limit(limit_per_layer)
                )
            ).scalars().all()
            if len(rows) == limit_per_layer:
                truncated.append(slug)
            for row in rows:
                features.append(
                    _feature(
                        layer=slug,
                        feature_id=str(row.id),
                        geometry=_viewport_geojson(row.geom, simplification_tolerance),
                        title=row.name,
                        source_category="official_mapped",
                        evidence_status="unverified",
                        extra={
                            "dataset_kind": definition.kind.value,
                            "dataset_name": definition.name,
                            "dataset_version": nparks_version.version_label,
                            "geometry_type": row.geometry_type,
                            "description": row.description,
                            "park_name": row.park_name,
                            "feature_type": row.feature_type,
                            "road_name": row.road_name,
                            "habitat_type": row.habitat_type,
                            "region": row.region,
                            "path_width": row.path_width,
                            "allow_walking": row.allow_walking,
                            "allow_cycling": row.allow_cycling,
                            "allow_wheeling": row.allow_wheeling,
                            "allow_pmd": row.allow_pmd,
                            "is_nature_reserve": row.is_nature_reserve,
                            "hyperlink": row.hyperlink,
                            "more_info": row.more_info,
                            "label_lat": row.label_lat,
                            "label_lng": row.label_lng,
                            "source_updated_at": row.source_updated_at.isoformat()
                            if row.source_updated_at
                            else None,
                            "url": f"/api/v1/nparks/features/{row.id}",
                            "note": definition.limitations,
                        },
                    )
                )

    if "planned_paths" in requested or "planning_paths" in requested:
        wanted = []
        if "planned_paths" in requested:
            wanted.append("under_construction_paths")
        if "planning_paths" in requested:
            wanted.append("planning_paths")
        rows = (
            await db.execute(
                select(PlannedPath).where(
                    PlannedPath.layer_type.in_(wanted),
                    func.ST_Intersects(PlannedPath.geom, envelope),
                ).limit(limit_per_layer)
            )
        ).scalars().all()
        for row in rows:
            layer_slug = (
                "planned_paths" if row.layer_type.value == "under_construction_paths" else "planning_paths"
            )
            features.append(
                _feature(
                    layer=layer_slug,
                    feature_id=str(row.id),
                    geometry=_viewport_geojson(row.geom, simplification_tolerance),
                    title=row.name or "Planned infrastructure",
                    source_category="planning_information",
                    evidence_status="unverified",
                    extra={
                        "status_text": row.status_text,
                        "expected_completion": row.expected_completion,
                        "public_note": row.public_note,
                    },
                )
            )

    if "lamp_posts" in requested:
        rows = (
            await db.execute(
                select(LampPost).where(func.ST_Intersects(LampPost.location, envelope)).limit(limit_per_layer)
            )
        ).scalars().all()
        if len(rows) == limit_per_layer:
            truncated.append("lamp_posts")
        for lamp in rows:
            features.append(
                _feature(
                    layer="lamp_posts",
                    feature_id=str(lamp.id),
                    geometry=to_geojson(lamp.location),
                    title="Mapped lamp asset",
                    source_category="official_mapped",
                    evidence_status="unverified",
                    extra={
                        "source_variant": lamp.source_variant,
                        "proximity_only": True,
                        "note": "Mapped asset location only; not proof that the lamp works or the path is lit.",
                    },
                )
            )

    if "heritage_stops" in requested:
        rows = (
            await db.execute(
                select(HeritageStop, RouteStop)
                .join(RouteStop, RouteStop.id == HeritageStop.route_stop_id)
                .where(
                    HeritageStop.review_status == ReviewStatus.approved,
                    RouteStop.is_public_location.is_(True),
                    func.ST_Intersects(RouteStop.location, envelope),
                )
                .limit(limit_per_layer)
            )
        ).all()
        for stop, route_stop in rows:
            features.append(
                _feature(
                    layer="heritage_stops",
                    feature_id=str(stop.id),
                    geometry=to_geojson(route_stop.location),
                    title=stop.title,
                    source_category="manual_curation",
                    evidence_status="verified",
                    extra={
                        "url": f"/api/v1/heritage/stops/{stop.id}",
                        "route_id": str(stop.route_id),
                        "stop_kind": route_stop.stop_kind.value,
                    },
                )
            )

    if "nature_stops" in requested:
        rows = (
            await db.execute(
                select(NatureStop, RouteStop)
                .join(RouteStop, RouteStop.id == NatureStop.route_stop_id)
                .where(
                    func.ST_Intersects(RouteStop.location, envelope),
                    NatureStop.sensitivity != SensitivityLevel.restricted,
                )
                .limit(limit_per_layer)
            )
        ).all()
        for stop, route_stop in rows:
            public_location = route_stop.location if stop.public_location else None
            features.append(
                _feature(
                    layer="nature_stops",
                    feature_id=str(stop.id),
                    geometry=to_geojson(public_location) if public_location else None,
                    title=stop.name,
                    source_category="manual_curation",
                    evidence_status="verified",
                    extra={
                        "url": f"/api/v1/nature/stops/{stop.id}",
                        "habitat": stop.habitat,
                        "public_area_label": stop.public_area_label,
                    },
                )
            )

    if "viewpoints" in requested:
        rows = (
            await db.execute(
                select(Viewpoint).where(
                    Viewpoint.status == ViewpointStatus.published,
                    func.ST_Intersects(Viewpoint.location, envelope),
                ).limit(limit_per_layer)
            )
        ).scalars().all()
        for viewpoint in rows:
            features.append(
                _feature(
                    layer="viewpoints",
                    feature_id=str(viewpoint.id),
                    geometry=to_geojson(viewpoint.location),
                    title=viewpoint.name,
                    source_category="manual_curation",
                    evidence_status=viewpoint.evidence_status,
                    extra={
                        "url": f"/api/v1/photo/viewpoints/{viewpoint.id}",
                        "subjects": viewpoint.subject_tags,
                        "safety_notes": viewpoint.safety_notes,
                    },
                )
            )

    if "curated_routes" in requested:
        rows = (
            await db.execute(
                select(Route).where(
                    Route.status == RouteStatus.published,
                    Route.deleted_at.is_(None),
                    func.ST_Intersects(Route.geometry, envelope),
                ).limit(limit_per_layer)
            )
        ).scalars().all()
        for route in rows:
            features.append(
                _feature(
                    layer="curated_routes",
                    feature_id=str(route.id),
                    geometry=to_geojson(route.geometry),
                    title=route.title,
                    source_category="manual_curation",
                    evidence_status="unverified",
                    extra={
                        "kind": route.kind.value,
                        "url": f"/api/v1/routes/{route.id}",
                        "evidence_summary": route.evidence_summary,
                        "route_version_id": str(route.route_version_id),
                    },
                )
            )

    if "public_reports" in requested:
        rows = (
            await db.execute(
                select(Report).where(
                    Report.is_public.is_(True),
                    Report.status.in_(["verified", "resolved"]),
                    Report.deleted_at.is_(None),
                    Report.public_location.is_not(None),
                    func.ST_Intersects(Report.public_location, envelope),
                ).limit(limit_per_layer)
            )
        ).scalars().all()
        for report in rows:
            features.append(
                _feature(
                    layer="public_reports",
                    feature_id=str(report.id),
                    geometry=to_geojson(report.public_location),
                    title="Public path report",
                    source_category="user_observation",
                    evidence_status=report.verification_status.value,
                    extra={
                        "description": report.description[:300],
                        "status": report.status.value,
                        "severity": report.severity,
                        "url": f"/api/v1/reports/{report.id}",
                        "note": "Approximate public location; precise location is not published.",
                    },
                )
            )

    if "nature_observations" in requested:
        rows = (
            await db.execute(
                select(NatureObservation).where(
                    NatureObservation.is_public.is_(True),
                    NatureObservation.review_status == ObservationReviewStatus.approved,
                    NatureObservation.deleted_at.is_(None),
                    NatureObservation.sensitivity != SensitivityLevel.restricted,
                    NatureObservation.approximate_location.is_not(None),
                    func.ST_Intersects(NatureObservation.approximate_location, envelope),
                ).limit(limit_per_layer)
            )
        ).scalars().all()
        for observation in rows:
            features.append(
                _feature(
                    layer="nature_observations",
                    feature_id=str(observation.id),
                    geometry=to_geojson(observation.approximate_location),
                    title="Community observation",
                    source_category="user_observation",
                    evidence_status="verified"
                    if observation.review_status == ObservationReviewStatus.approved
                    else "not_reviewed",
                    extra={
                        "public_area_label": observation.public_area_label,
                        "review_status": observation.review_status.value,
                        "precision_note": "Approximate location only.",
                    },
                )
            )

    if "social_rides" in requested:
        rows = (
            await db.execute(
                select(SocialRide).where(
                    SocialRide.status == SocialRideStatus.published,
                    SocialRide.visibility == "public_approximate",
                    SocialRide.deleted_at.is_(None),
                    func.ST_Intersects(SocialRide.meet_area, envelope),
                ).limit(limit_per_layer)
            )
        ).scalars().all()
        for ride in rows:
            features.append(
                _feature(
                    layer="social_rides",
                    feature_id=str(ride.id),
                    geometry=to_geojson(ride.meet_area),
                    title=ride.title,
                    source_category="user_observation",
                    evidence_status="not_reviewed",
                    extra={
                        "meet_area_label": ride.meet_area_label,
                        "start_time": ride.start_time.isoformat(),
                        "url": f"/api/v1/social/rides/{ride.id}",
                        "note": "Approximate meeting area only. Exact point is revealed after joining.",
                    },
                )
            )

    if "bicycle_parking" in requested:
        rows = (
            await db.execute(
                select(BikeParking)
                .where(func.ST_Intersects(BikeParking.location, envelope))
                .limit(limit_per_layer)
            )
        ).scalars().all()
        if len(rows) == limit_per_layer:
            truncated.append("bicycle_parking")
        for parking in rows:
            features.append(
                _feature(
                    layer="bicycle_parking",
                    feature_id=str(parking.id),
                    geometry=to_geojson(parking.location),
                    title=parking.name,
                    source_category=parking.source_category.value,
                    evidence_status=parking.evidence_status.value,
                    extra={
                        "description": (
                            f"{parking.parking_type or 'Bicycle'} rack · "
                            f"{parking.capacity if parking.capacity is not None else 'capacity unknown'} "
                            f"spaces · "
                            f"{'sheltered' if parking.covered else 'not sheltered' if parking.covered is False else 'shelter unknown'}"
                        ),
                        "capacity": parking.capacity,
                        "parking_type": parking.parking_type,
                        "covered": parking.covered,
                        "secure": parking.secure,
                        "source_url": parking.source_url,
                        "notes": parking.notes,
                        "note": (
                            "Mapped rack location only; capacity is the source rack count, not live "
                            "availability."
                        ),
                    },
                )
            )

    if "uav_flying_zones" in requested:
        rows = (
            await db.execute(
                select(UavFlyingZone)
                .where(
                    UavFlyingZone.version_id.in_(_active_uav_versions()),
                    _current_uav_zone_condition(),
                    func.ST_Intersects(UavFlyingZone.geom, envelope),
                )
                .order_by(UavFlyingZone.name)
                .limit(limit_per_layer)
            )
        ).scalars().all()
        if len(rows) == limit_per_layer:
            truncated.append("uav_flying_zones")
        for zone in rows:
            features.append(
                _feature(
                    layer="uav_flying_zones",
                    feature_id=str(zone.id),
                    geometry=_viewport_geojson(zone.geom, simplification_tolerance),
                    title=zone.name,
                    source_category="official_mapped",
                    evidence_status="unverified",
                    extra={
                        "zone_kind": zone.zone_kind.value,
                        "restriction_status": zone.restriction_status.value,
                        "authority": zone.authority,
                        "description": zone.description,
                        "restriction_text": zone.restriction_text,
                        "altitude_limit_ft": zone.altitude_limit_ft,
                        "source_url": zone.source_url,
                        "source_layer": zone.source_layer,
                        "effective_from": zone.effective_from.isoformat()
                        if zone.effective_from
                        else None,
                        "effective_to": zone.effective_to.isoformat() if zone.effective_to else None,
                        "retrieved_at": zone.retrieved_at.isoformat(),
                        "label_lat": zone.label_lat,
                        "label_lng": zone.label_lng,
                        "url": f"/api/v1/uav/zones/{zone.id}",
                        "note": (
                            "Official mapped snapshot. Not exhaustive, not a permit and not legal "
                            "advice; check OneMap Drone Query before flying."
                        ),
                    },
                )
            )

    return {
        "type": "FeatureCollection",
        "features": features,
        "properties": {
            "bbox": env,
            "layers": requested,
            "returned": len(features),
            "truncated_layers": truncated,
            "legend": LEGEND,
            "generated_at": datetime.now(UTC).isoformat(),
            "note": "Features retain their source category and evidence status; estimates are not official data.",
            "simplification": {
                "applies_to": [
                    "planned_paths",
                    "uav_flying_zones",
                    *[definition.map_layer for definition in NPARKS_DATASETS],
                ],
                "tolerance_degrees": round(simplification_tolerance, 8),
                "source_geometry_retained": True,
            },
        },
    }


@router.get("/geocode/search")
async def geocode_search(q: str = Query(min_length=2, max_length=200), limit: int = Query(default=8, ge=1, le=20)):
    return await search_places(q, limit=limit)


@router.get("/geocode/reverse")
async def geocode_reverse(lat: float = Query(ge=-90, le=90), lng: float = Query(ge=-180, le=180)):
    return await reverse_geocode(lat, lng)


@router.get("/weather/preview")
async def get_weather_preview(lat: float = Query(ge=-90, le=90), lng: float = Query(ge=-180, le=180)):
    return await weather_preview(lat, lng)
