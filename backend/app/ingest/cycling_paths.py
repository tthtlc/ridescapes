"""LTA Cycling Path Network ingestion.

Dataset: d_8f468b25193f64be8a16fa7d8f60f553
Source: https://data.gov.sg/datasets/d_8f468b25193f64be8a16fa7d8f60f553/view

Source attributes (OBJECTID_1, CYL_PATH, AGENCY_MAINT, INC_CRC, FMEL_UPD_D,
SHAPE_1.LEN) are preserved exactly. The derived geometry is stored separately.
"""

from __future__ import annotations

from datetime import UTC, datetime

import sqlalchemy as sa
from geoalchemy2.shape import from_shape
from shapely.geometry import LineString
from shapely.validation import make_valid
from sqlalchemy import select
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
from app.models.network import CyclingPathSegment, CyclingPathVersion
from app.services.geo import line_length_of_shape

DATASET_ID = "d_8f468b25193f64be8a16fa7d8f60f553"
DATASET_URL = f"https://data.gov.sg/datasets/{DATASET_ID}/view"
SOURCE_SLUG = "lta_cycling_paths"
DEFAULT_LICENSE = "Singapore Open Data Licence (data.gov.sg)"
ATTRIBUTION = "Contains information from the Cycling Path Network (GEOJSON) dataset, Land Transport Authority, via data.gov.sg."
LIMITATIONS = (
    "Official symbolic line representation only. A mapped line does not confirm continuous rideability, access, "
    "lighting or traffic conditions. Missing source attributes are unknown, not false."
)


def _version_label(dataset_version: str | None, checksum: str) -> str:
    if dataset_version:
        return f"LTA-{dataset_version[:10]}"
    return f"LTA-{datetime.now(UTC).strftime('%Y%m%d')}-{checksum[:8]}"


async def ingest_cycling_paths(
    db: AsyncSession,
    *,
    file_path: str | None = None,
    url: str | None = None,
    version_label: str | None = None,
    dry_run: bool = False,
    triggered_by=None,
) -> ImportSummary:
    if file_path or url:
        dataset = await load_source(file_path=file_path, url=url)
    else:
        dataset = await load_data_gov_sg(DATASET_ID)
    checksum = checksum_bytes(dataset.content)
    label = version_label or _version_label(dataset.dataset_version, checksum)
    payload = parse_geojson(dataset.content)
    features = payload["features"]
    summary = ImportSummary(
        adapter="cycling_paths",
        source=dataset.source_url,
        version_label=label,
        checksum=checksum,
        dry_run=dry_run,
        records_total=len(features),
        provenance={
            "dataset_id": DATASET_ID,
            "dataset_url": DATASET_URL,
            "retrieved_at": dataset.retrieved_at.isoformat(),
            "source_dataset_version": dataset.dataset_version,
            "input": dataset.metadata,
            "source_attributes_preserved": True,
            "derived_geometry_separate": True,
            "attribution": ATTRIBUTION,
            "license": DEFAULT_LICENSE,
        },
    )
    parsed: list[dict] = []
    seen_ids: set[str] = set()
    missing_objectid = 0
    missing_length = 0
    for index, feature in enumerate(features):
        geometry = feature.get("geometry") or {}
        properties = feature.get("properties") or {}
        if geometry.get("type") == "MultiLineString":
            parts = [("LineString", part) for part in geometry.get("coordinates") or []]
        elif geometry.get("type") == "LineString":
            parts = [("LineString", geometry.get("coordinates"))]
        else:
            summary.records_failed += 1
            if len(summary.validation_errors) < 60:
                summary.validation_errors.append(
                    {"feature_index": index, "error": f"unsupported geometry type {geometry.get('type')!r}"}
                )
            continue
        objectid_raw = properties.get("OBJECTID_1", properties.get("OBJECTID"))
        if objectid_raw in (None, ""):
            missing_objectid += 1
            objectid_base = f"feature-{index}"
        else:
            objectid_base = str(objectid_raw)
        if properties.get("SHAPE_1.LEN") in (None, ""):
            missing_length += 1
        for part_index, (_geom_type, coords) in enumerate(parts):
            if not coords or len(coords) < 2:
                summary.records_failed += 1
                if len(summary.validation_errors) < 60:
                    summary.validation_errors.append(
                        {"feature_index": index, "error": "line has fewer than two coordinates"}
                    )
                continue
            try:
                line = LineString([(float(c[0]), float(c[1])) for c in coords])
            except (TypeError, ValueError, IndexError):
                summary.records_failed += 1
                if len(summary.validation_errors) < 60:
                    summary.validation_errors.append(
                        {"feature_index": index, "error": "invalid coordinate values"}
                    )
                continue
            if not line.is_valid:
                fixed = make_valid(line)
                if fixed.geom_type != "LineString" or fixed.is_empty:
                    summary.records_failed += 1
                    if len(summary.validation_errors) < 60:
                        summary.validation_errors.append(
                            {"feature_index": index, "error": "invalid line cannot be repaired"}
                        )
                    continue
                line = fixed
            objectid = objectid_base if len(parts) == 1 else f"{objectid_base}-part{part_index + 1}"
            if objectid in seen_ids:
                objectid = f"{objectid}-dup{index}"
            seen_ids.add(objectid)
            length = properties.get("SHAPE_1.LEN")
            try:
                length_m = float(length) if length not in (None, "") else line_length_of_shape(line)
            except (TypeError, ValueError):
                length_m = line_length_of_shape(line)
            parsed.append(
                {
                    "source_objectid": objectid,
                    "source_class": properties.get("CYL_PATH"),
                    "name": properties.get("CYL_PATH"),
                    "agency_maint": properties.get("AGENCY_MAINT"),
                    "source_attributes": safe_json(properties),
                    "line": line,
                    "length_m": round(length_m, 2),
                    "source_updated_at": parse_source_datetime(properties.get("FMEL_UPD_D")),
                }
            )
    if missing_objectid:
        summary.warnings.append(
            f"{missing_objectid} source features lacked OBJECTID_1; synthetic stable ids were used and the original attributes were preserved."
        )
    if missing_length:
        summary.warnings.append(
            f"{missing_length} source features lacked SHAPE_1.LEN; length was calculated from geometry. The absence is not treated as zero length."
        )
    summary.provenance["parsed_features"] = len(parsed)
    summary.provenance["validation_error_count"] = summary.records_failed

    if dry_run:
        summary.status = "validated" if summary.records_failed == 0 else "validation_failed"
        summary.provenance["dry_run_note"] = "No database rows were written."
        return summary
    if not parsed:
        raise DatasetValidationError("No valid cycling path features were found")

    source = await get_or_create_source(
        db,
        slug=SOURCE_SLUG,
        name="LTA Cycling Path Network (GEOJSON)",
        publisher="Land Transport Authority",
        dataset_id=DATASET_ID,
        source_url=DATASET_URL,
        license_name=DEFAULT_LICENSE,
        attribution=ATTRIBUTION,
        description="Official symbolic line representation of cycling paths from LTA and Town Council.",
        update_frequency="Periodic; see dataset page",
        is_official=True,
        limitations=LIMITATIONS,
        metadata={
            "coverage": "Singapore",
            "feature_semantics": "symbolic cycling-path line representation",
        },
    )
    existing = (
        await db.execute(
            select(CyclingPathVersion).where(
                CyclingPathVersion.data_source_id == source.id,
                CyclingPathVersion.version_label == label,
            )
        )
    ).scalar_one_or_none()
    if existing and existing.checksum == checksum:
        summary.records_created = 0
        summary.records_updated = existing.feature_count
        summary.warnings.append("This exact dataset checksum is already imported. No duplicate version was created.")
        summary.provenance["duplicate_import"] = True
        summary.status = "succeeded"
        return summary
    if existing and existing.checksum != checksum:
        label = f"{label}-{checksum[:8]}"
        summary.version_label = label

    job = create_job(
        db,
        adapter="cycling_paths",
        data_source_id=source.id,
        version_label=label,
        checksum=checksum,
        triggered_by=triggered_by,
        provenance=summary.provenance,
    )
    await db.flush()
    version = CyclingPathVersion(
        data_source_id=source.id,
        version_label=label,
        source_dataset_version=dataset.dataset_version,
        retrieved_at=dataset.retrieved_at,
        checksum=checksum,
        status="importing",
        provenance=summary.provenance,
    )
    db.add(version)
    await db.flush()
    batch: list[CyclingPathSegment] = []
    try:
        for _index, item in enumerate(parsed):
            shape = from_shape(item["line"], srid=4326)
            batch.append(
                CyclingPathSegment(
                    version_id=version.id,
                    source_objectid=item["source_objectid"],
                    source_class=item["source_class"],
                    name=item["name"],
                    agency_maint=item["agency_maint"],
                    source_attributes=item["source_attributes"],
                    source_geometry=shape,
                    derived_geometry=from_shape(item["line"], srid=4326),
                    length_m=item["length_m"],
                    source_updated_at=item["source_updated_at"],
                    is_operational=True,
                )
            )
            if len(batch) >= 500:
                db.add_all(batch)
                await db.flush()
                summary.records_created += len(batch)
                batch = []
        if batch:
            db.add_all(batch)
            await db.flush()
            summary.records_created += len(batch)
        version.feature_count = summary.records_created
        if summary.records_failed == 0:
            version.status = "active"
            await db.execute(
                sa.update(CyclingPathVersion)
                .where(
                    CyclingPathVersion.data_source_id == source.id,
                    CyclingPathVersion.id != version.id,
                    CyclingPathVersion.status == "active",
                )
                .values(status="superseded")
            )
        else:
            version.status = "partial"
            summary.warnings.append(
                "Some features failed validation. This version is not activated for routing; fix the source and re-import."
            )
        finish_job(db, job, summary)
        await db.flush()
        return summary
    except Exception as exc:
        version.status = "failed"
        finish_job(db, job, summary, status="failed")
        summary.validation_errors.append({"error": f"import exception: {exc}"})
        raise
