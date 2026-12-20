"""Administrator overview, user roles, ingestion jobs, data sources and audit log."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_admin
from app.core.errors import AppError
from app.core.presence import ONLINE_WINDOW_MINUTES
from app.db.session import get_db
from app.models.enums import (
    ObservationReviewStatus,
    ReportStatus,
    RouteStatus,
    UserRole,
)
from app.models.experience import HeritageStop, NatureObservation
from app.models.moderation import AuditEvent, Report
from app.models.network import DataImportJob, DataSource
from app.models.route import Route
from app.models.user import RefreshToken, User
from app.services.audit import record_audit
from app.services.auth_tokens import revoke_all_sessions
from app.services.system_status import collect_system_status

router = APIRouter(prefix="/admin", tags=["Administration"])


class AdminUserUpdate(BaseModel):
    role: UserRole | None = None
    is_active: bool | None = None
    note: str | None = Field(default=None, max_length=1000)


class ImportTrigger(BaseModel):
    adapter: str = Field(
        description=(
            "cycling_paths | bicycle_parking | lamp_posts | uav_zones | hdb_under_construction | "
            "ura_planning | osm_supplementary | nparks_reference"
        )
    )
    dataset_kind: str | None = Field(
        default=None,
        description=(
            "Required for nparks_reference: parks_and_nature_reserves | nature_playgardens | "
            "community_gardens | nparks_tracks | heritage_road_green_buffers | "
            "coastal_marine_habitat | tree_conservation_areas | heritage_trees"
        ),
    )
    file_path: str | None = None
    url: str | None = None
    dry_run: bool = True


@router.get("/overview")
async def admin_overview(db: AsyncSession = Depends(get_db), admin: User = Depends(get_admin)):
    async def count(model, *conditions) -> int:
        return int((await db.execute(select(func.count()).select_from(model).where(*conditions))).scalar_one())

    return {
        "users": {
            "total": await count(User),
            "active": await count(User, User.is_active.is_(True)),
            "ride_leaders": await count(User, User.role == UserRole.ride_leader),
            "moderators": await count(User, User.role == UserRole.moderator),
        },
        "content": {
            "published_routes": await count(Route, Route.status == RouteStatus.published, Route.deleted_at.is_(None)),
            "draft_routes": await count(Route, Route.status == RouteStatus.draft, Route.deleted_at.is_(None)),
            "heritage_stops_in_review": await count(HeritageStop, HeritageStop.review_status == "in_review"),
        },
        "moderation": {
            "pending_reports": await count(
                Report,
                Report.status.in_([ReportStatus.submitted, ReportStatus.triaged, ReportStatus.appealed]),
            ),
            "pending_observations": await count(
                NatureObservation,
                NatureObservation.review_status == ObservationReviewStatus.pending_review,
            ),
        },
        "data": {
            "data_sources": await count(DataSource),
            "import_jobs_running": await count(DataImportJob, DataImportJob.status == "running"),
            "import_jobs_failed": await count(DataImportJob, DataImportJob.status == "failed"),
        },
        "links": {
            "moderation_queue": "/api/v1/moderation/queue",
            "audit": "/api/v1/admin/audit",
            "imports": "/api/v1/admin/imports",
        },
    }


@router.get("/system")
async def system_status(admin: User = Depends(get_admin)):
    return await collect_system_status()


def _client_label(user_agent: str | None) -> str | None:
    """A short, human-readable label from a sign-in user agent.

    This is presentation only. The raw user agent is client-supplied and is
    never treated as a security signal.
    """
    if not user_agent:
        return None
    ua = user_agent.lower()
    if "ridescapes-android" in ua or "okhttp" in ua:
        return "RideScapes Android app"

    if "edg/" in ua:
        client = "Edge"
    elif "firefox/" in ua:
        client = "Firefox"
    elif "chrome/" in ua or "crios" in ua:
        client = "Chrome"
    elif "safari/" in ua:
        client = "Safari"
    elif "python" in ua or "httpx" in ua:
        client = "API client"
    else:
        client = None

    if "android" in ua:
        platform = "Android"
    elif "iphone" in ua or "ipad" in ua:
        platform = "iOS"
    elif "windows" in ua:
        platform = "Windows"
    elif "macintosh" in ua or "mac os" in ua:
        platform = "macOS"
    elif "linux" in ua:
        platform = "Linux"
    else:
        platform = None

    parts = [part for part in (client, platform) if part]
    return " · ".join(parts) if parts else user_agent[:80]


@router.get("/users")
async def list_users(
    q: str | None = Query(default=None, max_length=200),
    role: UserRole | None = None,
    is_active: bool | None = None,
    state: Literal["all", "online", "signed_in", "inactive"] = "all",
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin),
):
    now = datetime.now(UTC)
    cutoff = now - timedelta(minutes=ONLINE_WINDOW_MINUTES)
    active_session = (RefreshToken.revoked_at.is_(None), RefreshToken.expires_at > now)

    conditions: list[Any] = []
    if q:
        conditions.append(User.email.ilike(f"%{q}%") | User.display_name.ilike(f"%{q}%"))
    if role:
        conditions.append(User.role == role)
    if is_active is not None:
        conditions.append(User.is_active.is_(is_active))
    if state == "online":
        conditions.extend(
            [
                User.is_active.is_(True),
                User.deleted_at.is_(None),
                User.last_seen_at >= cutoff,
            ]
        )
    elif state == "signed_in":
        conditions.extend(
            [
                User.is_active.is_(True),
                User.deleted_at.is_(None),
                User.id.in_(select(RefreshToken.user_id).where(*active_session)),
            ]
        )
    elif state == "inactive":
        conditions.append(or_(User.is_active.is_(False), User.deleted_at.is_not(None)))

    count_stmt = select(func.count()).select_from(User)
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total = int((await db.execute(count_stmt)).scalar_one())

    stmt = select(User)
    if conditions:
        stmt = stmt.where(*conditions)
    stmt = stmt.order_by(
        User.last_seen_at.desc().nulls_last(),
        User.last_login_at.desc().nulls_last(),
        User.created_at.desc(),
        User.id,
    )
    rows = (await db.execute(stmt.limit(limit).offset(offset))).scalars().all()

    user_ids = [user.id for user in rows]
    session_info: dict[uuid.UUID, dict[str, Any]] = {}
    if user_ids:
        windowed = (
            select(
                RefreshToken.user_id.label("user_id"),
                RefreshToken.user_agent.label("user_agent"),
                RefreshToken.created_at.label("created_at"),
                func.count(RefreshToken.id)
                .over(partition_by=RefreshToken.user_id)
                .label("session_count"),
                func.row_number()
                .over(
                    partition_by=RefreshToken.user_id,
                    order_by=RefreshToken.created_at.desc(),
                )
                .label("row_number"),
            )
            .join(User, User.id == RefreshToken.user_id)
            .where(
                RefreshToken.user_id.in_(user_ids),
                *active_session,
                User.is_active.is_(True),
                User.deleted_at.is_(None),
            )
            .subquery()
        )
        session_rows = (
            await db.execute(select(windowed).where(windowed.c.row_number == 1))
        ).mappings().all()
        for session in session_rows:
            session_info[session["user_id"]] = {
                "active_sessions": int(session["session_count"]),
                "latest_client": _client_label(session["user_agent"]),
                "latest_session_at": session["created_at"].isoformat(),
            }

    async def count_users(*where) -> int:
        count_query = select(func.count()).select_from(User)
        if where:
            count_query = count_query.where(*where)
        return int((await db.execute(count_query)).scalar_one())

    session_summary = (
        await db.execute(
            select(
                func.count(func.distinct(RefreshToken.user_id)),
                func.count(RefreshToken.id),
            )
            .select_from(RefreshToken)
            .join(User, User.id == RefreshToken.user_id)
            .where(
                *active_session,
                User.is_active.is_(True),
                User.deleted_at.is_(None),
            )
        )
    ).one()

    items = []
    for user in rows:
        session = session_info.get(user.id, {})
        last_seen_at = user.last_seen_at
        online = bool(
            user.is_active
            and user.deleted_at is None
            and last_seen_at is not None
            and last_seen_at >= cutoff
        )
        items.append(
            {
                "id": str(user.id),
                "email": user.email,
                "display_name": user.display_name,
                "role": user.role.value,
                "is_active": user.is_active,
                "created_at": user.created_at.isoformat(),
                "deleted_at": user.deleted_at.isoformat() if user.deleted_at else None,
                "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
                "last_seen_at": last_seen_at.isoformat() if last_seen_at else None,
                "online": online,
                "signed_in": session.get("active_sessions", 0) > 0,
                "active_sessions": session.get("active_sessions", 0),
                "latest_client": session.get("latest_client"),
                "latest_session_at": session.get("latest_session_at"),
            }
        )

    return {
        "items": items,
        "limit": limit,
        "offset": offset,
        "total": total,
        "summary": {
            "total_users": await count_users(),
            "active_users": await count_users(User.is_active.is_(True), User.deleted_at.is_(None)),
            "online_now": await count_users(
                User.is_active.is_(True),
                User.deleted_at.is_(None),
                User.last_seen_at >= cutoff,
            ),
            "signed_in": int(session_summary[0] or 0),
            "valid_sessions": int(session_summary[1] or 0),
        },
        "online_window_minutes": ONLINE_WINDOW_MINUTES,
        "generated_at": datetime.now(UTC).isoformat(),
    }


@router.patch("/users/{user_id}")
async def update_user(
    user_id: str,
    payload: AdminUserUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin),
):
    try:
        uid = uuid.UUID(user_id)
    except ValueError as exc:
        raise AppError(404, "user_not_found", "User not found") from exc
    target = await db.get(User, uid)
    if target is None:
        raise AppError(404, "user_not_found", "User not found")
    if target.id == admin.id and payload.is_active is False:
        raise AppError(422, "cannot_deactivate_self", "You cannot deactivate your own administrator account")
    if target.id == admin.id and payload.role is not None and payload.role != UserRole.admin:
        raise AppError(422, "cannot_demote_self", "You cannot demote your own administrator account")
    before = {"role": target.role.value, "is_active": target.is_active}
    if payload.role is not None:
        target.role = payload.role
    if payload.is_active is not None:
        target.is_active = payload.is_active
        if not payload.is_active:
            await revoke_all_sessions(db, target.id)
    await record_audit(
        db,
        actor_id=admin.id,
        action="admin.user_update",
        entity_type="user",
        entity_id=target.id,
        before=before,
        after={"role": target.role.value, "is_active": target.is_active, "note": payload.note},
    )
    await db.commit()
    return {"id": str(target.id), "role": target.role.value, "is_active": target.is_active}


@router.get("/data-sources")
async def data_sources(db: AsyncSession = Depends(get_db), admin: User = Depends(get_admin)):
    sources = (await db.execute(select(DataSource).order_by(DataSource.name))).scalars().all()
    return {
        "items": [
            {
                "id": str(source.id),
                "slug": source.slug,
                "name": source.name,
                "publisher": source.publisher,
                "dataset_id": source.dataset_id,
                "source_url": source.source_url,
                "license": source.license,
                "attribution": source.attribution,
                "is_official": source.is_official,
                "update_frequency": source.update_frequency,
                "limitations": source.limitations,
            }
            for source in sources
        ]
    }


@router.get("/imports")
async def import_jobs(
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin),
):
    jobs = (
        await db.execute(select(DataImportJob).order_by(DataImportJob.created_at.desc()).limit(limit))
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(job.id),
                "adapter": job.adapter,
                "status": job.status.value,
                "version_label": job.version_label,
                "checksum": job.checksum,
                "started_at": job.started_at.isoformat() if job.started_at else None,
                "finished_at": job.finished_at.isoformat() if job.finished_at else None,
                "records_total": job.records_total,
                "records_created": job.records_created,
                "records_failed": job.records_failed,
                "validation_errors": job.validation_errors[:20],
                "provenance": job.provenance,
                "created_at": job.created_at.isoformat(),
            }
            for job in jobs
        ],
        "runbook": "Production imports are scheduled through Arq. See docs/runbook.md for manual import and recovery steps.",
    }


@router.post("/imports", status_code=202)
async def trigger_import(
    payload: ImportTrigger,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin),
):
    allowed = {
        "cycling_paths",
        "bicycle_parking",
        "lamp_posts",
        "uav_zones",
        "hdb_under_construction",
        "ura_planning",
        "osm_supplementary",
        "nparks_reference",
    }
    if payload.adapter not in allowed:
        raise AppError(422, "unknown_adapter", f"adapter must be one of: {', '.join(sorted(allowed))}")
    if payload.adapter == "nparks_reference":
        from app.models.enums import NparksDatasetKind

        try:
            NparksDatasetKind(str(payload.dataset_kind or ""))
        except ValueError as exc:
            raise AppError(
                422,
                "dataset_kind_required",
                "nparks_reference requires dataset_kind to name one of the eight NParks datasets.",
            ) from exc
    if (
        not payload.file_path
        and not payload.url
        and payload.adapter not in {"cycling_paths", "bicycle_parking", "nparks_reference"}
    ):
        raise AppError(
            422,
            "source_required",
            "Provide a local file path or URL for this adapter. Official default endpoints exist only for configured datasets.",
        )
    from app.core.config import settings

    job = DataImportJob(
        adapter=payload.adapter,
        status="queued",
        triggered_by=admin.id,
        provenance={
            "file_path": payload.file_path,
            "url": payload.url,
            "dataset_kind": payload.dataset_kind,
            "dry_run": payload.dry_run,
            "requested_by": str(admin.id),
            "environment": settings.environment,
        },
    )
    db.add(job)
    await db.flush()
    await record_audit(
        db,
        actor_id=admin.id,
        action="admin.import_queued",
        entity_type="data_import_job",
        entity_id=job.id,
        after={"adapter": payload.adapter, "dry_run": payload.dry_run},
    )
    await db.commit()
    enqueued = False
    enqueue_error: str | None = None
    try:
        from arq import create_pool
        from arq.connections import RedisSettings

        redis = await create_pool(RedisSettings.from_dsn(settings.redis_url))
        await redis.enqueue_job(
            "run_dataset_import",
            str(job.id),
            payload.adapter,
            payload.file_path,
            payload.url,
            payload.dry_run,
            payload.dataset_kind,
        )
        await redis.aclose()
        enqueued = True
    except Exception as exc:  # Redis may not be running locally.
        enqueue_error = str(exc)
    return {
        "job_id": str(job.id),
        "status": "queued",
        "enqueued": enqueued,
        "enqueue_error": enqueue_error,
        "dry_run": payload.dry_run,
        "message": (
            "Import job queued. Track it in /admin/data."
            if enqueued
            else "Job recorded but the worker queue is unavailable. Start Redis and the Arq worker, or run the CLI importer."
        ),
        "cli": (
            f"python -m app.ingest.cli nparks-reference --dataset {payload.dataset_kind} --file <path>"
            if payload.adapter == "nparks_reference"
            else f"python -m app.ingest.cli {payload.adapter} --file <path>"
        ),
    }


@router.get("/audit")
async def audit_log(
    action: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin),
):
    stmt = select(AuditEvent)
    if action:
        stmt = stmt.where(AuditEvent.action == action)
    rows = (
        await db.execute(
            stmt.order_by(AuditEvent.created_at.desc()).limit(limit).offset(offset)
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(event.id),
                "actor_id": str(event.actor_id) if event.actor_id else None,
                "action": event.action,
                "entity_type": event.entity_type,
                "entity_id": str(event.entity_id) if event.entity_id else None,
                "before": event.before,
                "after": event.after,
                "request_id": event.request_id,
                "created_at": event.created_at.isoformat(),
            }
            for event in rows
        ],
        "note": "Audit events are append-only and must not be edited or deleted.",
    }


@router.get("/content")
async def content_inventory(
    status: RouteStatus | None = None,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_admin),
):
    stmt = select(Route).where(Route.deleted_at.is_(None))
    if status:
        stmt = stmt.where(Route.status == status)
    routes = (await db.execute(stmt.order_by(Route.updated_at.desc()).limit(200))).scalars().all()
    return {
        "items": [
            {
                "id": str(route.id),
                "title": route.title,
                "kind": route.kind.value,
                "status": route.status.value,
                "data_status": route.data_status,
                "is_demo": route.is_demo,
                "route_version_id": str(route.route_version_id),
                "evidence_summary": route.evidence_summary,
                "updated_at": route.updated_at.isoformat(),
            }
            for route in routes
        ]
    }
