"""UAV-zone ingestion: normalization, geometry repair, provenance and idempotency."""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ingest.uav_zones import ingest_uav_zones, parse_uav_zone_feature
from app.models.network import DataSource
from app.models.uav import UavFlyingZone, UavZoneVersion


def feature(
    *,
    source: str = "caas_uav_zone_layers",
    record_id: str = "caas-1",
    name: str = "Test flying area",
    zone_kind: str = "open_uafa",
    restriction_status: str = "recommended",
    geometry: dict | None = None,
) -> dict:
    return {
        "type": "Feature",
        "geometry": geometry
        or {
            "type": "Point",
            "coordinates": [103.778615, 1.305652],
        },
        "properties": {
            "source_slug": source,
            "source_record_id": record_id,
            "name": name,
            "zone_kind": zone_kind,
            "restriction_status": restriction_status,
            "authority": "Civil Aviation Authority of Singapore",
            "description": "Test zone.",
            "restriction_text": "Test restriction.",
            "altitude_limit_ft": 200,
            "source_url": "https://example.invalid/zone",
            "source_layer": "test",
            "effective_from": None,
            "effective_to": None,
            "source_updated_at": "2026-11-27T00:00:00+00:00",
            "label_lat": 1.305652,
            "label_lng": 103.778615,
            "notes": "Test note.",
            "source_attributes": {"source": True},
        },
    }


def test_parse_point_and_repair_invalid_polygon() -> None:
    parsed, error = parse_uav_zone_feature(feature(), 0)
    assert error is None
    assert parsed is not None
    assert parsed["source_slug"] == "caas_uav_zone_layers"
    assert parsed["zone_kind"] == "open_uafa"
    assert parsed["restriction_status"] == "recommended"
    assert parsed["display_geometry"].geom_type == "Point"

    # A self-intersecting bow-tie is retained as the source geometry and
    # repaired into a valid display geometry.
    bowtie = {
        "type": "Polygon",
        "coordinates": [
            [
                [103.7780, 1.3050],
                [103.7790, 1.3060],
                [103.7780, 1.3060],
                [103.7790, 1.3050],
                [103.7780, 1.3050],
            ]
        ],
    }
    parsed, error = parse_uav_zone_feature(
        feature(record_id="caas-2", geometry=bowtie), 1
    )
    assert error is None
    assert parsed is not None
    assert not parsed["source_geometry"].is_valid
    assert parsed["display_geometry"].is_valid
    assert parsed["display_geometry"].geom_type in {"Polygon", "MultiPolygon"}


def test_parse_rejects_unknown_kind_and_out_of_bounds() -> None:
    parsed, error = parse_uav_zone_feature(feature(zone_kind="wild-west"), 0)
    assert parsed is None
    assert "unknown zone_kind" in error

    parsed, error = parse_uav_zone_feature(
        feature(
            geometry={"type": "Point", "coordinates": [0.1, 51.5]},
        ),
        1,
    )
    assert parsed is None
    assert "outside the Singapore mapping bounds" in error


async def test_ingest_groups_sources_and_is_idempotent(
    db: AsyncSession, tmp_path: Path
) -> None:
    nparks = feature(
        source="nparks_uav_prohibited",
        record_id="nparks-1",
        name="Test Nature Park",
        zone_kind="nparks_prohibited",
        restriction_status="prohibited",
        geometry={
            "type": "Polygon",
            "coordinates": [
                [
                    [103.7900, 1.3500],
                    [103.7910, 1.3500],
                    [103.7910, 1.3510],
                    [103.7900, 1.3510],
                    [103.7900, 1.3500],
                ]
            ],
        },
    )
    payload = {"type": "FeatureCollection", "features": [feature(), nparks]}
    dataset = tmp_path / "uav.geojson"
    dataset.write_text(json.dumps(payload))

    first = await ingest_uav_zones(
        db, file_path=str(dataset), version_label="UAV-TEST"
    )
    await db.commit()
    assert first.records_total == 2
    assert first.records_created == 2
    assert first.records_failed == 0
    assert first.status == "succeeded"

    sources = (
        await db.execute(select(DataSource).where(DataSource.slug.like("%uav%")))
    ).scalars().all()
    assert {source.slug for source in sources} == {
        "caas_uav_zone_layers",
        "nparks_uav_prohibited",
    }
    assert all(source.is_official for source in sources)
    nparks_source = next(source for source in sources if source.slug == "nparks_uav_prohibited")
    assert nparks_source.dataset_id == "d_15457a8f67905fb6ed890fca2ebac5f7"

    versions = (await db.execute(select(UavZoneVersion))).scalars().all()
    assert len(versions) == 2
    assert all(version.status == "active" for version in versions)
    assert {version.version_label for version in versions} == {"UAV-TEST"}

    zones = (
        await db.execute(select(UavFlyingZone).order_by(UavFlyingZone.name))
    ).scalars().all()
    assert [zone.source_record_id for zone in zones] == ["caas-1", "nparks-1"]
    assert zones[0].source_geometry is not None
    assert zones[0].geom is not None
    assert zones[0].source_attributes == {"source": True}
    assert zones[0].label_lat == 1.305652

    second = await ingest_uav_zones(
        db, file_path=str(dataset), version_label="UAV-TEST"
    )
    await db.commit()
    assert second.records_created == 0
    assert second.records_updated == 2
    assert (
        await db.execute(select(func.count(UavFlyingZone.id)))
    ).scalar_one() == 2
    assert (
        await db.execute(select(func.count(UavZoneVersion.id)))
    ).scalar_one() == 2


async def test_failed_feature_keeps_snapshot_inactive(
    db: AsyncSession, tmp_path: Path
) -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [
            feature(),
            feature(record_id="bad", zone_kind="not-a-kind"),
        ],
    }
    dataset = tmp_path / "uav-bad.geojson"
    dataset.write_text(json.dumps(payload))

    summary = await ingest_uav_zones(
        db, file_path=str(dataset), version_label="UAV-PARTIAL"
    )
    await db.commit()
    assert summary.records_failed == 1
    versions = (await db.execute(select(UavZoneVersion))).scalars().all()
    assert [version.status for version in versions] == ["partial"]
    assert summary.status == "partial"
