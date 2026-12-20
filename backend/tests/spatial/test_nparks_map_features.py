"""NParks reference layers in the viewport API and dedicated NParks API."""

from __future__ import annotations

import json
from pathlib import Path

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.ingest.nparks_reference import ingest_nparks_dataset
from app.models.enums import NparksDatasetKind


def _feature(properties: dict, geometry: dict) -> dict:
    return {"type": "Feature", "properties": properties, "geometry": geometry}


async def _ingest_reference_data(db: AsyncSession, tmp_path: Path) -> None:
    parks = {
        "type": "FeatureCollection",
        "features": [
            _feature(
                {
                    "OBJECTID_1": 9001,
                    "L_CODE": "NP510",
                    "NAME": "Test Park",
                    "N_RESERVE": 0,
                    "FMEL_UPD_D": "20260115000106",
                },
                {
                    "type": "Polygon",
                    "coordinates": [[
                        [103.800, 1.300],
                        [103.802, 1.300],
                        [103.802, 1.302],
                        [103.800, 1.302],
                        [103.800, 1.300],
                    ]],
                },
            )
        ],
    }
    tracks = {
        "type": "FeatureCollection",
        "features": [
            _feature(
                {
                    "OBJECTID": 9101,
                    "PARK": "Test Park",
                    "TYPE": "Footpath",
                    "PATH_WIDTH": "2.5-3",
                    "ALLOW_WALKING": "Y",
                    "ALLOW_CYCLING": "Y",
                    "ALLOW_WHEELING": "N",
                    "ALLOW_PMD": "N",
                    "FMEL_UPD_D": "20250827103208",
                },
                {
                    "type": "LineString",
                    "coordinates": [[103.8005, 1.3005], [103.8015, 1.3015]],
                },
            ),
            _feature(
                {
                    "OBJECTID": 9102,
                    "PARK": "Test Park",
                    "TYPE": "Footpath",
                    "ALLOW_WALKING": "Y",
                    "ALLOW_CYCLING": "N",
                    "ALLOW_PMD": "N",
                    "FMEL_UPD_D": "20250827103208",
                },
                {
                    "type": "LineString",
                    "coordinates": [[103.8006, 1.3006], [103.8016, 1.3016]],
                },
            ),
        ],
    }
    trees = {
        "type": "FeatureCollection",
        "features": [
            _feature(
                {
                    "OBJECTID": 9201,
                    "NAME": "Test Heritage Tree",
                    "DESCRIPTION": "Large specimen.",
                    "HT": "HT 2001-1",
                    "HYPERLINK": "https://heritagetrees.nparks.gov.sg/ht-2001-1/",
                    "FMEL_UPD_D": "20250818152419",
                },
                {"type": "Point", "coordinates": [103.8010, 1.3010]},
            )
        ],
    }
    for kind, payload, label in (
        (NparksDatasetKind.parks_and_nature_reserves, parks, "NPARKS-PARKS-TEST"),
        (NparksDatasetKind.nparks_tracks, tracks, "NPARKS-TRACKS-TEST"),
        (NparksDatasetKind.heritage_trees, trees, "NPARKS-TREES-TEST"),
    ):
        path = tmp_path / f"{kind.value}.geojson"
        path.write_text(json.dumps(payload))
        await ingest_nparks_dataset(db, kind, file_path=str(path), version_label=label)
    await db.commit()


async def test_map_features_and_counts_for_nparks_layers(
    client: AsyncClient, db: AsyncSession, tmp_path: Path
) -> None:
    await _ingest_reference_data(db, tmp_path)
    response = await client.get(
        "/api/v1/map/features",
        params={
            "bbox": "103.799,1.299,103.803,1.303",
            "layers": "nparks_parks,nparks_tracks,nparks_heritage_trees",
        },
    )
    assert response.status_code == 200, response.text
    features = response.json()["features"]
    by_layer = {
        layer: [item for item in features if item["properties"]["layer"] == layer]
        for layer in ("nparks_parks", "nparks_tracks", "nparks_heritage_trees")
    }
    assert len(by_layer["nparks_parks"]) == 1
    assert len(by_layer["nparks_tracks"]) == 2
    assert len(by_layer["nparks_heritage_trees"]) == 1
    park = by_layer["nparks_parks"][0]
    assert park["geometry"]["type"] == "Polygon"
    assert park["properties"]["source_category"] == "official_mapped"
    assert park["properties"]["dataset_version"] == "NPARKS-PARKS-TEST"
    assert "not a legal survey" in park["properties"]["note"]
    assert {item["geometry"]["type"] for item in by_layer["nparks_tracks"]} == {"LineString"}
    assert {item["properties"]["allow_cycling"] for item in by_layer["nparks_tracks"]} == {
        True,
        False,
    }
    assert all(
        item["properties"]["park_name"] == "Test Park" for item in by_layer["nparks_tracks"]
    )
    tree = by_layer["nparks_heritage_trees"][0]
    assert tree["properties"]["feature_type"] == "HT 2001-1"

    layers = await client.get("/api/v1/map/layers")
    assert layers.status_code == 200, layers.text
    entries = {item["slug"]: item for item in layers.json()["layers"]}
    assert entries["nparks_parks"]["record_count"] == 1
    assert entries["nparks_tracks"]["record_count"] == 2
    assert entries["nparks_heritage_trees"]["record_count"] == 1
    assert entries["nparks_parks"]["available"] is True
    assert entries["nparks_parks"]["source_category"] == "official_mapped"


async def test_nparks_catalogue_and_feature_filters(
    client: AsyncClient, db: AsyncSession, tmp_path: Path
) -> None:
    await _ingest_reference_data(db, tmp_path)
    catalogue = await client.get("/api/v1/nparks/datasets")
    assert catalogue.status_code == 200, catalogue.text
    payload = catalogue.json()
    datasets = {item["kind"]: item for item in payload["datasets"]}
    assert len(datasets) == 8
    assert datasets["parks_and_nature_reserves"]["imported"] is True
    assert datasets["parks_and_nature_reserves"]["feature_count"] == 1
    assert datasets["parks_and_nature_reserves"]["active_version"]["version_label"] == "NPARKS-PARKS-TEST"
    assert datasets["coastal_marine_habitat"]["imported"] is False
    assert {item["kind"] for item in payload["handled_elsewhere"]} == {
        "park_connector_loop",
        "prohibited_drone_areas",
    }

    tracks = await client.get(
        "/api/v1/nparks/features",
        params={"dataset": "nparks_tracks", "allow_cycling": "true"},
    )
    assert tracks.status_code == 200, tracks.text
    collection = tracks.json()
    assert collection["properties"]["total"] == 1
    assert collection["features"][0]["properties"]["allow_cycling"] is True

    all_features = await client.get("/api/v1/nparks/features")
    assert all_features.status_code == 200, all_features.text
    assert all_features.json()["properties"]["total"] == 4

    feature_id = collection["features"][0]["id"]
    detail = await client.get(f"/api/v1/nparks/features/{feature_id}")
    assert detail.status_code == 200, detail.text
    properties = detail.json()["properties"]
    assert properties["source_attributes"]["OBJECTID"] == 9101
    assert properties["source_attributes"]["ALLOW_CYCLING"] == "Y"

    missing = await client.get("/api/v1/nparks/features/00000000-0000-0000-0000-000000000000")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "nparks_feature_not_found"

    not_imported = await client.get(
        "/api/v1/nparks/features", params={"dataset": "coastal_marine_habitat"}
    )
    assert not_imported.status_code == 404
    assert not_imported.json()["error"]["code"] == "nparks_dataset_not_imported"
