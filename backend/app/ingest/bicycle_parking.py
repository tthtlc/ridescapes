"""LTA Bicycle Rack (GEOJSON) ingestion.

Dataset: d_937424cca6d1617288a82a7aeb89f76d
Source: https://data.gov.sg/datasets/d_937424cca6d1617288a82a7aeb89f76d/view

The source GeoJSON stores its attributes inside an HTML ``Description`` field
(``SHLTR_IND``, ``TYP_CD``, ``RACK_CNT``, ``INC_CRC``, ``FMEL_UPD_D``). The
raw properties are retained and the derived fields are stored beside them.
Capacity is the source rack count, not live availability.
"""

from __future__ import annotations

import html
import re
import uuid
from datetime import UTC, datetime
from typing import Any

from geoalchemy2.shape import from_shape
from shapely.geometry import Point
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ingest.base import (
    DatasetValidationError,
    ImportSummary,
    checksum_bytes,
    create_job,
    finish_job,
    get_or_create_source,
    load_data_gov_sg,
    load_source,
    parse_geojson,
    parse_source_datetime,
    safe_json,
)
from app.models.enums import EvidenceCategory, EvidenceStatus
from app.models.network import BikeParking

DATASET_ID = "d_937424cca6d1617288a82a7aeb89f76d"
DATASET_URL = f"https://data.gov.sg/datasets/{DATASET_ID}/view"
SOURCE_SLUG = "lta_bicycle_rack"
LICENSE = "Singapore Open Data Licence (data.gov.sg)"
ATTRIBUTION = (
    "Contains information from the LTA Bicycle Rack (GEOJSON) dataset, Land Transport Authority, "
    "via data.gov.sg."
)
LIMITATIONS = (
    "Mapped bicycle-rack locations only. Capacity is the source rack count, not live availability. "
    "A mapped rack is not proof that it is present, usable, secure, covered or undamaged today. "
    "LTA and OSM bicycle-parking features are separate and not merged."
)
SINGAPORE_BOUNDS = (1.15, 1.50, 103.55, 104.15)  # lat south/north, lng west/east

_ATTRIBUTE_RE = re.compile(
    r"<th>\s*([^<]+?)\s*</th>\s*<td>\s*(.*?)\s*</td>",
    re.IGNORECASE | re.DOTALL,
)


def parse_rack_attributes(description: str | None) -> dict[str, str]:
    """Extract the source attribute table from the HTML description."""
    attributes: dict[str, str] = {}
    for key, value in _ATTRIBUTE_RE.findall(description or ""):
        cleaned = html.unescape(re.sub(r"<[^>]+>", " ", value))
        attributes[key.strip().upper()] = " ".join(cleaned.split())
    return attributes


def _optional_bool(value: str | None) -> bool | None:
    if value is None:
        return None
    normalized = value.strip().lower()
    if normalized in {"yes", "y", "true"}:
        return True
    if normalized in {"no", "n", "false"}:
        return False
    return None


def _optional_count(value: str | None) -> int | None:
    if value is None or not value.strip():
        return None
    try:
        count = int(value.strip())
    except (TypeError, ValueError):
        return None
    return count if count >= 0 else None


def parse_bicycle_parking_feature(
    feature: dict[str, Any], index: int
) -> tuple[dict[str, Any] | None, str | None]:
    """Parse one source feature into a database row, or return an error string."""
    geometry = feature.get("geometry") or {}
    if geometry.get("type") != "Point":
        return None, f"non-point geometry {geometry.get('type')!r}"
    coordinates = geometry.get("coordinates") or []
    if len(coordinates) < 2:
        return None, "point has fewer than two coordinates"
    try:
        lng, lat = float(coordinates[0]), float(coordinates[1])
    except (TypeError, ValueError):
        return None, "invalid coordinate values"
    south, north, west, east = SINGAPORE_BOUNDS
    if not (south <= lat <= north and west <= lng <= east):
        return None, "point outside Singapore bounds"

    properties = feature.get("properties") or {}
    attributes = parse_rack_attributes(str(properties.get("Description") or ""))
    source_name = str(
        properties.get("Name") or attributes.get("INC_CRC") or f"row-{index}"
    ).strip()
    record_id = str(attributes.get("INC_CRC") or source_name).strip()
    capacity = _optional_count(attributes.get("RACK_CNT"))
    parking_type = (attributes.get("TYP_CD") or "").strip().lower() or None
    covered = _optional_bool(attributes.get("SHLTR_IND"))
    source_updated_at = parse_source_datetime(attributes.get("FMEL_UPD_D"))

    details: list[str] = []
    if parking_type:
        details.append(f"{parking_type} rack")
    if capacity is not None:
        details.append(f"{capacity} spaces")
    if covered is True:
        details.append("sheltered")
    elif covered is False:
        details.append("not sheltered")
    detail = ", ".join(details) or "rack"

    notes = f"LTA mapped bicycle rack ({source_name}): {detail}."
    if source_updated_at:
        notes += f" Source updated {source_updated_at.date().isoformat()}."
    notes += (
        " Mapped location only; capacity is the source rack count, not live availability; "
        "not field verified."
    )

    return {
        "name": f"Bicycle parking — {detail} (LTA {source_name})"[:200],
        "location": from_shape(Point(lng, lat), srid=4326),
        "capacity": capacity,
        "parking_type": parking_type,
        "covered": covered,
        "secure": None,
        "lighting_note": None,
        "source_category": EvidenceCategory.official_mapped.value,
        "source_url": DATASET_URL,
        "evidence_status": EvidenceStatus.unverified.value,
        "verified_at": None,
        "notes": notes,
        "source_record_id": record_id,
        "source_attributes": safe_json(properties),
        "source_updated_at": source_updated_at,
    }, None


async def ingest_bicycle_parking(
    db: AsyncSession,
    *,
    file_path: str | None = None,
    url: str | None = None,
    version_label: str | None = None,
    dry_run: bool = False,
    triggered_by=None,
) -> ImportSummary:
    dataset = (
        await load_source(file_path=file_path, url=url)
        if file_path or url
        else await load_data_gov_sg(DATASET_ID)
    )
    checksum = checksum_bytes(dataset.content)
    label = version_label or (
        f"LTA-BIKEPARK-{dataset.dataset_version[:10]}"
        if dataset.dataset_version
        else f"LTA-BIKEPARK-{datetime.now(UTC).strftime('%Y%m%d')}-{checksum[:8]}"
    )
    payload = parse_geojson(dataset.content)
    summary = ImportSummary(
        adapter="bicycle_parking",
        source=dataset.source_url,
        version_label=label,
        checksum=checksum,
        dry_run=dry_run,
        records_total=len(payload["features"]),
        provenance={
            "dataset_id": DATASET_ID,
            "dataset_url": DATASET_URL,
            "retrieved_at": dataset.retrieved_at.isoformat(),
            "source_dataset_version": dataset.dataset_version,
            "source_attributes_preserved": True,
            "capacity_is_source_rack_count": True,
            "attribution": ATTRIBUTION,
            "license": LICENSE,
        },
    )

    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    ingested_at = datetime.now(UTC)
    for index, feature in enumerate(payload["features"]):
        parsed, error = parse_bicycle_parking_feature(feature, index)
        if parsed is None:
            summary.records_failed += 1
            if len(summary.validation_errors) < 50:
                summary.validation_errors.append({"feature_index": index, "error": error})
            continue
        record_id = parsed["source_record_id"]
        if record_id in seen:
            record_id = f"{record_id}-{index}"
        seen.add(record_id)
        rows.append(
            {
                **parsed,
                "id": uuid.uuid4(),
                "source_record_id": record_id,
                "version_label": label,
                "ingested_at": ingested_at,
            }
        )
    summary.provenance["parsed_features"] = len(rows)
    if dry_run:
        summary.status = "validated" if summary.records_failed == 0 else "validation_failed"
        summary.provenance["dry_run_note"] = "No database rows were written."
        return summary
    if not rows:
        raise DatasetValidationError("No valid bicycle-parking features were found")

    source = await get_or_create_source(
        db,
        slug=SOURCE_SLUG,
        name="LTA Bicycle Rack (GEOJSON)",
        publisher="Land Transport Authority",
        dataset_id=DATASET_ID,
        source_url=DATASET_URL,
        license_name=LICENSE,
        attribution=ATTRIBUTION,
        description=(
            "Mapped bicycle-rack locations with source rack type, rack count and shelter indicator."
        ),
        update_frequency="Published snapshot; source last updated 2024-06-06",
        is_official=True,
        limitations=LIMITATIONS,
        metadata={
            "usage": "mapped rack locations only; capacity is not live availability",
            "shelter_indicator": "SHLTR_IND",
        },
    )
    job = create_job(
        db,
        adapter="bicycle_parking",
        data_source_id=source.id,
        version_label=label,
        checksum=checksum,
        triggered_by=triggered_by,
        provenance=summary.provenance,
    )
    await db.flush()
    existing_count = int(
        (
            await db.execute(
                select(func.count(BikeParking.id)).where(
                    BikeParking.data_source_id == source.id
                )
            )
        ).scalar_one()
    )
    try:
        for start in range(0, len(rows), 1000):
            chunk = [
                {**row, "data_source_id": source.id} for row in rows[start : start + 1000]
            ]
            statement = pg_insert(BikeParking).values(chunk)
            statement = statement.on_conflict_do_update(
                index_elements=[BikeParking.data_source_id, BikeParking.source_record_id],
                set_={
                    "name": statement.excluded.name,
                    "location": statement.excluded.location,
                    "capacity": statement.excluded.capacity,
                    "parking_type": statement.excluded.parking_type,
                    "covered": statement.excluded.covered,
                    "secure": statement.excluded.secure,
                    "lighting_note": statement.excluded.lighting_note,
                    "source_category": statement.excluded.source_category,
                    "source_url": statement.excluded.source_url,
                    "evidence_status": statement.excluded.evidence_status,
                    "verified_at": statement.excluded.verified_at,
                    "notes": statement.excluded.notes,
                    "source_attributes": statement.excluded.source_attributes,
                    "source_updated_at": statement.excluded.source_updated_at,
                    "version_label": statement.excluded.version_label,
                    "ingested_at": statement.excluded.ingested_at,
                    "updated_at": func.now(),
                },
            )
            await db.execute(statement)
        summary.records_updated = min(existing_count, len(rows))
        summary.records_created = len(rows) - summary.records_updated
        finish_job(db, job, summary)
        await db.flush()
        return summary
    except Exception as exc:
        finish_job(db, job, summary, status="failed")
        summary.validation_errors.append({"error": f"import exception: {exc}"})
        raise
