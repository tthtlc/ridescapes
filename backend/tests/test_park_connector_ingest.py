"""NParks Park Connector Loop ingestion: geometry, provenance and idempotency."""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ingest.pcn import ingest_park_connectors
from app.models.network import DataSource, ParkConnectorSegment, ParkConnectorVersion


def feature(
    objectid: int,
    park: str,
    loop: str,
    coordinates: list,
    *,
    geometry_type: str = "LineString",
    length: float = 120.5,
    updated: str = "20250122140539",
) -> dict:
    return {
        "type": "Feature",
        "properties": {
            "OBJECTID": objectid,
            "PARK": park,
            "PCN_LOOP": loop,
            "MORE_INFO": "http://www.nparks.gov.sg/pcn",
            "INC_CRC": f"CRC{objectid}",
            "FMEL_UPD_D": updated,
            "SHAPE.LEN": length,
        },
        "geometry": {"type": geometry_type, "coordinates": coordinates},
    }


async def test_ingest_is_idempotent_and_preserves_provenance(db: AsyncSession, tmp_path: Path) -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [
            feature(
                101,
                "Yishun Park Connector",
                "Northern Explorer Loop",
                [[103.8300, 1.4300], [103.8310, 1.4310]],
            ),
            feature(
                102,
                "Khatib Bongsu Park Connector",
                "Northern Explorer Loop",
                [
                    [[103.8400, 1.4400], [103.8410, 1.4410]],
                    [[103.8420, 1.4420], [103.8430, 1.4430]],
                ],
                geometry_type="MultiLineString",
                length=240.0,
            ),
        ],
    }
    dataset = tmp_path / "pcn.geojson"
    dataset.write_text(json.dumps(payload))

    first = await ingest_park_connectors(db, file_path=str(dataset), version_label="NPARKS-TEST")
    await db.commit()
    assert first.records_total == 2
    assert first.records_created == 3
    assert first.records_failed == 0
    assert first.status == "succeeded"
    assert first.version_label == "NPARKS-TEST"

    source = (
        await db.execute(select(DataSource).where(DataSource.slug == "nparks_park_connector_loop"))
    ).scalar_one()
    assert source.is_official is True
    assert source.publisher == "National Parks Board"
    assert source.dataset_id == "d_a69ef89737379f231d2ae93fd1c5707f"

    version = (
        await db.execute(select(ParkConnectorVersion).where(ParkConnectorVersion.version_label == "NPARKS-TEST"))
    ).scalar_one()
    assert version.status == "active"
    assert version.feature_count == 3
    assert version.data_source_id == source.id

    rows = (
        await db.execute(select(ParkConnectorSegment).order_by(ParkConnectorSegment.source_objectid))
    ).scalars().all()
    assert [row.source_objectid for row in rows] == ["101", "102-part1", "102-part2"]
    assert rows[0].park_name == "Yishun Park Connector"
    assert rows[0].pcn_loop == "Northern Explorer Loop"
    assert rows[0].more_info == "http://www.nparks.gov.sg/pcn"
    assert rows[0].length_m == 120.5
    assert rows[0].source_updated_at is not None and rows[0].source_updated_at.year == 2025
    assert rows[0].source_attributes["OBJECTID"] == 101
    assert rows[0].source_geometry is not None
    assert rows[0].derived_geometry is not None
    # A MultiLineString's SHAPE.LEN covers the whole feature, so exploded rows
    # must use their own geometry length rather than the feature total.
    assert rows[1].length_m is not None and 100 < rows[1].length_m < 240
    assert rows[2].length_m is not None and 100 < rows[2].length_m < 240

    second = await ingest_park_connectors(db, file_path=str(dataset), version_label="NPARKS-TEST")
    await db.commit()
    assert second.records_created == 0
    assert second.records_updated == 3
    assert any("already imported" in warning for warning in second.warnings)
    count = (await db.execute(select(func.count()).select_from(ParkConnectorSegment))).scalar_one()
    assert count == 3


async def test_invalid_geometry_is_reported_without_writing(db: AsyncSession, tmp_path: Path) -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [
            feature(201, "Point Feature", "Southern Ridges Loop", [103.8, 1.3], geometry_type="Point"),
            feature(
                202,
                "Short Feature",
                "Southern Ridges Loop",
                [[103.8100, 1.3100]],
            ),
        ],
    }
    dataset = tmp_path / "pcn-invalid.geojson"
    dataset.write_text(json.dumps(payload))

    result = await ingest_park_connectors(
        db, file_path=str(dataset), version_label="NPARKS-BAD", dry_run=True
    )
    assert result.records_total == 2
    assert result.records_failed == 2
    assert result.records_created == 0
    assert result.status == "validation_failed"
    assert len(result.validation_errors) == 2
