"""NParks reference ingestion: geometry handling, provenance and idempotency."""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ingest.nparks_reference import ingest_nparks_dataset
from app.models.enums import NparksDatasetKind
from app.models.network import DataSource
from app.models.nparks import NparksReferenceFeature, NparksReferenceVersion


def _feature(properties: dict, geometry: dict) -> dict:
    return {"type": "Feature", "properties": properties, "geometry": geometry}


def _square(lng: float, lat: float, size: float = 0.001) -> list[list[list[float]]]:
    return [[
        [lng, lat],
        [lng + size, lat],
        [lng + size, lat + size],
        [lng, lat + size],
        [lng, lat],
    ]]


async def test_parks_polygons_preserve_source_and_display_geometry(
    db: AsyncSession, tmp_path: Path
) -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [
            _feature(
                {
                    "OBJECTID_1": 501,
                    "L_CODE": "NR01",
                    "NAME": "Bukit Timah Nature Reserve",
                    "N_RESERVE": 1,
                    "FMEL_UPD_D": "20260115000106",
                },
                {"type": "Polygon", "coordinates": _square(103.77, 1.35)},
            ),
            _feature(
                {
                    "OBJECTID_1": 502,
                    "L_CODE": "NP510",
                    "NAME": "Tai Keng Gardens PG",
                    "N_RESERVE": 0,
                    "FMEL_UPD_D": "20260115000106",
                },
                {
                    "type": "MultiPolygon",
                    "coordinates": [
                        _square(103.88, 1.34),
                        _square(103.89, 1.35),
                    ],
                },
            ),
        ],
    }
    dataset = tmp_path / "parks.geojson"
    dataset.write_text(json.dumps(payload))

    summary = await ingest_nparks_dataset(
        db,
        NparksDatasetKind.parks_and_nature_reserves,
        file_path=str(dataset),
        version_label="NPARKS-PARKS-TEST",
    )
    await db.commit()
    assert summary.records_total == 2
    assert summary.records_created == 2
    assert summary.records_failed == 0
    assert summary.status == "succeeded"

    source = (
        await db.execute(
            select(DataSource).where(DataSource.slug == "nparks_parks_nature_reserves")
        )
    ).scalar_one()
    assert source.publisher == "National Parks Board"
    assert source.dataset_id == "d_77d7ec97be83d44f61b85454f844382f"
    assert source.is_official is True

    version = (
        await db.execute(
            select(NparksReferenceVersion).where(
                NparksReferenceVersion.version_label == "NPARKS-PARKS-TEST"
            )
        )
    ).scalar_one()
    assert version.status == "active"
    assert version.feature_count == 2
    assert version.dataset_kind is NparksDatasetKind.parks_and_nature_reserves

    rows = (
        await db.execute(
            select(NparksReferenceFeature).order_by(NparksReferenceFeature.source_record_id)
        )
    ).scalars().all()
    assert [row.source_record_id for row in rows] == ["501", "502"]
    assert rows[0].name == "Bukit Timah Nature Reserve"
    assert rows[0].is_nature_reserve is True
    assert rows[0].feature_type == "NR01"
    assert rows[0].source_attributes["N_RESERVE"] == 1
    assert rows[0].source_geometry is not None
    assert rows[0].geom is not None
    assert rows[1].is_nature_reserve is False
    assert rows[1].geometry_type == "MultiPolygon"

    second = await ingest_nparks_dataset(
        db,
        NparksDatasetKind.parks_and_nature_reserves,
        file_path=str(dataset),
        version_label="NPARKS-PARKS-TEST",
    )
    await db.commit()
    assert second.records_created == 0
    assert second.records_updated == 2
    assert any("already imported" in warning for warning in second.warnings)
    count = (
        await db.execute(select(func.count()).select_from(NparksReferenceFeature))
    ).scalar_one()
    assert count == 2


async def test_tracks_explode_multiline_and_normalize_access_flags(
    db: AsyncSession, tmp_path: Path
) -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [
            _feature(
                {
                    "OBJECTID": 43,
                    "PARK": "PUNGGOL WATERWAY PK",
                    "TYPE": "Footpath",
                    "PARK_TYPE": "Park",
                    "PATH_WIDTH": "<2.5",
                    "ALLOW_WALKING": "Y",
                    "ALLOW_CYCLING": "Y",
                    "ALLOW_WHEELING": "Y",
                    "ALLOW_PMD": "N",
                    "FMEL_UPD_D": "20250827103208",
                },
                {
                    "type": "LineString",
                    "coordinates": [[103.907, 1.410], [103.9071, 1.4101]],
                },
            ),
            _feature(
                {
                    "OBJECTID": 44,
                    "PARK": "EAST COAST PARK",
                    "TYPE": "Park Connector",
                    "ALLOW_WALKING": "Y",
                    "ALLOW_CYCLING": "N",
                    "ALLOW_PMD": "N",
                    "FMEL_UPD_D": "20250827103208",
                },
                {
                    "type": "MultiLineString",
                    "coordinates": [
                        [[103.93, 1.30], [103.931, 1.301]],
                        [[103.932, 1.302], [103.933, 1.303]],
                    ],
                },
            ),
        ],
    }
    dataset = tmp_path / "tracks.geojson"
    dataset.write_text(json.dumps(payload))

    summary = await ingest_nparks_dataset(
        db,
        NparksDatasetKind.nparks_tracks,
        file_path=str(dataset),
        version_label="NPARKS-TRACKS-TEST",
    )
    await db.commit()
    assert summary.records_total == 2
    assert summary.records_created == 3
    assert summary.records_failed == 0

    rows = (
        await db.execute(
            select(NparksReferenceFeature).order_by(NparksReferenceFeature.source_record_id)
        )
    ).scalars().all()
    assert [row.source_record_id for row in rows] == ["43", "44-part1", "44-part2"]
    assert rows[0].park_name == "PUNGGOL WATERWAY PK"
    assert rows[0].feature_type == "Footpath"
    assert rows[0].allow_walking is True
    assert rows[0].allow_cycling is True
    assert rows[0].allow_wheeling is True
    assert rows[0].allow_pmd is False
    assert rows[1].allow_cycling is False
    assert rows[1].allow_wheeling is None
    assert rows[1].geometry_type == "LineString"


async def test_points_keep_tree_metadata(db: AsyncSession, tmp_path: Path) -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [
            _feature(
                {
                    "OBJECTID": 16321,
                    "NAME": "Sonneratia alba J. Smith",
                    "DESCRIPTION": "Common Name : Mangrove Apple.",
                    "HT": "HT 2007-163",
                    "HYPERLINK": "https://heritagetrees.nparks.gov.sg/ht-2007-163/",
                    "FMEL_UPD_D": "20250818152419",
                },
                {"type": "Point", "coordinates": [103.9885257, 1.4073401]},
            )
        ],
    }
    dataset = tmp_path / "trees.geojson"
    dataset.write_text(json.dumps(payload))

    summary = await ingest_nparks_dataset(
        db,
        NparksDatasetKind.heritage_trees,
        file_path=str(dataset),
        version_label="NPARKS-TREES-TEST",
    )
    await db.commit()
    assert summary.records_created == 1
    row = (await db.execute(select(NparksReferenceFeature))).scalar_one()
    assert row.name == "Sonneratia alba J. Smith"
    assert row.feature_type == "HT 2007-163"
    assert row.hyperlink.startswith("https://heritagetrees.nparks.gov.sg/")
    assert row.label_lat is not None and row.label_lng is not None


async def test_invalid_features_are_reported_without_writing(
    db: AsyncSession, tmp_path: Path
) -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [
            _feature(
                {"OBJECTID": 1, "NAME": "Outside Singapore"},
                {"type": "Point", "coordinates": [101.0, 1.3]},
            ),
            _feature(
                {"OBJECTID": 2, "NAME": "One-coordinate line"},
                {"type": "LineString", "coordinates": [[103.8, 1.3]]},
            ),
            _feature(
                {"OBJECTID": 3, "NAME": "Unsupported"},
                {"type": "GeometryCollection", "geometries": []},
            ),
        ],
    }
    dataset = tmp_path / "bad.geojson"
    dataset.write_text(json.dumps(payload))

    result = await ingest_nparks_dataset(
        db,
        NparksDatasetKind.nature_playgardens,
        file_path=str(dataset),
        version_label="NPARKS-BAD",
        dry_run=True,
    )
    assert result.records_total == 3
    assert result.records_failed == 3
    assert result.records_created == 0
    assert result.status == "validation_failed"
    assert len(result.validation_errors) == 3
