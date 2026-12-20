"""Operator-facing database, storage and cache measurements.

Every probe is isolated: a failed metric must not abort the request
transaction or be reported as a zero. Missing values stay ``None`` with a
reason so the admin UI can say "unavailable" honestly.
"""

from __future__ import annotations

import asyncio
import shutil
from datetime import UTC, datetime
from typing import Any

from redis.exceptions import RedisError
from sqlalchemy import func, select, text

from app import __version__
from app.core.config import settings
from app.core.logging import get_logger
from app.core.redis import get_redis
from app.db.session import engine
from app.models.media import MediaAsset

logger = get_logger(__name__)

WARNING_PERCENT = 80.0
CRITICAL_PERCENT = 90.0
_TOP_TABLE_LIMIT = 8


def _status_for_percent(percent: float | None) -> str:
    if percent is None:
        return "unavailable"
    if percent >= CRITICAL_PERCENT:
        return "critical"
    if percent >= WARNING_PERCENT:
        return "warning"
    return "ok"


def _as_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _reason(exc: Exception) -> str:
    return str(exc)[:300] or type(exc).__name__


async def _scalar(sql: str, label: str, reasons: list[str]) -> Any | None:
    try:
        async with engine.connect() as conn:
            return (await conn.execute(text(sql))).scalar_one()
    except Exception as exc:  # Each probe is independently best-effort.
        logger.warning("system_metric_failed", metric=label, error=_reason(exc))
        reasons.append(f"{label}: {_reason(exc)}")
        return None


async def _rows(sql: str, label: str, reasons: list[str]) -> list[dict[str, Any]]:
    try:
        async with engine.connect() as conn:
            return [dict(row) for row in (await conn.execute(text(sql))).mappings().all()]
    except Exception as exc:
        logger.warning("system_metric_failed", metric=label, error=_reason(exc))
        reasons.append(f"{label}: {_reason(exc)}")
        return []


async def _database_metrics() -> dict[str, Any]:
    reasons: list[str] = []
    version = await _scalar("SELECT current_setting('server_version')", "PostgreSQL version", reasons)
    postgis = await _scalar("SELECT PostGIS_Version()", "PostGIS version", reasons)
    size_bytes = await _scalar(
        "SELECT pg_database_size(current_database())", "database size", reasons
    )
    max_connections = await _scalar(
        "SELECT current_setting('max_connections')::int", "max connections", reasons
    )

    connection_totals = await _rows(
        """
        SELECT
            count(*) AS total,
            count(*) FILTER (WHERE state = 'active') AS active,
            count(*) FILTER (WHERE state = 'idle') AS idle
        FROM pg_stat_activity
        WHERE datname = current_database()
        """,
        "connection counts",
        reasons,
    )
    total = active = idle = None
    if connection_totals:
        total = _as_int(connection_totals[0].get("total"))
        active = _as_int(connection_totals[0].get("active"))
        idle = _as_int(connection_totals[0].get("idle"))
    max_value = _as_int(max_connections)
    percent_used = (
        round(total / max_value * 100, 1)
        if total is not None and max_value not in (None, 0)
        else None
    )

    table_rows = await _rows(
        f"""
        SELECT c.relname AS name, pg_total_relation_size(c.oid) AS bytes
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public'
          AND c.relkind = 'r'
          AND c.relname <> 'spatial_ref_sys'
        ORDER BY pg_total_relation_size(c.oid) DESC
        LIMIT {_TOP_TABLE_LIMIT}
        """,
        "top tables",
        reasons,
    )
    top_tables = [
        {"name": row["name"], "bytes": _as_int(row.get("bytes"))}
        for row in table_rows
        if row.get("name")
    ]

    if size_bytes is None and version is None and postgis is None:
        status = "unavailable"
    elif reasons:
        status = "degraded"
    else:
        status = "ok"

    return {
        "status": status,
        "version": version,
        "postgis_version": postgis,
        "size_bytes": _as_int(size_bytes),
        "connections": {
            "total": total,
            "active": active,
            "idle": idle,
            "max": max_value,
            "percent_used": percent_used,
        },
        "top_tables": top_tables,
        "reason": "; ".join(reasons) or None,
        "note": (
            "PostgreSQL reports allocated database size, not remaining capacity. "
            "Connection counts include this admin request."
        ),
    }


async def _media_totals() -> tuple[int | None, int | None, str | None]:
    try:
        async with engine.connect() as conn:
            row = (
                await conn.execute(
                    select(
                        func.count(MediaAsset.id),
                        func.coalesce(func.sum(MediaAsset.byte_size), 0),
                    ).where(MediaAsset.deleted_at.is_(None))
                )
            ).one()
        return _as_int(row[0]) or 0, _as_int(row[1]) or 0, None
    except Exception as exc:
        logger.warning("system_metric_failed", metric="media totals", error=_reason(exc))
        return None, None, f"tracked media totals: {_reason(exc)}"


async def _storage_metrics(
    tracked_count: int | None, tracked_bytes: int | None, media_reason: str | None
) -> dict[str, Any]:
    reasons: list[str] = []
    if media_reason:
        reasons.append(media_reason)

    storage: dict[str, Any] = {
        "backend": settings.media_storage,
        "available": False,
        "path": str(settings.media_path),
        "total_bytes": None,
        "used_bytes": None,
        "free_bytes": None,
        "percent_used": None,
        "status": "unavailable",
        "tracked_asset_count": tracked_count,
        "tracked_asset_bytes": tracked_bytes,
        "reason": None,
        "note": (
            "Usage is for the filesystem backing the configured media directory. "
            "It can include other data on the same filesystem and is not a per-volume quota."
        ),
    }

    if settings.media_storage == "s3":
        reasons.append("S3 media storage is configured; local disk usage does not describe media capacity.")
    else:
        try:
            usage = await asyncio.to_thread(shutil.disk_usage, str(settings.media_path))
        except OSError as exc:
            reasons.append(f"local media directory unavailable: {_reason(exc)}")
        else:
            percent = round(usage.used / usage.total * 100, 1) if usage.total else None
            storage.update(
                {
                    "available": True,
                    "total_bytes": int(usage.total),
                    "used_bytes": int(usage.used),
                    "free_bytes": int(usage.free),
                    "percent_used": percent,
                    "status": _status_for_percent(percent),
                }
            )

    storage["reason"] = "; ".join(reasons) or None
    return storage


async def _redis_metrics() -> dict[str, Any]:
    metrics: dict[str, Any] = {
        "status": "unavailable",
        "backend": "in_process_fallback",
        "version": None,
        "used_memory_bytes": None,
        "maxmemory_bytes": None,
        "connected_clients": None,
        "keys": None,
        "reason": "Redis is unavailable; rate limiting falls back to per-process memory.",
    }
    redis = await get_redis()
    if redis is None:
        return metrics

    try:
        memory = await redis.info("memory")
        clients = await redis.info("clients")
        server = await redis.info("server")
        keys = await redis.dbsize()
    except (RedisError, TypeError, ValueError) as exc:
        metrics["reason"] = f"Redis metrics unavailable: {_reason(exc)}"
        return metrics

    metrics.update(
        {
            "status": "ok",
            "backend": "redis",
            "version": server.get("redis_version"),
            "used_memory_bytes": _as_int(memory.get("used_memory")),
            "maxmemory_bytes": _as_int(memory.get("maxmemory")),
            "connected_clients": _as_int(clients.get("connected_clients")),
            "keys": _as_int(keys),
            "reason": None,
        }
    )
    return metrics


async def collect_system_status() -> dict[str, Any]:
    database = await _database_metrics()
    tracked_count, tracked_bytes, media_reason = await _media_totals()
    storage = await _storage_metrics(tracked_count, tracked_bytes, media_reason)
    redis = await _redis_metrics()
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "database": database,
        "storage": storage,
        "redis": redis,
        "services": {
            "environment": settings.environment,
            "api_version": __version__,
            "media_storage": settings.media_storage,
            "demo_mode": settings.demo_mode,
            "rate_limit_enabled": settings.rate_limit_enabled,
        },
    }
