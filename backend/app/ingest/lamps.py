"""LTA Lamp Post ingestion (separate source; never merged with OSM)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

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
from app.models.network import LampPost

DATASET_ID = "d_ca109de3e83efdd9a10bc5f3dda70a98"
DATASET_URL = f"https://data.gov.sg/datasets/{DATASET_ID}/view"
SOURCE_SLUG = "lta_lamp_post"
SOURCE_VARIANT = "lta_lamp_post"
ATTRIBUTION = "Contains information from the LTA Lamp Post dataset, Land Transport Authority, via data.gov.sg."
LIMITATIONS = (
    "Mapped lamp asset locations only. A mapped lamp is not proof that a lamp is working or that a path is "
    "illuminated, maintained or safe at night. LTA and OSM lamp sources are never merged."
)


async def ingest_lamp_posts(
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
        f"LTA-LAMPS-{dataset.dataset_version[:10]}"
        if dataset.dataset_version
        else f"LTA-LAMPS-{datetime.now(UTC).strftime('%Y%m%d')}-{checksum[:8]}"
    )
    payload = parse_geojson(dataset.content)
    summary = ImportSummary(
        adapter="lamp_posts",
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
            "lamp_sources_are_separate": True,
            "attribution": ATTRIBUTION,
            "license": "Singapore Open Data Licence (data.gov.sg)",
            "terminology": "mapped-lamp proximity coverage, not lighting coverage",
        },
    )
    rows = []
    seen: set[str] = set()
    for index, feature in enumerate(payload["features"]):
        geometry = feature.get("geometry") or {}
        properties = feature.get("properties") or {}
        if geometry.get("type") != "Point" or len(geometry.get("coordinates") or []) < 2:
            summary.records_failed += 1
            if len(summary.validation_errors) < 50:
                summary.validation_errors.append(
                    {"feature_index": index, "error": f"non-point geometry {geometry.get('type')!r}"}
                )
            continue
        lng, lat = float(geometry["coordinates"][0]), float(geometry["coordinates"][1])
        record_id = str(properties.get("UNIQUE_ID") or properties.get("OBJECTID_1") or f"row-{index}")
        if record_id in seen:
            record_id = f"{record_id}-{index}"
        seen.add(record_id)
        rows.append(
            {
                "id": uuid.uuid4(),
                "source_record_id": record_id,
                "source_variant": SOURCE_VARIANT,
                "location": from_shape(Point(lng, lat), srid=4326),
                "source_attributes": safe_json(properties),
                "source_updated_at": parse_source_datetime(properties.get("FMEL_UPD_D")),
                "version_label": label,
                "ingested_at": datetime.now(UTC),
            }
        )
    summary.provenance["parsed_features"] = len(rows)
    if dry_run:
        summary.status = "validated" if summary.records_failed == 0 else "validation_failed"
        summary.provenance["dry_run_note"] = "No database rows were written."
        return summary
    if not rows:
        raise DatasetValidationError("No valid lamp post points were found")

    source = await get_or_create_source(
        db,
        slug=SOURCE_SLUG,
        name="LTA Lamp Post",
        publisher="Land Transport Authority",
        dataset_id=DATASET_ID,
        source_url=DATASET_URL,
        license_name="Singapore Open Data Licence (data.gov.sg)",
        attribution=ATTRIBUTION,
        description="Symbolic point representation of poles for mounting street lighting equipment.",
        update_frequency="Monthly",
        is_official=True,
        limitations=LIMITATIONS,
        metadata={"usage": "mapped-lamp proximity coverage only"},
    )
    job = create_job(
        db,
        adapter="lamp_posts",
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
                select(func.count(LampPost.id)).where(LampPost.data_source_id == source.id)
            )
        ).scalar_one()
    )
    try:
        for start in range(0, len(rows), 2000):
            chunk = [{**row, "data_source_id": source.id} for row in rows[start : start + 2000]]
            statement = pg_insert(LampPost).values(chunk)
            statement = statement.on_conflict_do_update(
                index_elements=[LampPost.data_source_id, LampPost.source_record_id],
                set_={
                    "location": statement.excluded.location,
                    "source_attributes": statement.excluded.source_attributes,
                    "source_updated_at": statement.excluded.source_updated_at,
                    "version_label": statement.excluded.version_label,
                    "ingested_at": statement.excluded.ingested_at,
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
