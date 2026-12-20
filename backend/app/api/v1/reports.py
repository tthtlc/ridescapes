"""Path reports, moderation queue, moderation actions and appeals."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_moderator, optional_user
from app.core.errors import AppError
from app.db.session import get_db
from app.models.enums import EvidenceStatus, ReportStatus, UserRole
from app.models.moderation import ModerationAction, ModerationAppeal, Report, ReportCategory
from app.models.user import User
from app.schemas.reports import (
    ModerationActionCreate,
    ReportAppeal,
    ReportCreate,
    ReportResolve,
    ReportUpdate,
)
from app.services.audit import record_audit
from app.services.moderation import (
    apply_moderation_action,
    create_appeal,
    create_report,
    moderation_queue,
    report_history,
    review_appeal,
    serialize_report,
    transition_report,
)

router = APIRouter(tags=["Reports and moderation"])


class AppealDecision(BaseModel):
    upheld: bool = Field(description="True = original decision stands; false = appeal granted")
    note: str = Field(min_length=3, max_length=2000)


@router.get("/reports/categories")
async def list_report_categories(db: AsyncSession = Depends(get_db)):
    categories = (
        await db.execute(
            select(ReportCategory).where(ReportCategory.is_active.is_(True)).order_by(ReportCategory.name)
        )
    ).scalars().all()
    return {
        "items": [
            {
                "slug": category.slug,
                "name": category.name,
                "description": category.description,
                "applies_to": category.applies_to,
                "requires_verification": category.requires_verification,
                "default_severity": category.default_severity,
            }
            for category in categories
        ],
        "note": "Path reports must be linked to a path section, route section, stop or point of interest.",
    }


@router.post("/reports", status_code=201)
async def submit_report(
    payload: ReportCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    observed_at = payload.observed_at
    if observed_at is not None and observed_at.tzinfo is None:
        from app.services.sun import SINGAPORE_TZ

        observed_at = observed_at.replace(tzinfo=SINGAPORE_TZ)
    report = await create_report(
        db,
        user,
        category_slug=payload.category_slug,
        target_type=payload.target_type.value,
        target_id=payload.target_id,
        description=payload.description,
        observed_at=observed_at,
        lat=payload.lat,
        lng=payload.lng,
        is_public=payload.is_public,
    )
    await db.commit()
    return {
        **serialize_report(report, include_private=True),
        "history": await report_history(db, report.id),
        "message": "Report submitted. It will be triaged by a moderator. Public map publication requires verification.",
    }


@router.get("/reports")
async def list_reports(
    public_only: bool = False,
    status: ReportStatus | None = None,
    category: str | None = Query(default=None, max_length=80),
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(optional_user),
):
    stmt = select(Report).where(Report.deleted_at.is_(None))
    include_private = False
    if public_only:
        stmt = stmt.where(
            Report.is_public.is_(True),
            Report.status.in_([ReportStatus.verified, ReportStatus.resolved]),
        )
    else:
        if user is None:
            raise AppError(401, "not_authenticated", "Sign in to view your reports, or use public_only=true")
        if user.role in {UserRole.moderator, UserRole.admin}:
            include_private = True
        else:
            stmt = stmt.where(Report.reporter_id == user.id)
    if status:
        stmt = stmt.where(Report.status == status)
    if category:
        category_row = (
            await db.execute(select(ReportCategory).where(ReportCategory.slug == category))
        ).scalar_one_or_none()
        if category_row is None:
            raise AppError(422, "unknown_report_category", "Unknown report category")
        stmt = stmt.where(Report.category_id == category_row.id)
    rows = (
        await db.execute(stmt.order_by(Report.created_at.desc()).limit(limit).offset(offset))
    ).scalars().all()
    return {
        "items": [serialize_report(report, include_private=include_private) for report in rows],
        "limit": limit,
        "offset": offset,
        "has_more": len(rows) == limit,
        "visibility_note": (
            "Public reports show approximate locations only and never the reporter's identity."
        ),
    }


@router.get("/reports/{report_id}")
async def get_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(optional_user),
):
    try:
        rid = uuid.UUID(report_id)
    except ValueError as exc:
        raise AppError(404, "report_not_found", "Report not found") from exc
    report = await db.get(Report, rid)
    if report is None or report.deleted_at is not None:
        raise AppError(404, "report_not_found", "Report not found")
    is_moderator = user is not None and user.role in {UserRole.moderator, UserRole.admin}
    is_owner = user is not None and report.reporter_id == user.id
    is_public = report.is_public and report.status in {ReportStatus.verified, ReportStatus.resolved}
    if not (is_moderator or is_owner or is_public):
        raise AppError(404, "report_not_found", "Report not found")
    payload = serialize_report(report, include_private=is_moderator or is_owner)
    payload["history"] = await report_history(db, report.id) if (is_moderator or is_owner) else None
    return payload


@router.patch("/reports/{report_id}")
async def update_report(
    report_id: str,
    payload: ReportUpdate,
    db: AsyncSession = Depends(get_db),
    moderator: User = Depends(get_moderator),
):
    try:
        rid = uuid.UUID(report_id)
    except ValueError as exc:
        raise AppError(404, "report_not_found", "Report not found") from exc
    report = await db.get(Report, rid)
    if report is None or report.deleted_at is not None:
        raise AppError(404, "report_not_found", "Report not found")
    data = payload.model_dump(exclude_unset=True)
    new_status = data.pop("status", None)
    if new_status is not None:
        await transition_report(
            db,
            report,
            to_status=new_status,
            actor=moderator,
            note=data.get("resolution_note"),
            resolution_note=data.get("resolution_note"),
        )
    if data.get("severity") is not None:
        report.severity = data["severity"]
    if data.get("is_public") is not None:
        report.is_public = data["is_public"]
    if data.get("verification_status") is not None:
        report.verification_status = EvidenceStatus(data["verification_status"])
    if data.get("resolution_note") is not None:
        report.resolution_note = data["resolution_note"]
    await record_audit(
        db,
        actor_id=moderator.id,
        action="report.update",
        entity_type="report",
        entity_id=report.id,
        after={"fields": sorted(data.keys()), "status": report.status.value},
    )
    await db.commit()
    return {
        **serialize_report(report, include_private=True),
        "history": await report_history(db, report.id),
    }


@router.post("/reports/{report_id}/verify")
async def verify_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    moderator: User = Depends(get_moderator),
):
    try:
        rid = uuid.UUID(report_id)
    except ValueError as exc:
        raise AppError(404, "report_not_found", "Report not found") from exc
    report = await db.get(Report, rid)
    if report is None:
        raise AppError(404, "report_not_found", "Report not found")
    await transition_report(
        db,
        report,
        to_status=ReportStatus.verified,
        actor=moderator,
        note="Verified by moderator",
    )
    await db.commit()
    return {**serialize_report(report, include_private=True), "history": await report_history(db, report.id)}


@router.post("/reports/{report_id}/resolve")
async def resolve_report(
    report_id: str,
    payload: ReportResolve,
    db: AsyncSession = Depends(get_db),
    moderator: User = Depends(get_moderator),
):
    try:
        rid = uuid.UUID(report_id)
    except ValueError as exc:
        raise AppError(404, "report_not_found", "Report not found") from exc
    report = await db.get(Report, rid)
    if report is None:
        raise AppError(404, "report_not_found", "Report not found")
    if report.status not in {ReportStatus.triaged, ReportStatus.verified}:
        await transition_report(
            db, report, to_status=ReportStatus.verified, actor=moderator, note="Auto-verified for resolution"
        )
    report.is_public = payload.is_public
    await transition_report(
        db,
        report,
        to_status=ReportStatus.resolved,
        actor=moderator,
        note=payload.resolution_note,
        resolution_note=payload.resolution_note,
    )
    await db.commit()
    return {**serialize_report(report, include_private=True), "history": await report_history(db, report.id)}


@router.post("/reports/{report_id}/appeal")
async def appeal_report(
    report_id: str,
    payload: ReportAppeal,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        rid = uuid.UUID(report_id)
    except ValueError as exc:
        raise AppError(404, "report_not_found", "Report not found") from exc
    report = await db.get(Report, rid)
    if report is None:
        raise AppError(404, "report_not_found", "Report not found")
    if report.reporter_id != user.id:
        raise AppError(403, "forbidden", "Only the reporter can appeal this report decision")
    if report.status not in {ReportStatus.resolved, ReportStatus.dismissed}:
        raise AppError(409, "report_not_appealable", "Only resolved or dismissed reports can be appealed")
    previous = report.status
    report.status = ReportStatus.appealed
    report.appeal_reason = payload.reason
    report.appealed_at = datetime.now(UTC)
    from app.models.moderation import ReportStatusHistory

    db.add(
        ReportStatusHistory(
            report_id=report.id,
            from_status=previous,
            to_status=ReportStatus.appealed,
            changed_by=user.id,
            note=payload.reason,
        )
    )
    await record_audit(
        db,
        actor_id=user.id,
        action="report.appeal",
        entity_type="report",
        entity_id=report.id,
        after={"reason": payload.reason},
    )
    await db.commit()
    return {
        "report_id": str(report.id),
        "status": report.status.value,
        "appeal_reason": report.appeal_reason,
        "appealed_at": report.appealed_at.isoformat(),
        "message": "Your appeal is in the moderation queue.",
    }


@router.get("/moderation/queue")
async def get_moderation_queue(
    limit: int = Query(default=100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    moderator: User = Depends(get_moderator),
):
    return await moderation_queue(db, limit=limit)


@router.post("/moderation/actions", status_code=201)
async def create_moderation_action(
    payload: ModerationActionCreate,
    db: AsyncSession = Depends(get_db),
    moderator: User = Depends(get_moderator),
):
    result = await apply_moderation_action(
        db,
        moderator,
        target_type=payload.target_type,
        target_id=payload.target_id,
        action=payload.action,
        reason=payload.reason,
        notes=payload.notes,
    )
    await db.commit()
    return result


@router.get("/moderation/actions/{action_id}")
async def get_moderation_action(
    action_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        aid = uuid.UUID(action_id)
    except ValueError as exc:
        raise AppError(404, "action_not_found", "Moderation action not found") from exc
    action = await db.get(ModerationAction, aid)
    if action is None:
        raise AppError(404, "action_not_found", "Moderation action not found")
    from app.services.moderation import _target_owner

    owner_id = await _target_owner(db, action.target_type, action.target_id)
    if user.id != owner_id and user.role not in {UserRole.moderator, UserRole.admin}:
        raise AppError(404, "action_not_found", "Moderation action not found")
    return {
        "id": str(action.id),
        "target_type": action.target_type,
        "target_id": str(action.target_id),
        "action": action.action.value,
        "reason": action.reason,
        "notes": action.notes,
        "previous_state": action.previous_state,
        "new_state": action.new_state,
        "created_at": action.created_at.isoformat(),
        "appeal_available": True,
    }


@router.post("/moderation/actions/{action_id}/appeal", status_code=201)
async def appeal_moderation_action(
    action_id: str,
    payload: ReportAppeal,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    appeal = await create_appeal(db, user, action_id, payload.reason)
    await db.commit()
    return {
        "appeal_id": str(appeal.id),
        "status": appeal.status,
        "message": "Appeal submitted for independent moderator review.",
    }


@router.get("/moderation/appeals/{appeal_id}")
async def get_moderation_appeal(
    appeal_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        apid = uuid.UUID(appeal_id)
    except ValueError as exc:
        raise AppError(404, "appeal_not_found", "Appeal not found") from exc
    appeal = await db.get(ModerationAppeal, apid)
    if appeal is None:
        raise AppError(404, "appeal_not_found", "Appeal not found")
    if appeal.user_id != user.id and user.role not in {UserRole.moderator, UserRole.admin}:
        raise AppError(404, "appeal_not_found", "Appeal not found")
    action = await db.get(ModerationAction, appeal.moderation_action_id)
    return {
        "id": str(appeal.id),
        "moderation_action": {
            "id": str(action.id),
            "target_type": action.target_type,
            "target_id": str(action.target_id),
            "action": action.action.value,
            "reason": action.reason,
            "created_at": action.created_at.isoformat(),
        } if action else None,
        "reason": appeal.reason,
        "status": appeal.status,
        "resolution_note": appeal.resolution_note,
        "reviewed_at": appeal.reviewed_at.isoformat() if appeal.reviewed_at else None,
        "created_at": appeal.created_at.isoformat(),
    }


@router.post("/moderation/appeals/{appeal_id}/decision")
async def decide_moderation_appeal(
    appeal_id: str,
    payload: AppealDecision,
    db: AsyncSession = Depends(get_db),
    moderator: User = Depends(get_moderator),
):
    result = await review_appeal(
        db, moderator, appeal_id, upheld=payload.upheld, note=payload.note
    )
    await db.commit()
    return result
