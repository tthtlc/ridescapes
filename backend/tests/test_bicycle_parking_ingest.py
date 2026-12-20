"""LTA bicycle-rack ingestion: HTML attributes, validation, provenance and idempotency."""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ingest.bicycle_parking import (
    ingest_bicycle_parking,
    parse_bicycle_parking_feature,
    parse_rack_attributes,
)
from app.models.network import BikeParking, DataSource


def feature(
    name: str,
    crc: str,
    *,
    lat: float = 1.3002,
    lng: float = 103.8040,
    shelter: str = "Yes",
    rack_type: str = "Single",
    count: str = "12",
    updated: str = "20190703162213",
    geometry_type: str = "Point",
) -> dict:
    description = (
        "<center><table><tr><th colspan='2'><em>Attributes</em></th></tr>"
        f"<tr><th>SHLTR_IND</th><td>{shelter}</td></tr>"
        f"<tr><th>TYP_CD</th><td>{rack_type}</td></tr>"
        f"<tr><th>RACK_CNT</th><td>{count}</td></tr>"
        f"<tr><th>INC_CRC</th><td>{crc}</td></tr>"
        f"<tr><th>FMEL_UPD_D</th><td>{updated}</td></tr>"
        "</table></center>"
    )
    return {
        "type": "Feature",
        "properties": {"Name": name, "Description": description},
        "geometry": {"type": geometry_type, "coordinates": [lng, lat, 0.0]},
    }


def test_parse_rack_attributes_and_feature() -> None:
    source = feature("kml_1", "D8226E0F2CFF6074")
    attributes = parse_rack_attributes(source["properties"]["Description"])
    assert attributes["SHLTR_IND"] == "Yes"
    assert attributes["TYP_CD"] == "Single"
    assert attributes["RACK_CNT"] == "12"

    parsed, error = parse_bicycle_parking_feature(source, 0)
    assert error is None
    assert parsed is not None
    assert parsed["capacity"] == 12
    assert parsed["parking_type"] == "single"
    assert parsed["covered"] is True
    assert parsed["source_record_id"] == "D8226E0F2CFF6074"
    assert parsed["source_updated_at"].year == 2019
    assert "single rack" in parsed["name"]
    assert "12 spaces" in parsed["name"]
    assert "not live availability" in parsed["notes"]
    assert parsed["source_attributes"]["Name"] == "kml_1"


def test_blank_and_invalid_source_values_become_unknown_or_rejected() -> None:
    parsed, error = parse_bicycle_parking_feature(
        feature("kml_2", "CRC2", shelter="", count="many"), 1
    )
    assert error is None
    assert parsed is not None
    assert parsed["covered"] is None
    assert parsed["capacity"] is None

    parsed, error = parse_bicycle_parking_feature(
        feature("kml_3", "CRC3", geometry_type="LineString"), 2
    )
    assert parsed is None
    assert "non-point" in error


async def test_ingest_is_idempotent_and_preserves_provenance(
    db: AsyncSession, tmp_path: Path
) -> None:
    payload = {
        "type": "FeatureCollection",
        "features": [
            feature("kml_1", "CRC1", lat=1.3002, lng=103.8040, count="12"),
            feature("kml_2", "CRC2", lat=1.3100, lng=103.8200, rack_type="Double", count="56"),
            feature("kml_bad", "CRCBAD", geometry_type="LineString"),
        ],
    }
    dataset = tmp_path / "racks.geojson"
    dataset.write_text(json.dumps(payload))

    first = await ingest_bicycle_parking(db, file_path=str(dataset))
    await db.commit()
    assert first.records_total == 3
    assert first.records_created == 2
    assert first.records_failed == 1
    assert first.status == "partial"
    assert first.version_label.startswith("LTA-BIKEPARK-")

    source = (
        await db.execute(select(DataSource).where(DataSource.slug == "lta_bicycle_rack"))
    ).scalar_one()
    assert source.is_official is True
    assert source.dataset_id == "d_937424cca6d1617288a82a7aeb89f76d"

    rows = (
        await db.execute(select(BikeParking).order_by(BikeParking.source_record_id))
    ).scalars().all()
    assert [row.source_record_id for row in rows] == ["CRC1", "CRC2"]
    assert rows[0].capacity == 12
    assert rows[0].parking_type == "single"
    assert rows[0].covered is True
    assert rows[0].data_source_id == source.id
    assert rows[0].source_category.value == "official_mapped"
    assert rows[1].parking_type == "double"

    second = await ingest_bicycle_parking(db, file_path=str(dataset))
    await db.commit()
    assert second.records_updated == 2
    assert second.records_created == 0
    count = (
        await db.execute(select(func.count()).select_from(BikeParking))
    ).scalar_one()
    assert count == 2
