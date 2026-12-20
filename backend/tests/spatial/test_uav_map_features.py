"""UAV zone viewport layer, snapshot metadata and access-route serialization."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from geoalchemy2.shape import from_shape
from httpx import AsyncClient
from shapely.geometry import Polygon
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import EvidenceStatus, RouteKind, UavRestrictionStatus, UavZoneKind
from app.models.network import DataSource
from app.models.uav import UavFlyingZone, UavZoneAccessRoute, UavZoneVersion
from tests.factories import make_route


def _polygon(lng: float, lat: float, size: float = 0.002) -> Polygon:
    return Polygon(
        [
            (lng, lat),
            (lng + size, lat),
            (lng + size, lat + size),
            (lng, lat + size),
            (lng, lat),
        ]
    )


async def _zone_setup(db: AsyncSession) -> dict:
    source = DataSource(
        slug="caas_uav_zone_layers",
        name="CAAS UAV layers",
        publisher="Civil Aviation Authority of Singapore",
        source_url="https://www.onemap.gov.sg/droneQuery",
        license="Test",
        attribution="OneMap test attribution.",
        is_official=True,
        metadata_json={},
    )
    db.add(source)
    await db.flush()
    version = UavZoneVersion(
        data_source_id=source.id,
        version_label="UAV-TEST",
        retrieved_at=datetime.now(UTC),
        checksum="checksum",
        feature_count=2,
        status="active",
        provenance={"test": True},
    )
    db.add(version)
    await db.flush()
    open_zone = UavFlyingZone(
        version_id=version.id,
        source_record_id="caas-open-1",
        name="Test Open UAFA",
        zone_kind=UavZoneKind.open_uafa,
        restriction_status=UavRestrictionStatus.recommended,
        authority="Civil Aviation Authority of Singapore",
        description="Designated test area.",
        restriction_text="Up to 200 ft AMSL.",
        altitude_limit_ft=200,
        source_url="https://example.invalid/uafa",
        source_layer="caas_uafa_open_areas",
        label_lat=1.3055,
        label_lng=103.7785,
        notes="Test note.",
        is_official=True,
        source_attributes={"test": True},
        source_geometry=from_shape(_polygon(103.778, 1.305), srid=4326),
        geom=from_shape(_polygon(103.778, 1.305), srid=4326),
        retrieved_at=datetime.now(UTC),
    )
    expired = UavFlyingZone(
        version_id=version.id,
        source_record_id="caas-tra-1",
        name="Expired test TRA",
        zone_kind=UavZoneKind.temporary_restricted_area,
        restriction_status=UavRestrictionStatus.permit_required,
        authority="Civil Aviation Authority of Singapore",
        description="Expired test restriction.",
        restriction_text="Permit required.",
        source_url="https://example.invalid/tra",
        effective_from=datetime(2026, 10, 8, tzinfo=UTC),
        effective_to=datetime(2026, 10, 12, tzinfo=UTC),
        label_lat=1.3055,
        label_lng=103.7785,
        is_official=True,
        source_attributes={},
        source_geometry=from_shape(_polygon(103.778, 1.305), srid=4326),
        geom=from_shape(_polygon(103.778, 1.305), srid=4326),
        retrieved_at=datetime.now(UTC),
    )
    db.add_all([open_zone, expired])
    await db.flush()
    route = await make_route(
        db,
        kind=RouteKind.general,
        title="Test landmark to UAFA",
        slug="uav-access-test",
        coords=[[103.7779, 1.3116], [103.7783, 1.3080], [103.7785, 1.3055]],
    )
    access = UavZoneAccessRoute(
        zone_id=open_zone.id,
        route_id=route.id,
        landmark_name="Test MRT",
        landmark_kind="mrt_station",
        landmark_lat=1.3116,
        landmark_lng=103.7779,
        landmark_source_url="https://www.openstreetmap.org/",
        access_mode="bicycle",
        distance_m=700.0,
        duration_min_low=4,
        duration_min_high=6,
        generator="brouter_osm",
        generated_at=datetime.now(UTC),
        evidence_status=EvidenceStatus.unverified,
        notes="Test access route.",
    )
    db.add(access)
    await db.commit()
    return {"source": source, "version": version, "zone": open_zone, "route": route}


async def test_uav_map_layer_filters_expired_zones(
    client: AsyncClient, db: AsyncSession
) -> None:
    await _zone_setup(db)
    response = await client.get(
        "/api/v1/map/features",
        params={
            "bbox": "103.777,1.304,103.780,1.307",
            "layers": "uav_flying_zones",
        },
    )
    assert response.status_code == 200, response.text
    features = response.json()["features"]
    assert len(features) == 1
    properties = features[0]["properties"]
    assert properties["layer"] == "uav_flying_zones"
    assert properties["source_category"] == "official_mapped"
    assert properties["zone_kind"] == "open_uafa"
    assert properties["restriction_status"] == "recommended"
    assert properties["authority"] == "Civil Aviation Authority of Singapore"
    assert properties["altitude_limit_ft"] == 200
    assert "OneMap" in properties["note"]

    layers = await client.get("/api/v1/map/layers")
    entry = next(
        item for item in layers.json()["layers"] if item["slug"] == "uav_flying_zones"
    )
    assert entry["record_count"] == 1
    assert entry["available"] is True
    assert entry["source_category"] == "official_mapped"


async def test_uav_zone_api_includes_access_route(
    client: AsyncClient, db: AsyncSession
) -> None:
    setup = await _zone_setup(db)
    response = await client.get("/api/v1/uav/zones")
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total"] == 1
    assert payload["counts_by_status"] == {"recommended": 1}
    assert payload["snapshot"]["sources"][0]["publisher"] == "Civil Aviation Authority of Singapore"
    assert "OneMap" in payload["snapshot"]["disclaimer"]

    item = payload["items"][0]
    assert item["name"] == "Test Open UAFA"
    assert item["label"] == {"lat": 1.3055, "lng": 103.7785}
    assert len(item["access_routes"]) == 1
    access = item["access_routes"][0]
    assert access["landmark"]["name"] == "Test MRT"
    assert access["route_slug"] == "uav-access-test"
    assert access["distance_m"] == 700.0
    assert access["generator"] == "brouter_osm"
    assert access["geometry"]["type"] == "LineString"

    detail = await client.get(f"/api/v1/uav/zones/{setup['zone'].id}")
    assert detail.status_code == 200, detail.text
    assert detail.json()["geometry"]["type"] == "Polygon"
    assert detail.json()["access_routes"][0]["route_id"] == str(setup["route"].id)

    missing = await client.get(f"/api/v1/uav/zones/{uuid.uuid4()}")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "uav_zone_not_found"


async def test_expired_zone_can_be_requested_explicitly(
    client: AsyncClient, db: AsyncSession
) -> None:
    await _zone_setup(db)
    response = await client.get("/api/v1/uav/zones", params={"include_expired": "true"})
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total"] == 2
    assert payload["counts_by_status"] == {"permit_required": 1, "recommended": 1}
