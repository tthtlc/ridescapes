"""Shared ingestion primitives: downloads, validation, provenance and summaries."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import get_logger
from app.models.enums import ImportJobStatus
from app.models.network import DataImportJob, DataSource
from app.services.geo import haversine_m

logger = get_logger(__name__)


class DatasetValidationError(RuntimeError):
    pass


class DatasetUnavailableError(RuntimeError):
    pass


@dataclass
class DownloadedDataset:
    content: bytes
    source_url: str
    retrieved_at: datetime
    dataset_version: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ImportSummary:
    adapter: str
    source: str
    version_label: str | None
    checksum: str
    dry_run: bool
    records_total: int = 0
    records_created: int = 0
    records_updated: int = 0
    records_failed: int = 0
    validation_errors: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    provenance: dict[str, Any] = field(default_factory=dict)
    job_id: str | None = None
    status: str = "succeeded"

    def to_dict(self) -> dict[str, Any]:
        return {
            "adapter": self.adapter,
            "source": self.source,
            "version_label": self.version_label,
            "checksum": self.checksum,
            "dry_run": self.dry_run,
            "records_total": self.records_total,
            "records_created": self.records_created,
            "records_updated": self.records_updated,
            "records_failed": self.records_failed,
            "validation_errors": self.validation_errors[:100],
            "warnings": self.warnings[:100],
            "provenance": self.provenance,
            "job_id": self.job_id,
            "status": self.status,
        }


def checksum_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _read_local(path: str) -> bytes:
    file = Path(path)
    if not file.exists() or not file.is_file():
        raise DatasetUnavailableError(f"Dataset file not found: {path}")
    return file.read_bytes()


async def _http_get(url: str, *, timeout: float = 120.0) -> bytes:
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        response = await client.get(url, headers={"User-Agent": "RideScapes/1.0 (dataset ingestion)"})
        response.raise_for_status()
        return response.content


async def load_source(file_path: str | None = None, url: str | None = None) -> DownloadedDataset:
    now = datetime.now(UTC)
    if file_path:
        return DownloadedDataset(
            content=_read_local(file_path),
            source_url=Path(file_path).resolve().as_uri(),
            retrieved_at=now,
            dataset_version=None,
            metadata={"input": "local_file", "path": str(Path(file_path).resolve())},
        )
    if url:
        try:
            content = await _http_get(url)
        except httpx.HTTPError as exc:
            raise DatasetUnavailableError(f"Dataset download failed: {exc}") from exc
        return DownloadedDataset(
            content=content,
            source_url=url,
            retrieved_at=now,
            dataset_version=None,
            metadata={"input": "url"},
        )
    raise DatasetUnavailableError("No dataset file or URL supplied")


async def load_data_gov_sg(dataset_id: str) -> DownloadedDataset:
    """Download a data.gov.sg GeoJSON using the documented initiate/poll flow.

    Rate limits are respected with a single retry after a backoff. The service
    is not treated as permanently available; callers receive a concrete error
    and can fall back to a local fixture.
    """
    base = settings.data_gov_sg_base_url
    meta_url = f"https://api-production.data.gov.sg/v2/public/api/datasets/{dataset_id}/metadata"
    headers = {"User-Agent": "RideScapes/1.0 (dataset ingestion)"}
    if settings.data_gov_sg_api_key:
        headers["x-api-key"] = settings.data_gov_sg_api_key
    metadata: dict[str, Any] = {}
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            meta_response = await client.get(meta_url, headers=headers)
            if meta_response.status_code == 200:
                metadata = meta_response.json().get("data", {})
    except (httpx.HTTPError, ValueError):
        metadata = {}
    download_url = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{base}/datasets/{dataset_id}/initiate-download", headers=headers
                )
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise DatasetUnavailableError(f"data.gov.sg download initiation failed: {exc}") from exc
        if payload.get("code") == 24:
            await asyncio.sleep(12 + attempt * 5)
            continue
        data = payload.get("data") or {}
        download_url = data.get("url")
        if download_url:
            break
        error = payload.get("errorMsg") or "data.gov.sg did not return a download URL"
        raise DatasetUnavailableError(error)
    if not download_url:
        raise DatasetUnavailableError("data.gov.sg rate limit persisted; retry later or use a local fixture")
    try:
        content = await _http_get(download_url)
    except httpx.HTTPError as exc:
        raise DatasetUnavailableError(f"data.gov.sg file download failed: {exc}") from exc
    retrieved_at = datetime.now(UTC)
    dataset_version = metadata.get("lastUpdatedAt")
    return DownloadedDataset(
        content=content,
        source_url=metadata.get("sourceUrl")
        or f"https://data.gov.sg/datasets/{dataset_id}/view",
        retrieved_at=retrieved_at,
        dataset_version=dataset_version,
        metadata={
            "input": "data.gov.sg",
            "dataset_id": dataset_id,
            "name": metadata.get("name"),
            "managed_by": metadata.get("managedBy"),
            "last_updated_at": dataset_version,
            "dataset_size": metadata.get("datasetSize"),
        },
    )


def parse_geojson(content: bytes, *, max_features: int = 500_000) -> dict[str, Any]:
    try:
        payload = json.loads(content)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise DatasetValidationError(f"File is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict) or payload.get("type") != "FeatureCollection":
        raise DatasetValidationError("Expected a GeoJSON FeatureCollection")
    features = payload.get("features")
    if not isinstance(features, list):
        raise DatasetValidationError("GeoJSON features must be a list")
    if len(features) > max_features:
        raise DatasetValidationError(f"Dataset has {len(features)} features, above the safety limit")
    return payload


def parse_source_datetime(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        text = str(int(value))
        for fmt in ("%Y%m%d%H%M%S", "%Y%m%d"):
            try:
                return datetime.strptime(text, fmt).replace(tzinfo=UTC)
            except ValueError:
                continue
        return None
    text = str(value).strip()
    for fmt in ("%Y%m%d%H%M%S", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d", "%Y/%m/%d"):
        try:
            parsed = datetime.strptime(text, fmt)
            return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def geometry_parts(geometry: dict[str, Any]) -> list[tuple[str, list[Any]]]:
    """Explode MultiLineString/MultiPolygon so source geometry can be preserved per row."""
    geom_type = geometry.get("type")
    coords = geometry.get("coordinates")
    if geom_type in {"LineString", "Polygon"}:
        return [(geom_type, coords)]
    if geom_type == "MultiLineString":
        return [("LineString", part) for part in coords or []]
    if geom_type == "MultiPolygon":
        return [("Polygon", part) for part in coords or []]
    return []


def line_length_coords(coords: list[Any]) -> float:
    return sum(
        haversine_m(first[1], first[0], second[1], second[0])
        for first, second in zip(coords, coords[1:], strict=False)
    )


async def get_or_create_source(
    db: AsyncSession,
    *,
    slug: str,
    name: str,
    publisher: str,
    dataset_id: str | None,
    source_url: str | None,
    license_name: str | None,
    attribution: str | None,
    description: str | None,
    update_frequency: str | None,
    is_official: bool,
    limitations: str | None,
    metadata: dict[str, Any] | None = None,
) -> DataSource:
    source = (
        await db.execute(select(DataSource).where(DataSource.slug == slug))
    ).scalar_one_or_none()
    if source is None:
        source = DataSource(
            slug=slug,
            name=name,
            publisher=publisher,
            dataset_id=dataset_id,
            source_url=source_url,
            license=license_name,
            attribution=attribution,
            description=description,
            update_frequency=update_frequency,
            is_official=is_official,
            limitations=limitations,
            metadata_json=metadata or {},
        )
        db.add(source)
        await db.flush()
    else:
        source.name = name
        source.publisher = publisher
        source.dataset_id = dataset_id or source.dataset_id
        source.source_url = source_url or source.source_url
        source.license = license_name or source.license
        source.attribution = attribution or source.attribution
        source.limitations = limitations or source.limitations
        if metadata:
            source.metadata_json = {**(source.metadata_json or {}), **metadata}
    return source


def create_job(
    db: AsyncSession,
    *,
    adapter: str,
    data_source_id=None,
    version_label: str | None,
    checksum: str | None,
    triggered_by=None,
    provenance: dict[str, Any] | None = None,
) -> DataImportJob:
    job = DataImportJob(
        data_source_id=data_source_id,
        adapter=adapter,
        status=ImportJobStatus.running,
        version_label=version_label,
        checksum=checksum,
        started_at=datetime.now(UTC),
        provenance=provenance or {},
        triggered_by=triggered_by,
    )
    db.add(job)
    return job


def finish_job(
    db: AsyncSession,
    job: DataImportJob,
    summary: ImportSummary,
    *,
    status: ImportJobStatus | None = None,
) -> None:
    job.status = status or (
        ImportJobStatus.succeeded
        if summary.records_failed == 0
        else ImportJobStatus.partial
        if summary.records_created + summary.records_updated > 0
        else ImportJobStatus.failed
    )
    job.finished_at = datetime.now(UTC)
    job.records_total = summary.records_total
    job.records_created = summary.records_created
    job.records_updated = summary.records_updated
    job.records_failed = summary.records_failed
    job.validation_errors = summary.validation_errors[:100]
    job.provenance = {**(job.provenance or {}), **summary.provenance}
    summary.job_id = str(job.id)
    summary.status = job.status.value


def utc_iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def safe_json(value: Any) -> Any:
    """Convert source properties to JSON-safe values without changing meaning."""
    if isinstance(value, dict):
        return {str(key): safe_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [safe_json(item) for item in value]
    if isinstance(value, (datetime,)):
        return value.isoformat()
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)
