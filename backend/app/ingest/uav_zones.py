"""Unmanned-aircraft flying-zone ingestion.

Input is a normalized GeoJSON snapshot produced by
``scripts/build_uav_fixture.py``. Each feature names its publisher through
``source_slug``; the adapter keeps one immutable snapshot version per
publisher and retains both the source geometry and the validated display
geometry.

The layer is a planning aid. It is not exhaustive, not a permit and not legal
advice; OneMap's Drone Query is the authoritative check before flying.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import sqlalchemy as sa
from geoalchemy2.shape import from_shape
from shapely.geometry import MultiPolygon, Point, Polygon, shape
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
    load_source,
    parse_geojson,
    parse_source_datetime,
    safe_json,
)
from app.models.enums import UavRestrictionStatus, UavZoneKind
from app.models.uav import UavFlyingZone, UavZoneVersion

ONEMAP_DRONE_URL = "https://www.onemap.gov.sg/droneQuery"
CAAS_NO_FLY_URL = "https://www.caas.gov.sg/unmanned-aircraft/no-fly-zones-and-ua-flying-areas/"
CAAS_AIP_URL = (
    "https://aim-sg.caas.gov.sg/aim-content/uploads/aip/17-SEP-2026/AIP/"
    "2026-09-03-000000/pdf/SG-ENR-5.5.pdf"
)
NPARKS_DATASET_ID = "d_15457a8f67905fb6ed890fca2ebac5f7"
NPARKS_URL = f"https://data.gov.sg/datasets/{NPARKS_DATASET_ID}/view"

SINGAPORE_BOUNDS = (1.10, 1.55, 103.55, 104.20)  # lat south/north, lng west/east

SOURCE_DEFINITIONS: dict[str, dict[str, Any]] = {
    "caas_uav_zone_layers": {
        "name": "CAAS unmanned aircraft flying areas and airspace restrictions",
        "publisher": "Civil Aviation Authority of Singapore",
        "dataset_id": "onemap_drone_query_caas",
        "source_url": ONEMAP_DRONE_URL,
        "license": "OneMap/CAAS website terms; Singapore Government data",
        "attribution": (
            "Contains information from the OneMap Drone Query layers published by the Civil "
            "Aviation Authority of Singapore; OneMap © Singapore Land Authority. UAFA boundaries "
            "from CAAS AIP ENR 5.5."
        ),
        "description": (
            "Designated Unmanned Aircraft Flying Areas, 5 km aerodrome proximity areas, and "
            "prohibited, restricted, danger and temporary restricted areas shown in the OneMap "
            "Drone Query tool."
        ),
        "update_frequency": "Event-driven; temporary restrictions can change at any time",
        "limitations": (
            "Point-in-time snapshot of a session-gated OneMap tool, not a documented bulk data feed. "
            "Not exhaustive, not a permit and not legal advice. Temporary restrictions change; "
            "OneMap Drone Query is the authoritative check before every flight."
        ),
        "metadata": {
            "access_method": "snapshot of OneMap Drone Query theme layers",
            "authoritative_check": ONEMAP_DRONE_URL,
            "caas_reference": CAAS_NO_FLY_URL,
            "aip_uafa_reference": CAAS_AIP_URL,
        },
    },
    "nparks_uav_prohibited": {
        "name": "Prohibited Drone flying areas at NParks Nature Reserves, Nature Parks and Gardens",
        "publisher": "National Parks Board",
        "dataset_id": NPARKS_DATASET_ID,
        "source_url": NPARKS_URL,
        "license": "Singapore Open Data Licence (data.gov.sg)",
        "attribution": (
            "Contains information from the NParks prohibited drone flying areas dataset, National "
            "Parks Board, via data.gov.sg."
        ),
        "description": (
            "Boundaries of NParks nature reserves, nature parks and gardens where drone flying is "
            "prohibited."
        ),
        "update_frequency": "Published snapshot; source last updated 2026-10-29",
        "limitations": (
            "A mapped park boundary is not a field inspection and park rules can change. Absence "
            "of a park from this dataset is not evidence that flying is allowed."
        ),
        "metadata": {
            "dataset_url": NPARKS_URL,
            "open_data_licence": True,
        },
    },
    "mha_uav_protected": {
        "name": "Protected Areas under the Air Navigation Act",
        "publisher": "Ministry of Home Affairs",
        "dataset_id": "onemap_drone_query_mha",
        "source_url": ONEMAP_DRONE_URL,
        "license": "OneMap/MHA website terms; Singapore Government data",
        "attribution": (
            "Contains information from the OneMap Drone Query protected-areas layer published by "
            "the Ministry of Home Affairs; OneMap © Singapore Land Authority."
        ),
        "description": "Protected areas mapped by MHA for unmanned-aircraft restrictions.",
        "update_frequency": "Event-driven",
        "limitations": (
            "Point-in-time snapshot of a session-gated OneMap tool. Protected-area rules are set "
            "by law and can change; check OneMap and the current Act before operating."
        ),
        "metadata": {
            "access_method": "snapshot of OneMap Drone Query protected-areas layer",
            "authoritative_check": ONEMAP_DRONE_URL,
        },
    },
}


def _repair_geometry(geometry: Any) -> Any | None:
    """Return a valid Polygon/MultiPolygon/Point suitable for display."""
    if geometry.is_empty:
        return None
    if isinstance(geometry, (Point, Polygon, MultiPolygon)) and geometry.is_valid:
        return geometry
    try:
        repaired = make_valid(geometry)
    except Exception:
        return None
    if isinstance(repaired, (Point, Polygon, MultiPolygon)) and repaired.is_valid and not repaired.is_empty:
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
    south, north, west, east = SINGAPORE_BOUNDS
    min_lng, min_lat, max_lng, max_lat = geometry.bounds
    return south <= min_lat and max_lat <= north and west <= min_lng and max_lng <= east


def _optional_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _optional_int(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def parse_uav_zone_feature(
    feature: dict[str, Any], index: int
) -> tuple[dict[str, Any] | None, str | None]:
    """Normalize one GeoJSON feature into a row payload."""
    properties = feature.get("properties") or {}
    geometry_payload = feature.get("geometry") or {}
    source_slug = str(properties.get("source_slug") or "").strip()
    if source_slug not in SOURCE_DEFINITIONS:
        return None, f"unknown source_slug {source_slug!r}"
    try:
        zone_kind = UavZoneKind(str(properties.get("zone_kind") or ""))
    except ValueError:
        return None, f"unknown zone_kind {properties.get('zone_kind')!r}"
    try:
        restriction_status = UavRestrictionStatus(str(properties.get("restriction_status") or ""))
    except ValueError:
        return None, f"unknown restriction_status {properties.get('restriction_status')!r}"
    source_record_id = str(properties.get("source_record_id") or "").strip()
    name = str(properties.get("name") or "").strip()
    authority = str(properties.get("authority") or "").strip()
    if not source_record_id or not name or not authority:
        return None, "source_record_id, name and authority are required"
    try:
        source_geometry = shape(geometry_payload)
    except (TypeError, ValueError, AttributeError) as exc:
        return None, f"invalid GeoJSON geometry: {exc}"
    if not isinstance(source_geometry, (Point, Polygon, MultiPolygon)):
        return None, f"unsupported geometry type {source_geometry.geom_type!r}"
    if source_geometry.is_empty:
        return None, "empty geometry"
    if not _within_bounds(source_geometry):
        return None, "geometry outside the Singapore mapping bounds"
    display_geometry = _repair_geometry(source_geometry)
    if display_geometry is None:
        return None, "geometry could not be repaired into a polygon or point"

    label_lat = _optional_float(properties.get("label_lat"))
    label_lng = _optional_float(properties.get("label_lng"))
    if label_lat is None or label_lng is None:
        representative = display_geometry.representative_point()
        label_lat, label_lng = representative.y, representative.x

    return {
        "source_slug": source_slug,
        "source_record_id": source_record_id,
        "name": name[:240],
        "zone_kind": zone_kind.value,
        "restriction_status": restriction_status.value,
        "authority": authority[:200],
        "description": str(properties.get("description") or "").strip() or None,
        "restriction_text": str(properties.get("restriction_text") or "").strip() or None,
        "altitude_limit_ft": _optional_int(properties.get("altitude_limit_ft")),
        "source_url": str(properties.get("source_url") or "").strip() or None,
        "source_layer": str(properties.get("source_layer") or "").strip() or None,
        "effective_from": parse_source_datetime(properties.get("effective_from")),
        "effective_to": parse_source_datetime(properties.get("effective_to")),
        "source_updated_at": parse_source_datetime(properties.get("source_updated_at")),
        "label_lat": label_lat,
        "label_lng": label_lng,
        "notes": str(properties.get("notes") or "").strip() or None,
        "source_attributes": safe_json(properties.get("source_attributes") or {}),
        "source_geometry": source_geometry,
        "display_geometry": display_geometry,
    }, None


def _fixture_provenance(file_path: str | None) -> dict[str, Any] | None:
    if not file_path:
        return None
    provenance_path = Path(f"{file_path}.provenance.json")
    if not provenance_path.exists():
        return None
    try:
        import json

        return json.loads(provenance_path.read_text())
    except (OSError, ValueError):
        return None


async def ingest_uav_zones(
    db: AsyncSession,
    *,
    file_path: str | None = None,
    url: str | None = None,
    version_label: str | None = None,
    dry_run: bool = False,
    triggered_by=None,
) -> ImportSummary:
    if not file_path and not url:
        raise DatasetValidationError(
            "A normalized UAV-zone GeoJSON file or URL is required. "
            "Build the fixture with scripts/build_uav_fixture.py."
        )
    dataset = await load_source(file_path=file_path, url=url)
    checksum = checksum_bytes(dataset.content)
    label = version_label or f"UAV-{datetime.now(UTC).strftime('%Y%m%d')}-{checksum[:8]}"
    payload = parse_geojson(dataset.content)
    summary = ImportSummary(
        adapter="uav_zones",
        source=dataset.source_url,
        version_label=label,
        checksum=checksum,
        dry_run=dry_run,
        records_total=len(payload["features"]),
        provenance={
            "normalized_fixture": True,
            "source_attributes_preserved": True,
            "source_and_display_geometry_stored_separately": True,
            "authoritative_check": ONEMAP_DRONE_URL,
            "attribution": (
                "OneMap © Singapore Land Authority; CAAS AIP ENR 5.5; NParks via data.gov.sg; "
                "MHA protected-areas layer."
            ),
            "fixture_provenance": _fixture_provenance(file_path),
        },
    )

    grouped: dict[str, list[dict[str, Any]]] = {slug: [] for slug in SOURCE_DEFINITIONS}
    failed_by_source: dict[str, int] = {slug: 0 for slug in SOURCE_DEFINITIONS}
    seen: set[tuple[str, str]] = set()
    for index, feature in enumerate(payload["features"]):
        parsed, error = parse_uav_zone_feature(feature, index)
        if parsed is None:
            summary.records_failed += 1
            raw_slug = str((feature.get("properties") or {}).get("source_slug") or "")
            if raw_slug in failed_by_source:
                failed_by_source[raw_slug] += 1
            if len(summary.validation_errors) < 80:
                summary.validation_errors.append({"feature_index": index, "error": error})
            continue
        key = (parsed["source_slug"], parsed["source_record_id"])
        if key in seen:
            summary.records_failed += 1
            if len(summary.validation_errors) < 80:
                summary.validation_errors.append(
                    {"feature_index": index, "error": f"duplicate source record {key}"}
                )
            continue
        seen.add(key)
        grouped[parsed["source_slug"]].append(parsed)

    summary.provenance["parsed_features_by_source"] = {
        slug: len(items) for slug, items in grouped.items()
    }
    if dry_run:
        summary.status = "validated" if summary.records_failed == 0 else "validation_failed"
        summary.provenance["dry_run_note"] = "No database rows were written."
        return summary

    if not any(grouped.values()):
        raise DatasetValidationError("No valid UAV-zone features were found")
    retrieved_at = dataset.retrieved_at
    ingested_at = datetime.now(UTC)
    sources: dict[str, Any] = {}
    for slug in grouped:
        if not grouped[slug]:
            continue
        definition = SOURCE_DEFINITIONS[slug]
        sources[slug] = await get_or_create_source(
            db,
            slug=slug,
            name=definition["name"],
            publisher=definition["publisher"],
            dataset_id=definition["dataset_id"],
            source_url=definition["source_url"],
            license_name=definition["license"],
            attribution=definition["attribution"],
            description=definition["description"],
            update_frequency=definition["update_frequency"],
            is_official=True,
            limitations=definition["limitations"],
            metadata={**definition["metadata"], "normalized_fixture": True},
        )
    primary_slug = (
        "caas_uav_zone_layers"
        if "caas_uav_zone_layers" in sources
        else sorted(sources)[0]
    )
    job = create_job(
        db,
        adapter="uav_zones",
        data_source_id=sources[primary_slug].id,
        version_label=label,
        checksum=checksum,
        triggered_by=triggered_by,
        provenance=summary.provenance,
    )
    await db.flush()

    created_total = 0
    skipped_total = 0
    per_source: dict[str, Any] = {}
    try:
        for slug, rows in grouped.items():
            if not rows:
                continue
            source = sources[slug]
            source_label = label
            existing = (
                await db.execute(
                    select(UavZoneVersion).where(
                        UavZoneVersion.data_source_id == source.id,
                        UavZoneVersion.version_label == source_label,
                    )
                )
            ).scalar_one_or_none()
            if existing is not None and existing.checksum == checksum:
                skipped_total += existing.feature_count or len(rows)
                per_source[slug] = {
                    "status": "skipped_duplicate",
                    "feature_count": existing.feature_count,
                    "version_label": existing.version_label,
                }
                summary.warnings.append(
                    f"{definition_name(slug)}: this exact checksum is already imported."
                )
                continue
            if existing is not None and existing.checksum != checksum:
                source_label = f"{label}-{checksum[:8]}"
            version = UavZoneVersion(
                data_source_id=source.id,
                version_label=source_label,
                source_dataset_version=dataset.dataset_version,
                retrieved_at=retrieved_at,
                checksum=checksum,
                status="importing",
                provenance={
                    **summary.provenance,
                    "source_slug": slug,
                    "publisher": SOURCE_DEFINITIONS[slug]["publisher"],
                },
            )
            db.add(version)
            await db.flush()
            batch: list[UavFlyingZone] = []
            for row in rows:
                batch.append(
                    UavFlyingZone(
                        version_id=version.id,
                        source_record_id=row["source_record_id"],
                        name=row["name"],
                        zone_kind=row["zone_kind"],
                        restriction_status=row["restriction_status"],
                        authority=row["authority"],
                        description=row["description"],
                        restriction_text=row["restriction_text"],
                        altitude_limit_ft=row["altitude_limit_ft"],
                        source_url=row["source_url"],
                        source_layer=row["source_layer"],
                        effective_from=row["effective_from"],
                        effective_to=row["effective_to"],
                        source_updated_at=row["source_updated_at"],
                        label_lat=row["label_lat"],
                        label_lng=row["label_lng"],
                        notes=row["notes"],
                        is_official=True,
                        source_attributes=row["source_attributes"],
                        source_geometry=from_shape(row["source_geometry"], srid=4326),
                        geom=from_shape(row["display_geometry"], srid=4326),
                        retrieved_at=retrieved_at,
                        ingested_at=ingested_at,
                    )
                )
            db.add_all(batch)
            await db.flush()
            version.feature_count = len(batch)
            if failed_by_source.get(slug, 0):
                version.status = "partial"
                summary.warnings.append(
                    f"{definition_name(slug)}: {failed_by_source[slug]} feature(s) failed validation; "
                    "this snapshot is not active."
                )
            else:
                version.status = "active"
                await db.execute(
                    sa.update(UavZoneVersion)
                    .where(
                        UavZoneVersion.data_source_id == source.id,
                        UavZoneVersion.id != version.id,
                        UavZoneVersion.status == "active",
                    )
                    .values(status="superseded")
                )
            created_total += len(batch)
            per_source[slug] = {
                "status": version.status,
                "feature_count": len(batch),
                "version_label": source_label,
            }
        summary.records_created = created_total
        summary.records_updated = skipped_total
        summary.provenance["per_source"] = per_source
        finish_job(db, job, summary)
        await db.flush()
        return summary
    except Exception as exc:
        finish_job(db, job, summary, status="failed")
        summary.validation_errors.append({"error": f"import exception: {exc}"})
        raise


def definition_name(slug: str) -> str:
    return str(SOURCE_DEFINITIONS[slug]["name"])
