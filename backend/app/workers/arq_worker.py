"""Arq background worker: scheduled imports, notifications and geospatial/retention jobs."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from arq import cron
from arq.connections import RedisSettings
from sqlalchemy import delete, select, update

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.db.session import AsyncSessionLocal
from app.ingest.bicycle_parking import ingest_bicycle_parking
from app.ingest.cycling_paths import ingest_cycling_paths
from app.ingest.lamps import ingest_lamp_posts
from app.ingest.nparks_reference import ingest_nparks_dataset
from app.ingest.osm import ingest_osm_supplementary
from app.ingest.planned import ingest_hdb_under_construction
from app.ingest.uav_zones import ingest_uav_zones
from app.models.enums import ImportJobStatus, RouteStatus
from app.models.network import DataImportJob
from app.models.route import Route
from app.models.social import RideLocationShare
from app.models.user import LocationRecord, Notification, RefreshToken
from app.services.elevation import profile_for_route
from app.services.social import refresh_matches

logger = get_logger(__name__)


async def startup(ctx: dict) -> None:
    configure_logging()
    ctx["started_at"] = datetime.now(UTC)
    logger.info("worker_started", environment=settings.environment)


async def shutdown(ctx: dict) -> None:
    logger.info("worker_stopped")


async def run_dataset_import(
    ctx: dict,
    job_id: str,
    adapter: str,
    file_path: str | None,
    url: str | None,
    dry_run: bool = False,
    dataset_kind: str | None = None,
) -> dict:
    async with AsyncSessionLocal() as db:
        job = await db.get(DataImportJob, uuid.UUID(job_id))
        if job is None:
            logger.warning("import_job_missing", job_id=job_id)
            return {"status": "missing", "job_id": job_id}
        job.status = ImportJobStatus.running
        job.started_at = datetime.now(UTC)
        await db.commit()
        try:
            if adapter == "cycling_paths":
                summary = await ingest_cycling_paths(
                    db, file_path=file_path, url=url, dry_run=dry_run, triggered_by=job.triggered_by
                )
            elif adapter == "bicycle_parking":
                summary = await ingest_bicycle_parking(
                    db, file_path=file_path, url=url, dry_run=dry_run, triggered_by=job.triggered_by
                )
            elif adapter == "lamp_posts":
                summary = await ingest_lamp_posts(
                    db, file_path=file_path, url=url, dry_run=dry_run, triggered_by=job.triggered_by
                )
            elif adapter == "hdb_under_construction":
                summary = await ingest_hdb_under_construction(
                    db, file_path=file_path, url=url, dry_run=dry_run, triggered_by=job.triggered_by
                )
            elif adapter == "uav_zones":
                summary = await ingest_uav_zones(
                    db, file_path=file_path, url=url, dry_run=dry_run, triggered_by=job.triggered_by
                )
            elif adapter == "nparks_reference":
                if not dataset_kind:
                    raise ValueError("nparks_reference requires dataset_kind")
                summary = await ingest_nparks_dataset(
                    db,
                    dataset_kind,
                    file_path=file_path,
                    url=url,
                    dry_run=dry_run,
                    triggered_by=job.triggered_by,
                )
            elif adapter == "osm_supplementary":
                bbox = (job.provenance or {}).get("bbox")
                summary = await ingest_osm_supplementary(
                    db,
                    bbox=tuple(bbox) if bbox else None,
                    file_path=file_path,
                    url=url,
                    dry_run=dry_run,
                    triggered_by=job.triggered_by,
                )
            else:
                raise ValueError(f"Unknown adapter {adapter}")
            job.status = ImportJobStatus.succeeded if summary.records_failed == 0 else ImportJobStatus.partial
            job.finished_at = datetime.now(UTC)
            job.records_total = summary.records_total
            job.records_created = summary.records_created
            job.records_updated = summary.records_updated
            job.records_failed = summary.records_failed
            job.validation_errors = summary.validation_errors
            job.provenance = {**(job.provenance or {}), **summary.provenance}
            await db.commit()
            return summary.to_dict()
        except Exception as exc:
            await db.rollback()
            job = await db.get(DataImportJob, uuid.UUID(job_id))
            if job is not None:
                job.status = ImportJobStatus.failed
                job.finished_at = datetime.now(UTC)
                job.validation_errors = [*(job.validation_errors or []), {"error": str(exc)}][-50:]
                await db.commit()
            logger.exception("scheduled_import_failed", adapter=adapter)
            raise


async def scheduled_cycling_import(ctx: dict) -> None:
    async with AsyncSessionLocal() as db:
        summary = await ingest_cycling_paths(db)
        await db.commit()
        logger.info("scheduled_cycling_import", created=summary.records_created, failed=summary.records_failed)


async def scheduled_lamp_import(ctx: dict) -> None:
    async with AsyncSessionLocal() as db:
        summary = await ingest_lamp_posts(db)
        await db.commit()
        logger.info("scheduled_lamp_import", records=summary.records_total)


async def scheduled_hdb_import(ctx: dict) -> None:
    async with AsyncSessionLocal() as db:
        summary = await ingest_hdb_under_construction(db)
        await db.commit()
        logger.info("scheduled_hdb_import", records=summary.records_total)


async def expire_location_shares(ctx: dict) -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            update(RideLocationShare)
            .where(RideLocationShare.expires_at < datetime.now(UTC), RideLocationShare.sharing_enabled.is_(True))
            .values(sharing_enabled=False, precise_location=None)
        )
        await db.commit()
        logger.info("expire_location_shares", updated=result.rowcount or 0)


async def purge_expired_location_history(ctx: dict) -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(delete(LocationRecord).where(LocationRecord.expires_at < datetime.now(UTC)))
        await db.commit()
        logger.info("purge_location_history", deleted=result.rowcount or 0)


async def cleanup_tokens_and_notifications(ctx: dict) -> None:
    now = datetime.now(UTC)
    async with AsyncSessionLocal() as db:
        tokens = await db.execute(
            delete(RefreshToken).where(
                RefreshToken.expires_at < now - timedelta(days=30)
            )
        )
        notifications = await db.execute(
            delete(Notification).where(
                Notification.created_at < now - timedelta(days=180), Notification.read_at.is_not(None)
            )
        )
        await db.commit()
        logger.info(
            "cleanup_tokens_notifications",
            tokens_deleted=tokens.rowcount or 0,
            notifications_deleted=notifications.rowcount or 0,
        )


async def dispatch_pending_notifications(ctx: dict) -> None:
    """In-app notifications are immediately available; mark them dispatched.

    Email/push integrations are deliberately pluggable and disabled unless
    configured. No notification is sent without the relevant consent record.
    """
    async with AsyncSessionLocal() as db:
        rows = (
            await db.execute(
                select(Notification).where(Notification.sent_at.is_(None)).limit(200)
            )
        ).scalars().all()
        for notification in rows:
            notification.sent_at = datetime.now(UTC)
        await db.commit()
        logger.info("notifications_dispatched", count=len(rows))


async def refresh_all_ride_matches(ctx: dict) -> None:
    from app.models.user import RiderPreference

    async with AsyncSessionLocal() as db:
        users = (
            await db.execute(select(RiderPreference.user_id).limit(500))
        ).scalars().all()
        count = 0
        for user_id in users:
            from app.models.user import User

            user = await db.get(User, user_id)
            if user is not None and user.is_active:
                await refresh_matches(db, user)
                count += 1
        await db.commit()
        logger.info("ride_matches_refreshed", users=count)


async def recompute_missing_elevation_profiles(ctx: dict) -> None:
    async with AsyncSessionLocal() as db:
        routes = (
            await db.execute(
                select(Route).where(Route.status == RouteStatus.published).limit(5)
            )
        ).scalars().all()
        for route in routes:
            try:
                await profile_for_route(db, route)
                await db.commit()
            except Exception as exc:
                await db.rollback()
                logger.warning("elevation_recompute_failed", route_id=str(route.id), error=str(exc))


class WorkerSettings:
    functions = [
        run_dataset_import,
        expire_location_shares,
        purge_expired_location_history,
        cleanup_tokens_and_notifications,
        dispatch_pending_notifications,
        refresh_all_ride_matches,
        recompute_missing_elevation_profiles,
    ]
    cron_jobs = [
        cron(scheduled_cycling_import, weekday={0}, hour={3}, minute={15}, run_at_startup=False),
        cron(scheduled_lamp_import, day={1}, hour={3}, minute={30}, run_at_startup=False),
        cron(scheduled_hdb_import, day={15}, hour={3}, minute={45}, run_at_startup=False),
        cron(expire_location_shares, minute={0, 15, 30, 45}, run_at_startup=False),
        cron(purge_expired_location_history, hour={4}, minute={10}, run_at_startup=False),
        cron(cleanup_tokens_and_notifications, hour={4}, minute={20}, run_at_startup=False),
        cron(dispatch_pending_notifications, minute={5, 35}, run_at_startup=False),
        cron(refresh_all_ride_matches, hour={2}, minute={5}, run_at_startup=False),
        cron(recompute_missing_elevation_profiles, day={2}, hour={4}, minute={30}, run_at_startup=False),
    ]
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    max_jobs = 5
    job_timeout = 900
    keep_result = 3600
    on_startup = startup
    on_shutdown = shutdown
