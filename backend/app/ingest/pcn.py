"""NParks Park Connector Loop ingestion.

Dataset: d_a69ef89737379f231d2ae93fd1c5707f
Source: https://data.gov.sg/datasets/d_a69ef89737379f231d2ae93fd1c5707f/view

Source attributes (OBJECTID, PARK, PCN_LOOP, MORE_INFO, INC_CRC, FMEL_UPD_D,
SHAPE.LEN) are preserved exactly. The derived geometry is stored separately.

The Park Connector Loop is an indicative network representation published by
NParks. It is kept as its own official mapped layer and is deliberately not
mixed into the LTA cycling-path routing graph or the planning layers.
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
from app.models.network import ParkConnectorSegment, ParkConnectorVersion
from app.services.geo import line_length_of_shape

DATASET_ID = "d_a69ef89737379f231d2ae93fd1c5707f"
DATASET_URL = f"https://data.gov.sg/datasets/{DATASET_ID}/view"
SOURCE_SLUG = "nparks_park_connector_loop"
DEFAULT_LICENSE = "Singapore Open Data Licence (data.gov.sg)"
ATTRIBUTION = (
    "Contains information from the Park Connector Loop dataset, National Parks Board, via data.gov.sg."
)
LIMITATIONS = (
    "Indicative park-connector segments only. A mapped line does not confirm continuous rideability, "
    "access, lighting or traffic conditions. The layer is not field verified and is not used by the "
    "route planner as a guaranteed cycling route."
)


def _version_label(dataset_version: str | None, checksum: str) -> str:
    if dataset_version:
        return f"NPARKS-{dataset_version[:10]}"
    return f"NPARKS-{datetime.now(UTC).strftime('%Y%m%d')}-{checksum[:8]}"


async def ingest_park_connectors(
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
        adapter="park_connectors",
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
            "operational_routing": False,
            "layer_role": "official_mapped_display",
            "attribution": ATTRIBUTION,
            "license": DEFAULT_LICENSE,
        },
    )
    parsed: list[dict] = []
    seen_ids: set[str] = set()
    missing_objectid = 0
    missing_length = 0
    repaired_geometries = 0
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
        objectid_raw = properties.get("OBJECTID")
        if objectid_raw in (None, ""):
            missing_objectid += 1
            objectid_base = f"feature-{index}"
        else:
            objectid_base = str(objectid_raw)
        if properties.get("SHAPE.LEN") in (None, ""):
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
                source_line = LineString([(float(c[0]), float(c[1])) for c in coords])
            except (TypeError, ValueError, IndexError):
                summary.records_failed += 1
                if len(summary.validation_errors) < 60:
                    summary.validation_errors.append(
                        {"feature_index": index, "error": "invalid coordinate values"}
                    )
                continue
            line = source_line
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
                repaired_geometries += 1
            objectid = objectid_base if len(parts) == 1 else f"{objectid_base}-part{part_index + 1}"
            if objectid in seen_ids:
                objectid = f"{objectid}-dup{index}"
            seen_ids.add(objectid)
            length = properties.get("SHAPE.LEN")
            if len(parts) == 1 and length not in (None, ""):
                # SHAPE.LEN describes the whole source feature; it is only a
                # valid per-row length when the feature was not exploded.
                try:
                    length_m = float(length)
                except (TypeError, ValueError):
                    length_m = line_length_of_shape(line)
            else:
                length_m = line_length_of_shape(line)
            parsed.append(
                {
                    "source_objectid": objectid,
                    "park_name": properties.get("PARK"),
                    "pcn_loop": properties.get("PCN_LOOP"),
                    "more_info": properties.get("MORE_INFO"),
                    "source_attributes": safe_json(properties),
                    "source_line": source_line,
                    "line": line,
                    "length_m": round(length_m, 2),
                    "source_updated_at": parse_source_datetime(properties.get("FMEL_UPD_D")),
                }
            )
    if missing_objectid:
        summary.warnings.append(
            f"{missing_objectid} source features lacked OBJECTID; synthetic stable ids were used and the original attributes were preserved."
        )
    if missing_length:
        summary.warnings.append(
            f"{missing_length} source features lacked SHAPE.LEN; length was calculated from geometry. The absence is not treated as zero length."
        )
    if repaired_geometries:
        summary.warnings.append(
            f"{repaired_geometries} source lines required geometry repair; the original source geometry was retained and the repaired line is used for display."
        )
    summary.provenance["parsed_features"] = len(parsed)
    summary.provenance["validation_error_count"] = summary.records_failed
    summary.provenance["repaired_geometries"] = repaired_geometries

    if dry_run:
        summary.status = "validated" if summary.records_failed == 0 else "validation_failed"
        summary.provenance["dry_run_note"] = "No database rows were written."
        return summary
    if not parsed:
        raise DatasetValidationError("No valid park-connector features were found")

    source = await get_or_create_source(
        db,
        slug=SOURCE_SLUG,
        name="NParks Park Connector Loop (GEOJSON)",
        publisher="National Parks Board",
        dataset_id=DATASET_ID,
        source_url=DATASET_URL,
        license_name=DEFAULT_LICENSE,
        attribution=ATTRIBUTION,
        description=(
            "Official indicative segments of Singapore's Park Connector Loop, an islandwide network "
            "of linear open spaces linking parks and nature sites."
        ),
        update_frequency="Periodic; see dataset page",
        is_official=True,
        limitations=LIMITATIONS,
        metadata={
            "coverage": "Singapore",
            "feature_semantics": "indicative park-connector segment",
            "operational_routing": False,
        },
    )
    existing = (
        await db.execute(
            select(ParkConnectorVersion).where(
                ParkConnectorVersion.data_source_id == source.id,
                ParkConnectorVersion.version_label == label,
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
        adapter="park_connectors",
        data_source_id=source.id,
        version_label=label,
        checksum=checksum,
        triggered_by=triggered_by,
        provenance=summary.provenance,
    )
    await db.flush()
    version = ParkConnectorVersion(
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
    batch: list[ParkConnectorSegment] = []
    try:
        for item in parsed:
            batch.append(
                ParkConnectorSegment(
                    version_id=version.id,
                    source_objectid=item["source_objectid"],
                    park_name=item["park_name"],
                    pcn_loop=item["pcn_loop"],
                    more_info=item["more_info"],
                    source_attributes=item["source_attributes"],
                    source_geometry=from_shape(item["source_line"], srid=4326),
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
                sa.update(ParkConnectorVersion)
                .where(
                    ParkConnectorVersion.data_source_id == source.id,
                    ParkConnectorVersion.id != version.id,
                    ParkConnectorVersion.status == "active",
                )
                .values(status="superseded")
            )
        else:
            version.status = "partial"
            summary.warnings.append(
                "Some features failed validation. This version is not activated for display; fix the source and re-import."
            )
        finish_job(db, job, summary)
        await db.flush()
        return summary
    except Exception as exc:
        version.status = "failed"
        finish_job(db, job, summary, status="failed")
        summary.validation_errors.append({"error": f"import exception: {exc}"})
        raise
