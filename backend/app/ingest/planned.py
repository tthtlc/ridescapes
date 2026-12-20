"""HDB under-construction and URA planning layer ingestion.

Both are stored in ``planned_paths`` and are never used for routing. URA data
has no provided default endpoint: supply a reviewed GeoJSON file or URL.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from geoalchemy2.shape import from_shape
from shapely.geometry import shape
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
from app.models.enums import DatasetLayerType
from app.models.network import PlannedPath

HDB_DATASET_ID = "d_9e363d0eb7910dc7f53c44e4fe654586"
HDB_URL = f"https://data.gov.sg/datasets/{HDB_DATASET_ID}/view"
HDB_ATTRIBUTION = (
    "Contains information from the HDB Cycling Paths Under-Construction (GEOJSON) dataset, "
    "Housing & Development Board, via data.gov.sg."
)
HDB_LIMITATIONS = (
    "Under-construction or planned infrastructure only. This layer is kept separate from the operational "
    "cycling network and must never be displayed as a currently rideable route."
)
URA_ATTRIBUTION = "URA Master Plan planning layer. Indicative planning information only."
URA_LIMITATIONS = (
    "Indicative planned infrastructure only. It is not an operational cycling path and must be kept separate "
    "from the operational network in every view and API response."
)


async def _ingest_planned(
    db: AsyncSession,
    *,
    adapter: str,
    source_slug: str,
    source_name: str,
    publisher: str,
    dataset_id: str | None,
    dataset_url: str | None,
    attribution: str,
    limitations: str,
    layer_type: DatasetLayerType,
    file_path: str | None,
    url: str | None,
    version_label: str | None,
    dry_run: bool,
    triggered_by,
    use_default_download: bool,
) -> ImportSummary:
    if use_default_download and not file_path and not url:
        dataset = await load_data_gov_sg(dataset_id)  # type: ignore[arg-type]
    else:
        dataset = await load_source(file_path=file_path, url=url)
    checksum = checksum_bytes(dataset.content)
    label = version_label or (
        f"{source_slug.upper()}-{dataset.dataset_version[:10]}"
        if dataset.dataset_version
        else f"{source_slug.upper()}-{datetime.now(UTC).strftime('%Y%m%d')}-{checksum[:8]}"
    )
    payload = parse_geojson(dataset.content)
    summary = ImportSummary(
        adapter=adapter,
        source=dataset.source_url,
        version_label=label,
        checksum=checksum,
        dry_run=dry_run,
        records_total=len(payload["features"]),
        provenance={
            "dataset_id": dataset_id,
            "dataset_url": dataset_url or dataset.source_url,
            "retrieved_at": dataset.retrieved_at.isoformat(),
            "source_dataset_version": dataset.dataset_version,
            "layer_type": layer_type.value,
            "operational_routing": False,
            "source_attributes_preserved": True,
            "attribution": attribution,
        },
    )
    rows = []
    seen: set[str] = set()
    for index, feature in enumerate(payload["features"]):
        geometry = feature.get("geometry") or {}
        props = feature.get("properties") or {}
        if geometry.get("type") not in {"Polygon", "MultiPolygon", "LineString", "MultiLineString"}:
            summary.records_failed += 1
            if len(summary.validation_errors) < 50:
                summary.validation_errors.append(
                    {"feature_index": index, "error": f"unsupported geometry {geometry.get('type')!r}"}
                )
            continue
        try:
            geom = shape(geometry)
        except Exception:
            summary.records_failed += 1
            if len(summary.validation_errors) < 50:
                summary.validation_errors.append({"feature_index": index, "error": "invalid geometry"})
            continue
        if geom.is_empty:
            summary.records_failed += 1
            continue
        object_id = str(props.get("OBJECTID") or props.get("OBJECTID_1") or f"row-{index}")
        if object_id in seen:
            object_id = f"{object_id}-{index}"
        seen.add(object_id)
        rows.append(
            {
                "id": uuid.uuid4(),
                "layer_type": layer_type,
                "source_objectid": object_id,
                "name": props.get("NAME") or props.get("DESCRIPTION"),
                "description": props.get("DESCRIPTION"),
                "status_text": props.get("STATUS") or "Planned / indicative",
                "expected_completion": props.get("ESTMT_CNSTRN_CMPLTN") or props.get("EST_COMPLETION"),
                "geom": from_shape(geom, srid=4326),
                "source_attributes": safe_json(props),
                "source_updated_at": parse_source_datetime(
                    props.get("FMEL_UPD_D") or props.get("LAST_UPDATED")
                ),
                "version_label": label,
                "public_note": (
                    "Under construction or planned. Not a currently rideable route."
                    if layer_type == DatasetLayerType.under_construction_paths
                    else "URA Master Plan indicative planning information. Not an operational path and not a currently rideable route."
                ),
                "ingested_at": datetime.now(UTC),
            }
        )
    if dry_run:
        summary.status = "validated" if summary.records_failed == 0 else "validation_failed"
        summary.provenance["dry_run_note"] = "No database rows were written."
        return summary
    if not rows:
        raise DatasetValidationError("No valid planned-path features were found")

    source = await get_or_create_source(
        db,
        slug=source_slug,
        name=source_name,
        publisher=publisher,
        dataset_id=dataset_id,
        source_url=dataset_url,
        license_name="Singapore Open Data Licence / planning information terms",
        attribution=attribution,
        description="Planned or under-construction cycling infrastructure, kept separate from operational paths.",
        update_frequency="Periodic",
        is_official=True,
        limitations=limitations,
        metadata={"operational_routing": False},
    )
    job = create_job(
        db,
        adapter=adapter,
        data_source_id=source.id,
        version_label=label,
        checksum=checksum,
        triggered_by=triggered_by,
        provenance=summary.provenance,
    )
    await db.flush()
    try:
        for start in range(0, len(rows), 1000):
            chunk = [{**row, "data_source_id": source.id} for row in rows[start : start + 1000]]
            statement = pg_insert(PlannedPath).values(chunk)
            statement = statement.on_conflict_do_update(
                index_elements=[PlannedPath.data_source_id, PlannedPath.source_objectid],
                set_={
                    "geom": statement.excluded.geom,
                    "name": statement.excluded.name,
                    "description": statement.excluded.description,
                    "status_text": statement.excluded.status_text,
                    "expected_completion": statement.excluded.expected_completion,
                    "source_attributes": statement.excluded.source_attributes,
                    "version_label": statement.excluded.version_label,
                    "ingested_at": statement.excluded.ingested_at,
                },
            )
            await db.execute(statement)
        summary.records_created = len(rows)
        finish_job(db, job, summary)
        await db.flush()
        return summary
    except Exception as exc:
        finish_job(db, job, summary, status="failed")
        summary.validation_errors.append({"error": f"import exception: {exc}"})
        raise


async def ingest_hdb_under_construction(
    db: AsyncSession,
    *,
    file_path: str | None = None,
    url: str | None = None,
    version_label: str | None = None,
    dry_run: bool = False,
    triggered_by=None,
) -> ImportSummary:
    return await _ingest_planned(
        db,
        adapter="hdb_under_construction",
        source_slug="hdb_under_construction",
        source_name="HDB Cycling Paths Under-Construction (GEOJSON)",
        publisher="Housing & Development Board",
        dataset_id=HDB_DATASET_ID,
        dataset_url=HDB_URL,
        attribution=HDB_ATTRIBUTION,
        limitations=HDB_LIMITATIONS,
        layer_type=DatasetLayerType.under_construction_paths,
        file_path=file_path,
        url=url,
        version_label=version_label,
        dry_run=dry_run,
        triggered_by=triggered_by,
        use_default_download=True,
    )


async def ingest_ura_planning(
    db: AsyncSession,
    *,
    file_path: str | None = None,
    url: str | None = None,
    version_label: str | None = None,
    dry_run: bool = False,
    triggered_by=None,
) -> ImportSummary:
    if not file_path and not url:
        from app.ingest.base import DatasetUnavailableError

        raise DatasetUnavailableError(
            "No URA Master Plan cycling GeoJSON file or URL was supplied. No official endpoint is bundled; "
            "provide a reviewed file from the URA Master Plan and label it as planning information."
        )
    return await _ingest_planned(
        db,
        adapter="ura_planning",
        source_slug="ura_planning_layer",
        source_name="URA Master Plan cycling-network planning layer",
        publisher="Urban Redevelopment Authority",
        dataset_id=None,
        dataset_url="https://www.ura.gov.sg/Corporate/Planning/Master-Plan",
        attribution=URA_ATTRIBUTION,
        limitations=URA_LIMITATIONS,
        layer_type=DatasetLayerType.planning_paths,
        file_path=file_path,
        url=url,
        version_label=version_label,
        dry_run=dry_run,
        triggered_by=triggered_by,
        use_default_download=False,
    )
