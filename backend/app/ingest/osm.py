"""OpenStreetMap supplementary ingestion via Overpass.

Street lamps are stored in the same table as LTA lamps but under a different
data source and ``source_variant``. They are never merged. Missing OSM tags are
recorded as absent/unknown, never as negative evidence.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime

import httpx
from geoalchemy2.shape import from_shape
from shapely.geometry import Point
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ingest.base import (
    DatasetUnavailableError,
    DatasetValidationError,
    ImportSummary,
    checksum_bytes,
    create_job,
    finish_job,
    get_or_create_source,
    safe_json,
)
from app.models.enums import ViewpointStatus
from app.models.experience import Viewpoint
from app.models.network import LampPost

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
SOURCE_SLUG = "osm_supplementary"
SOURCE_VARIANT = "osm_street_lamp"
ATTRIBUTION = "© OpenStreetMap contributors, ODbL 1.0."
LIMITATIONS = (
    "OpenStreetMap is crowd-sourced and incomplete. Missing tags mean unknown, not negative. "
    "OSM lamps are not merged with LTA lamp data. OSM viewpoints are drafts requiring editorial review."
)


def _overpass_query(bbox: tuple[float, float, float, float], limit: int) -> str:
    minx, miny, maxx, maxy = bbox
    return f"""
[out:json][timeout:90];
(
  node["highway"="street_lamp"]({miny},{minx},{maxy},{maxx});
  node["tourism"="viewpoint"]({miny},{minx},{maxy},{maxx});
);
out body {limit};
""".strip()


async def _fetch_overpass(bbox: tuple[float, float, float, float], limit: int) -> tuple[dict, str]:
    query = _overpass_query(bbox, limit)
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                OVERPASS_URL,
                data={"data": query},
                headers={"User-Agent": "RideScapes/1.0 (supplementary OSM ingestion; contact: ops@example.invalid)"},
            )
            response.raise_for_status()
            return response.json(), OVERPASS_URL
    except (httpx.HTTPError, ValueError) as exc:
        raise DatasetUnavailableError(f"Overpass request failed: {exc}") from exc


async def ingest_osm_supplementary(
    db: AsyncSession,
    *,
    bbox: tuple[float, float, float, float] | None = None,
    file_path: str | None = None,
    url: str | None = None,
    dry_run: bool = False,
    limit: int = 20000,
    triggered_by=None,
) -> ImportSummary:
    raw_bytes: bytes
    if file_path:
        with open(file_path, "rb") as handle:
            raw_bytes = handle.read()
        source_url = f"file://{file_path}"
    elif url:
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                raw_bytes = response.content
        except httpx.HTTPError as exc:
            raise DatasetUnavailableError(f"OSM file download failed: {exc}") from exc
        source_url = url
    else:
        if bbox is None:
            raise DatasetUnavailableError("OSM ingestion needs a bbox or a file/URL")
        payload, source_url = await _fetch_overpass(bbox, limit)
        raw_bytes = json.dumps(payload).encode()
    try:
        payload = json.loads(raw_bytes)
    except (ValueError, UnicodeDecodeError) as exc:
        raise DatasetValidationError(f"OSM payload is not valid JSON: {exc}") from exc
    elements = payload.get("elements", [])
    checksum = checksum_bytes(raw_bytes)
    label = f"OSM-{datetime.now(UTC).strftime('%Y%m%d')}-{checksum[:8]}"
    summary = ImportSummary(
        adapter="osm_supplementary",
        source=source_url,
        version_label=label,
        checksum=checksum,
        dry_run=dry_run,
        records_total=len(elements),
        provenance={
            "input": "Overpass API" if bbox else "file/url",
            "bbox": list(bbox) if bbox else None,
            "retrieved_at": datetime.now(UTC).isoformat(),
            "attribution": ATTRIBUTION,
            "license": "ODbL 1.0",
            "missing_tags_are_unknown": True,
            "lamp_sources_not_merged": True,
        },
    )
    lamp_rows = []
    viewpoint_count = 0
    for element in elements:
        tags = element.get("tags") or {}
        element_type = element.get("type")
        element_id = element.get("id")
        if element_type != "node" or element_id is None:
            continue
        lat, lng = element.get("lat"), element.get("lon")
        if lat is None or lng is None:
            continue
        if tags.get("highway") == "street_lamp":
            lamp_rows.append(
                {
                    "id": uuid.uuid4(),
                    "source_record_id": f"osm-node-{element_id}",
                    "source_variant": SOURCE_VARIANT,
                    "location": from_shape(Point(float(lng), float(lat)), srid=4326),
                    "source_attributes": safe_json(tags),
                    "source_updated_at": None,
                    "version_label": label,
                    "ingested_at": datetime.now(UTC),
                }
            )
        elif tags.get("tourism") == "viewpoint":
            viewpoint_count += 1
            if not dry_run:
                slug = f"osm-viewpoint-{element_id}"
                exists = (
                    await db.execute(select(Viewpoint.id).where(Viewpoint.slug == slug))
                ).scalar_one_or_none()
                if exists is None:
                    db.add(
                        Viewpoint(
                            slug=slug,
                            name=tags.get("name") or "OpenStreetMap viewpoint",
                            description=(
                                tags.get("description")
                                or "Draft viewpoint imported from OpenStreetMap. Needs editorial review."
                            ),
                            themes=["osm"],
                            subject_tags=[value for key, value in tags.items() if key in {"tourism", "view", "name"}],
                            location=from_shape(Point(float(lng), float(lat)), srid=4326),
                            access_hours={"raw_osm_opening_hours": tags.get("opening_hours")}
                            if tags.get("opening_hours")
                            else {},
                            photography_permissions=(
                                "Unknown. OSM tags are incomplete; review local rules, private-property boundaries "
                                "and photography permissions before publishing."
                            ),
                            drone_notes="Unknown. Check CAAS and landowner rules; do not fly a drone without approval.",
                            tripod_notes="Unknown. Check venue rules and whether a tripod would block a path.",
                            private_property_notes="Unknown. Do not trespass; verify public access.",
                            safety_notes="Draft import; a reviewer must check the stopping point and access.",
                            status=ViewpointStatus.draft,
                            source_url=f"https://www.openstreetmap.org/node/{element_id}",
                            source_attribution=ATTRIBUTION,
                            evidence_status="not_reviewed",
                        )
                    )
                    await db.flush()
    summary.provenance["lamp_features"] = len(lamp_rows)
    summary.provenance["viewpoint_features"] = viewpoint_count
    if dry_run:
        summary.status = "validated"
        summary.provenance["dry_run_note"] = "No database rows were written."
        return summary

    source = await get_or_create_source(
        db,
        slug=SOURCE_SLUG,
        name="OpenStreetMap supplementary features",
        publisher="OpenStreetMap contributors",
        dataset_id=None,
        source_url="https://www.openstreetmap.org/",
        license_name="ODbL 1.0",
        attribution=ATTRIBUTION,
        description="Supplementary street lamps and draft viewpoints from OpenStreetMap.",
        update_frequency="Continuous; imported on demand",
        is_official=False,
        limitations=LIMITATIONS,
        metadata={"lamp_source_variant": SOURCE_VARIANT, "not_merged_with_lta": True},
    )
    job = create_job(
        db,
        adapter="osm_supplementary",
        data_source_id=source.id,
        version_label=label,
        checksum=checksum,
        triggered_by=triggered_by,
        provenance=summary.provenance,
    )
    await db.flush()
    try:
        if lamp_rows:
            existing = int(
                (
                    await db.execute(
                        select(func.count(LampPost.id)).where(LampPost.data_source_id == source.id)
                    )
                ).scalar_one()
            )
            for start in range(0, len(lamp_rows), 2000):
                chunk = [{**row, "data_source_id": source.id} for row in lamp_rows[start : start + 2000]]
                statement = pg_insert(LampPost).values(chunk)
                statement = statement.on_conflict_do_update(
                    index_elements=[LampPost.data_source_id, LampPost.source_record_id],
                    set_={
                        "location": statement.excluded.location,
                        "source_attributes": statement.excluded.source_attributes,
                        "version_label": statement.excluded.version_label,
                        "ingested_at": statement.excluded.ingested_at,
                    },
                )
                await db.execute(statement)
            summary.records_created = len(lamp_rows) - min(existing, len(lamp_rows))
        summary.records_updated = viewpoint_count
        finish_job(db, job, summary)
        await db.flush()
        return summary
    except Exception as exc:
        finish_job(db, job, summary, status="failed")
        summary.validation_errors.append({"error": f"import exception: {exc}"})
        raise
