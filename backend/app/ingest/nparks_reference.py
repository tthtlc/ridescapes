"""NParks reference-dataset ingestion.

Datasets covered here
---------------------
* Parks and Nature Reserves (d_77d7ec97be83d44f61b85454f844382f)
* Nature Playgardens (d_0bb9834ae2256f7840bd6cb5129d1113)
* Community in Bloom gardens (d_f91a8b057cfb2bebf2e531ad8061e1c1)
* NParks Tracks (d_306cc1018cb733346681883ee6d73054)
* Heritage Road Green Buffers (d_9233bdb05de067c3b3db21b836467a6a)
* Coastal and Marine Habitat Map 2010/2011 (d_37d905893542417ee27c2f9153c08330)
* Tree Conservation Area (d_52b9eabe398353bd6acd9aee15b13f72)
* Heritage Trees (d_644ff187b6d14d6316f47284a4a6c81f)

Two NParks datasets named in the same brief already have dedicated adapters and
are deliberately not duplicated here: the Park Connector Loop (``pcn``, its own
versioned line layer) and the prohibited drone flying areas (``uav-zones``,
where each park boundary is a restriction zone).

Every feature retains the source properties and source geometry. MultiLineString
tracks are split into one LineString row per part so the display layer only ever
returns LineString geometry. Repaired polygons are stored separately from the
source geometry.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from geoalchemy2.shape import from_shape
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, shape
from shapely.ops import unary_union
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
from app.models.enums import NparksDatasetKind
from app.models.nparks import NparksReferenceFeature, NparksReferenceVersion
from app.services.nparks import (
    NPARKS_DATASETS_BY_KIND,
    SINGAPORE_REFERENCE_BOUNDS,
    NparksDatasetDefinition,
)


def _optional_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _yes_no(value: Any) -> bool | None:
    text = str(value or "").strip().upper()
    if text in {"Y", "YES", "TRUE", "1"}:
        return True
    if text in {"N", "NO", "FALSE", "0"}:
        return False
    return None


def _truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    try:
        return int(value) == 1
    except (TypeError, ValueError):
        return str(value).strip().upper() in {"Y", "YES", "TRUE"}


def _clean_text(value: Any, limit: int) -> str | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    return text[:limit] if text else None


def _repair_polygon(geometry: Any) -> Polygon | MultiPolygon | None:
    """Return a valid Polygon/MultiPolygon or None."""
    if geometry.is_empty:
        return None
    if isinstance(geometry, (Polygon, MultiPolygon)) and geometry.is_valid:
        return geometry
    try:
        repaired = make_valid(geometry)
    except Exception:
        return None
    if isinstance(repaired, (Polygon, MultiPolygon)) and repaired.is_valid and not repaired.is_empty:
        return repaired
    polygons = [
        part
        for part in getattr(repaired, "geoms", [])
        if isinstance(part, (Polygon, MultiPolygon)) and not part.is_empty
    ]
    if not polygons:
        return None
    try:
        merged = unary_union(polygons)
    except Exception:
        return None
    if isinstance(merged, (Polygon, MultiPolygon)) and merged.is_valid and not merged.is_empty:
        return merged
    return None


def _within_bounds(geometry: Any) -> bool:
    south, north, west, east = SINGAPORE_REFERENCE_BOUNDS
    min_lng, min_lat, max_lng, max_lat = geometry.bounds
    return south <= min_lat and max_lat <= north and west <= min_lng and max_lng <= east


def _label_point(geometry: Any) -> tuple[float, float]:
    point = geometry.representative_point()
    return point.y, point.x


def _fields_for_definition(
    definition: NparksDatasetDefinition, properties: dict[str, Any]
) -> dict[str, Any]:
    """Map one dataset's source attributes onto the shared normalized fields."""
    kind = definition.kind
    if kind is NparksDatasetKind.parks_and_nature_reserves:
        nature_reserve = _truthy(properties.get("N_RESERVE"))
        return {
            "name": _clean_text(properties.get("NAME"), 240),
            "feature_type": _clean_text(properties.get("L_CODE"), 120),
            "description": (
                "Nature reserve managed by NParks."
                if nature_reserve
                else "Park or managed green area under NParks' purview."
            ),
            "is_nature_reserve": nature_reserve,
        }
    if kind is NparksDatasetKind.nparks_tracks:
        return {
            "name": _clean_text(properties.get("PARK"), 240),
            "park_name": _clean_text(properties.get("PARK"), 200),
            "feature_type": _clean_text(properties.get("TYPE"), 120),
            "path_width": _clean_text(properties.get("PATH_WIDTH"), 40),
            "allow_walking": _yes_no(properties.get("ALLOW_WALKING")),
            "allow_cycling": _yes_no(properties.get("ALLOW_CYCLING")),
            "allow_wheeling": _yes_no(properties.get("ALLOW_WHEELING")),
            "allow_pmd": _yes_no(properties.get("ALLOW_PMD")),
        }
    if kind is NparksDatasetKind.nature_playgardens:
        return {
            "name": _clean_text(properties.get("NAME"), 240),
            "description": _clean_text(properties.get("DESCRIPTION"), 4000),
            "region": _clean_text(properties.get("CDC"), 160),
        }
    if kind is NparksDatasetKind.community_gardens:
        return {
            "name": _clean_text(properties.get("GARDEN_NAME"), 240),
            "feature_type": "Community garden",
        }
    if kind is NparksDatasetKind.heritage_road_green_buffers:
        return {
            "name": _clean_text(properties.get("ROAD_NM"), 240),
            "road_name": _clean_text(properties.get("ROAD_NM"), 200),
            "feature_type": "Heritage Road Green Buffer",
            "more_info": _clean_text(properties.get("DESCRIPT"), 1000),
        }
    if kind is NparksDatasetKind.coastal_marine_habitat:
        habitat = _clean_text(properties.get("HABITAT_TYPE"), 160)
        return {
            "name": habitat,
            "habitat_type": habitat,
            "feature_type": _clean_text(properties.get("HABITAT_CODE"), 120),
            "description": (
                f"Coastal/marine habitat polygon: {habitat} (2010/2011 map)."
                if habitat
                else "Coastal/marine habitat polygon (2010/2011 map)."
            ),
        }
    if kind is NparksDatasetKind.tree_conservation_areas:
        return {
            "name": _clean_text(properties.get("NAME"), 240),
            "region": _clean_text(properties.get("REGION"), 160),
            "feature_type": "Tree Conservation Area",
            "more_info": _clean_text(properties.get("MORE_INFO"), 1000),
        }
    if kind is NparksDatasetKind.heritage_trees:
        return {
            "name": _clean_text(properties.get("NAME"), 240),
            "description": _clean_text(properties.get("DESCRIPTION"), 4000),
            "feature_type": _clean_text(properties.get("HT"), 120),
            "hyperlink": _clean_text(properties.get("HYPERLINK"), 1000),
        }
    return {"name": None}  # pragma: no cover - every enum member is handled


def parse_nparks_feature(
    feature: dict[str, Any],
    index: int,
    definition: NparksDatasetDefinition,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Normalize one GeoJSON feature into zero or more row payloads."""
    errors: list[str] = []
    properties = feature.get("properties") or {}
    try:
        source_geometry = shape(feature.get("geometry") or {})
    except Exception as exc:  # shapely raises GEOSException for unusable coordinates
        return [], [f"invalid GeoJSON geometry: {exc}"]
    if source_geometry.is_empty:
        return [], ["empty geometry"]
    if not _within_bounds(source_geometry):
        return [], ["geometry outside the Singapore mapping bounds"]

    fields = _fields_for_definition(definition, properties)
    name = fields.get("name") or f"{definition.name} feature {properties.get('OBJECTID', index)}"
    base_id = properties.get("OBJECTID_1", properties.get("OBJECTID"))
    base_id_text = str(base_id).strip() if base_id not in (None, "") else f"feature-{index}"
    source_updated_at = parse_source_datetime(properties.get("FMEL_UPD_D"))
    source_attributes = safe_json(properties)

    def build_row(
        *,
        record_id: str,
        source_geom: Any,
        display_geom: Any,
        geometry_type: str,
    ) -> dict[str, Any]:
        label_lat, label_lng = _label_point(display_geom)
        return {
            **fields,
            "name": name[:240],
            "source_record_id": record_id[:120],
            "geometry_type": geometry_type,
            "label_lat": label_lat,
            "label_lng": label_lng,
            "source_attributes": source_attributes,
            "source_geometry": source_geom,
            "display_geometry": display_geom,
            "source_updated_at": source_updated_at,
        }

    if isinstance(source_geometry, Point):
        return [build_row(
            record_id=base_id_text,
            source_geom=source_geometry,
            display_geom=source_geometry,
            geometry_type="Point",
        )], []

    if isinstance(source_geometry, LineString):
        if len(source_geometry.coords) < 2:
            return [], ["line has fewer than two coordinates"]
        display = source_geometry
        if not display.is_valid:
            repaired = make_valid(display)
            if repaired.geom_type != "LineString" or repaired.is_empty:
                return [], ["invalid line cannot be repaired"
                            ]
            display = repaired
        return [build_row(
            record_id=base_id_text,
            source_geom=source_geometry,
            display_geom=display,
            geometry_type="LineString",
        )], []

    if source_geometry.geom_type == "MultiLineString":
        parts = list(source_geometry.geoms)
        rows: list[dict[str, Any]] = []
        for part_index, part in enumerate(parts):
            if part.is_empty or len(part.coords) < 2:
                errors.append(f"line part {part_index + 1} has fewer than two coordinates")
                continue
            display = part
            if not display.is_valid:
                repaired = make_valid(display)
                if repaired.geom_type != "LineString" or repaired.is_empty:
                    errors.append(f"line part {part_index + 1} cannot be repaired")
                    continue
                display = repaired
            record_id = (
                base_id_text
                if len(parts) == 1
                else f"{base_id_text}-part{part_index + 1}"
            )
            rows.append(
                build_row(
                    record_id=record_id,
                    source_geom=part,
                    display_geom=display,
                    geometry_type="LineString",
                )
            )
        return rows, errors

    if isinstance(source_geometry, (Polygon, MultiPolygon)):
        display = _repair_polygon(source_geometry)
        if display is None:
            return [], ["polygon could not be repaired into a valid polygon"]
        return [build_row(
            record_id=base_id_text,
            source_geom=source_geometry,
            display_geom=display,
            geometry_type=source_geometry.geom_type,
        )], []

    return [], [f"unsupported geometry type {source_geometry.geom_type!r}"]


def _version_label(
    definition: NparksDatasetDefinition,
    dataset_version: str | None,
    checksum: str,
) -> str:
    suffix = dataset_version[:10] if dataset_version else f"{datetime.now(UTC):%Y%m%d}-{checksum[:8]}"
    return f"NPARKS-{definition.kind.value.upper().replace('_', '-')}-{suffix}"


async def ingest_nparks_dataset(
    db: AsyncSession,
    dataset_kind: NparksDatasetKind | str,
    *,
    file_path: str | None = None,
    url: str | None = None,
    version_label: str | None = None,
    dry_run: bool = False,
    triggered_by=None,
) -> ImportSummary:
    kind = (
        dataset_kind
        if isinstance(dataset_kind, NparksDatasetKind)
        else NparksDatasetKind(dataset_kind)
    )
    definition = NPARKS_DATASETS_BY_KIND[kind]
    if file_path or url:
        dataset = await load_source(file_path=file_path, url=url)
    else:
        dataset = await load_data_gov_sg(definition.dataset_id)

    checksum = checksum_bytes(dataset.content)
    label = version_label or _version_label(definition, dataset.dataset_version, checksum)
    payload = parse_geojson(dataset.content)
    features = payload["features"]
    summary = ImportSummary(
        adapter="nparks_reference",
        source=dataset.source_url,
        version_label=label,
        checksum=checksum,
        dry_run=dry_run,
        records_total=len(features),
        provenance={
            "dataset_kind": definition.kind.value,
            "dataset_id": definition.dataset_id,
            "dataset_url": definition.source_url,
            "retrieved_at": dataset.retrieved_at.isoformat(),
            "source_dataset_version": dataset.dataset_version,
            "input": dataset.metadata,
            "source_attributes_preserved": True,
            "source_and_display_geometry_stored_separately": True,
            "operational_routing": False,
            "layer_role": "official_reference_display",
            "attribution": definition.attribution,
            "license": "Singapore Open Data Licence (data.gov.sg)",
        },
    )

    parsed: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    missing_ids = 0
    duplicate_ids = 0
    repaired_geometries = 0
    exploded_lines = 0
    for index, feature in enumerate(features):
        rows, errors = parse_nparks_feature(feature, index, definition)
        if errors:
            summary.records_failed += len(errors)
            for error in errors[:20]:
                if len(summary.validation_errors) < 80:
                    summary.validation_errors.append({"feature_index": index, "error": error})
        if not rows and not errors:
            summary.records_failed += 1
        properties = feature.get("properties") or {}
        raw_id = properties.get("OBJECTID_1", properties.get("OBJECTID"))
        if raw_id in (None, ""):
            missing_ids += 1
        for row in rows:
            record_id = row["source_record_id"]
            if record_id in seen_ids:
                duplicate_ids += 1
                record_id = f"{record_id}-dup{index}"
                row["source_record_id"] = record_id[:120]
            seen_ids.add(record_id)
            if row["geometry_type"] == "LineString" and "-part" in record_id:
                exploded_lines += 1
            if not row["source_geometry"].is_valid:
                repaired_geometries += 1
            parsed.append(row)

    if missing_ids:
        summary.warnings.append(
            f"{missing_ids} source features lacked OBJECTID; synthetic stable ids were used and "
            "the original attributes were preserved."
        )
    if duplicate_ids:
        summary.warnings.append(
            f"{duplicate_ids} duplicate source record ids were given a deterministic suffix."
        )
    if exploded_lines:
        summary.warnings.append(
            f"{exploded_lines} MultiLineString parts were stored as individual LineString rows."
        )
    if repaired_geometries:
        summary.warnings.append(
            f"{repaired_geometries} source geometries were invalid; the source geometry was retained "
            "and a repaired display geometry was stored separately."
        )
    summary.provenance["parsed_features"] = len(parsed)
    summary.provenance["validation_error_count"] = summary.records_failed

    if dry_run:
        summary.status = "validated" if summary.records_failed == 0 else "validation_failed"
        summary.provenance["dry_run_note"] = "No database rows were written."
        return summary
    if not parsed:
        raise DatasetValidationError(
            f"No valid features were found in the {definition.name} dataset"
        )

    source = await get_or_create_source(
        db,
        slug=definition.source_slug,
        name=definition.name,
        publisher="National Parks Board",
        dataset_id=definition.dataset_id,
        source_url=definition.source_url,
        license_name="Singapore Open Data Licence (data.gov.sg)",
        attribution=definition.attribution,
        description=definition.description,
        update_frequency=definition.update_frequency,
        is_official=True,
        limitations=definition.limitations,
        metadata={
            "coverage": "Singapore",
            "dataset_kind": definition.kind.value,
            "geometry_kind": definition.geometry_kind,
            "map_layer": definition.map_layer,
            "operational_routing": False,
        },
    )
    existing = (
        await db.execute(
            select(NparksReferenceVersion).where(
                NparksReferenceVersion.data_source_id == source.id,
                NparksReferenceVersion.version_label == label,
            )
        )
    ).scalar_one_or_none()
    if existing and existing.checksum == checksum:
        summary.records_created = 0
        summary.records_updated = existing.feature_count
        summary.warnings.append(
            "This exact dataset checksum is already imported. No duplicate version was created."
        )
        summary.provenance["duplicate_import"] = True
        summary.status = "succeeded"
        return summary
    if existing and existing.checksum != checksum:
        label = f"{label}-{checksum[:8]}"
        summary.version_label = label

    job = create_job(
        db,
        adapter="nparks_reference",
        data_source_id=source.id,
        version_label=label,
        checksum=checksum,
        triggered_by=triggered_by,
        provenance=summary.provenance,
    )
    await db.flush()
    version = NparksReferenceVersion(
        data_source_id=source.id,
        dataset_kind=definition.kind,
        version_label=label,
        source_dataset_version=dataset.dataset_version,
        retrieved_at=dataset.retrieved_at,
        checksum=checksum,
        status="importing",
        provenance=summary.provenance,
    )
    db.add(version)
    await db.flush()
    ingested_at = datetime.now(UTC)
    batch: list[NparksReferenceFeature] = []
    try:
        for item in parsed:
            batch.append(
                NparksReferenceFeature(
                    version_id=version.id,
                    dataset_kind=definition.kind,
                    source_record_id=item["source_record_id"],
                    name=item["name"],
                    geometry_type=item["geometry_type"],
                    description=item.get("description"),
                    park_name=item.get("park_name"),
                    feature_type=item.get("feature_type"),
                    road_name=item.get("road_name"),
                    habitat_type=item.get("habitat_type"),
                    region=item.get("region"),
                    hyperlink=item.get("hyperlink"),
                    more_info=item.get("more_info"),
                    path_width=item.get("path_width"),
                    allow_walking=item.get("allow_walking"),
                    allow_cycling=item.get("allow_cycling"),
                    allow_wheeling=item.get("allow_wheeling"),
                    allow_pmd=item.get("allow_pmd"),
                    is_nature_reserve=item.get("is_nature_reserve"),
                    label_lat=item["label_lat"],
                    label_lng=item["label_lng"],
                    source_attributes=item["source_attributes"],
                    source_geometry=from_shape(item["source_geometry"], srid=4326),
                    geom=from_shape(item["display_geometry"], srid=4326),
                    source_updated_at=item["source_updated_at"],
                    retrieved_at=dataset.retrieved_at,
                    ingested_at=ingested_at,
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
                sa.update(NparksReferenceVersion)
                .where(
                    NparksReferenceVersion.data_source_id == source.id,
                    NparksReferenceVersion.id != version.id,
                    NparksReferenceVersion.status == "active",
                )
                .values(status="superseded")
            )
        else:
            version.status = "partial"
            summary.warnings.append(
                "Some features failed validation. This version is not activated for display; fix "
                "the source and re-import."
            )
        finish_job(db, job, summary)
        await db.flush()
        return summary
    except Exception as exc:
        version.status = "failed"
        finish_job(db, job, summary, status="failed")
        summary.validation_errors.append({"error": f"import exception: {exc}"})
        raise
