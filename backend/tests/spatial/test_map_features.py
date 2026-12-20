"""PostGIS-backed viewport queries and layer provenance."""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import EvidenceCategory, EvidenceStatus
from app.models.network import BikeParking
from app.services.geo import wkt_point
from tests.factories import make_network


async def test_viewport_features_filter_by_bbox_and_keep_sources_separate(
    client: AsyncClient, db: AsyncSession
) -> None:
    await make_network(db)
    bbox = "103.7995,1.2995,103.8065,1.3005"
    response = await client.get(
        "/api/v1/map/features",
        params={
            "bbox": bbox,
            "layers": "cycling_paths,lamp_posts,planned_paths",
            "limit_per_layer": 500,
        },
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    features = payload["features"]
    layers = [feature["properties"]["layer"] for feature in features]
    assert layers.count("cycling_paths") == 3
    assert layers.count("lamp_posts") == 2
    assert layers.count("planned_paths") == 1

    path = next(feature for feature in features if feature["properties"]["layer"] == "cycling_paths")
    assert path["properties"]["source_category"] == "official_mapped"
    assert path["properties"]["agency_maint"] == "Land Transport Authority"

    lamp = next(feature for feature in features if feature["properties"]["layer"] == "lamp_posts")
    assert lamp["properties"]["source_variant"] == "lta"
    assert lamp["properties"]["proximity_only"] is True
    assert "not proof" in lamp["properties"]["note"]

    planned = next(feature for feature in features if feature["properties"]["layer"] == "planned_paths")
    assert planned["properties"]["source_category"] == "planning_information"
    assert planned["properties"]["status_text"] == "Under Construction"
    assert payload["properties"]["simplification"]["source_geometry_retained"] is True


async def test_features_outside_bbox_are_excluded(client: AsyncClient, db: AsyncSession) -> None:
    await make_network(db)
    response = await client.get(
        "/api/v1/map/features",
        params={"bbox": "104.0,1.40,104.1,1.45", "layers": "cycling_paths,lamp_posts"},
    )
    assert response.status_code == 200
    assert response.json()["features"] == []


async def test_unknown_layer_and_invalid_bbox_are_rejected(client: AsyncClient) -> None:
    unknown = await client.get(
        "/api/v1/map/features",
        params={"bbox": "103.8,1.3,103.9,1.4", "layers": "cycling_paths,not_a_layer"},
    )
    assert unknown.status_code == 422
    assert unknown.json()["error"]["code"] == "unknown_layer"

    invalid = await client.get(
        "/api/v1/map/features",
        params={"bbox": "103.9,1.4,103.8,1.3", "layers": "cycling_paths"},
    )
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "invalid_bbox"


async def test_per_layer_limit_reports_truncation(client: AsyncClient, db: AsyncSession) -> None:
    await make_network(db)
    response = await client.get(
        "/api/v1/map/features",
        params={
            "bbox": "103.7995,1.2995,103.8065,1.3005",
            "layers": "cycling_paths,lamp_posts",
            "limit_per_layer": 1,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["properties"]["truncated_layers"] == ["cycling_paths", "lamp_posts"]
    assert len(body["features"]) == 2


async def test_bicycle_parking_layer_returns_capacity_and_shelter(
    client: AsyncClient, db: AsyncSession
) -> None:
    db.add(
        BikeParking(
            name="Test bicycle parking — single rack, 24 spaces",
            location=wkt_point(1.3002, 103.8040),
            capacity=24,
            parking_type="single",
            covered=True,
            source_category=EvidenceCategory.official_mapped,
            evidence_status=EvidenceStatus.unverified,
            source_url="https://data.gov.sg/datasets/d_937424cca6d1617288a82a7aeb89f76d/view",
            notes="Mapped rack location only; not field verified.",
        )
    )
    await db.commit()

    response = await client.get(
        "/api/v1/map/features",
        params={
            "bbox": "103.8035,1.2997,103.8045,1.3007",
            "layers": "bicycle_parking",
        },
    )
    assert response.status_code == 200, response.text
    features = response.json()["features"]
    assert len(features) == 1
    properties = features[0]["properties"]
    assert properties["layer"] == "bicycle_parking"
    assert properties["source_category"] == "official_mapped"
    assert properties["evidence_status"] == "unverified"
    assert properties["capacity"] == 24
    assert properties["covered"] is True
    assert properties["parking_type"] == "single"
    assert "sheltered" in properties["description"]
    assert "not live availability" in properties["note"]

    layers = await client.get("/api/v1/map/layers")
    assert layers.status_code == 200
    entry = next(item for item in layers.json()["layers"] if item["slug"] == "bicycle_parking")
    assert entry["record_count"] == 1
    assert entry["available"] is True
    assert entry["source_category"] == "official_mapped"


async def test_map_config_states_attribution_and_location_policy(client: AsyncClient) -> None:
    response = await client.get("/api/v1/map/config")
    assert response.status_code == 200
    config = response.json()
    assert config["tile_provider"]["url_template"]
    assert any("Land Transport Authority" in item for item in config["attribution"])
    assert config["location_policy"]["browser_coarse_default"] is True
    assert config["location_policy"]["continuous_browser_tracking"] is False
