"""Report workflow, moderation actions and appeals."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models.enums import (
    EvidenceStatus,
    ModerationActionKind,
    NotificationKind,
    ObservationReviewStatus,
    ReportStatus,
    ReportTargetType,
    SocialRideStatus,
    UserRole,
)
from app.models.experience import HeritageStop, NatureObservation, NatureStop, Viewpoint
from app.models.media import MediaAsset
from app.models.moderation import (
    ModerationAction,
    ModerationAppeal,
    Report,
    ReportCategory,
    ReportStatusHistory,
)
from app.models.network import Amenity, BikeParking, CyclingPathSegment
from app.models.route import Route, RouteSection, RouteStop
from app.models.social import RideReport, SocialRide
from app.models.user import User
from app.services.audit import queue_notification, record_audit
from app.services.auth_tokens import revoke_all_sessions
from app.services.geo import snap_coordinate, to_geojson, wkt_point

ALLOWED_REPORT_TRANSITIONS: dict[ReportStatus, set[ReportStatus]] = {
    ReportStatus.submitted: {ReportStatus.triaged, ReportStatus.verified, ReportStatus.dismissed},
    ReportStatus.triaged: {ReportStatus.verified, ReportStatus.resolved, ReportStatus.dismissed},
    ReportStatus.verified: {ReportStatus.resolved, ReportStatus.dismissed},
    ReportStatus.resolved: {ReportStatus.appealed},
    ReportStatus.dismissed: {ReportStatus.appealed},
    ReportStatus.appealed: {ReportStatus.triaged, ReportStatus.verified, ReportStatus.resolved, ReportStatus.dismissed},
}


def serialize_report(report: Report, *, include_private: bool = False) -> dict[str, Any]:
    payload = {
        "id": str(report.id),
        "category_id": str(report.category_id),
        "target_type": report.target_type.value,
        "target_id": str(report.target_id),
        "description": report.description,
        "observed_at": report.observed_at.isoformat() if report.observed_at else None,
        "status": report.status.value,
        "severity": report.severity,
        "is_public": report.is_public,
        "verification_status": report.verification_status.value,
        "public_location": to_geojson(report.public_location),
        "route_id": str(report.route_id) if report.route_id else None,
        "route_section_id": str(report.route_section_id) if report.route_section_id else None,
        "route_stop_id": str(report.route_stop_id) if report.route_stop_id else None,
        "cycling_path_segment_id": str(report.cycling_path_segment_id) if report.cycling_path_segment_id else None,
        "point_of_interest_type": report.point_of_interest_type,
        "point_of_interest_id": str(report.point_of_interest_id) if report.point_of_interest_id else None,
        "resolution_note": report.resolution_note,
        "created_at": report.created_at.isoformat(),
        "resolved_at": report.resolved_at.isoformat() if report.resolved_at else None,
        "appeal_reason": report.appeal_reason if include_private else None,
        "appealed_at": report.appealed_at.isoformat() if report.appealed_at else None,
        "privacy_note": (
            "Only an approximate public location is published. Reporter identity is not exposed publicly."
        ),
    }
    if include_private:
        payload["reporter_id"] = str(report.reporter_id) if report.reporter_id else None
        payload["location"] = to_geojson(report.location)
    return payload


async def resolve_report_target(
    db: AsyncSession, target_type: str, target_id: str
) -> dict[str, Any]:
    try:
        tid = uuid.UUID(target_id)
    except ValueError as exc:
        raise AppError(422, "invalid_target_id", "Invalid report target id") from exc
    links: dict[str, Any] = {
        "target_id": tid,
        "route_id": None,
        "route_section_id": None,
        "route_stop_id": None,
        "cycling_path_segment_id": None,
        "point_of_interest_type": None,
        "point_of_interest_id": None,
    }
    if target_type == "cycling_path_segment":
        segment = await db.get(CyclingPathSegment, tid)
        if segment is None:
            raise AppError(404, "target_not_found", "Cycling path segment not found")
        links["cycling_path_segment_id"] = segment.id
    elif target_type == "route_section":
        section = await db.get(RouteSection, tid)
        if section is None:
            raise AppError(404, "target_not_found", "Route section not found")
        links["route_section_id"] = section.id
        links["route_id"] = section.route_id
    elif target_type == "route_stop":
        stop = await db.get(RouteStop, tid)
        if stop is None:
            raise AppError(404, "target_not_found", "Route stop not found")
        links["route_stop_id"] = stop.id
        links["route_id"] = stop.route_id
    elif target_type == "route":
        route = await db.get(Route, tid)
        if route is None or route.deleted_at is not None:
            raise AppError(404, "target_not_found", "Route not found")
        links["route_id"] = route.id
    elif target_type == "point_of_interest":
        found = False
        for model in (Viewpoint, NatureStop, Amenity, BikeParking):
            if await db.get(model, tid) is not None:
                found = True
                links["point_of_interest_type"] = model.__tablename__.rstrip("s")
                break
        if not found:
            raise AppError(404, "target_not_found", "Point of interest not found")
        links["point_of_interest_id"] = tid
    else:
        raise AppError(422, "invalid_target_type", "Unsupported report target type")
    return links


async def create_report(
    db: AsyncSession,
    user: User,
    *,
    category_slug: str,
    target_type: str,
    target_id: str,
    description: str,
    observed_at: datetime | None,
    lat: float | None,
    lng: float | None,
    is_public: bool,
) -> Report:
    category = (
        await db.execute(
            select(ReportCategory).where(ReportCategory.slug == category_slug, ReportCategory.is_active.is_(True))
        )
    ).scalar_one_or_none()
    if category is None:
        raise AppError(422, "unknown_report_category", "Unknown report category")
    try:
        target_type_enum = ReportTargetType(target_type)
    except ValueError as exc:
        raise AppError(422, "invalid_target_type", "Unsupported report target type") from exc
    links = await resolve_report_target(db, target_type_enum.value, target_id)
    public_location = None
    location = None
    if lat is not None and lng is not None:
        location = wkt_point(lat, lng)
        if is_public:
            approx_lat, approx_lng = snap_coordinate(lat, lng, 100)
            public_location = wkt_point(approx_lat, approx_lng)
    report = Report(
        reporter_id=user.id,
        category_id=category.id,
        target_type=target_type_enum,
        description=description,
        observed_at=observed_at,
        location=location,
        public_location=public_location,
        status=ReportStatus.submitted,
        severity=category.default_severity,
        is_public=is_public,
        verification_status=EvidenceStatus.not_reviewed,
        **links,
    )
    db.add(report)
    await db.flush()
    db.add(
        ReportStatusHistory(
            report_id=report.id,
            from_status=None,
            to_status=ReportStatus.submitted,
            changed_by=user.id,
            note="Report submitted",
        )
    )
    await record_audit(
        db,
        actor_id=user.id,
        action="report.create",
        entity_type="report",
        entity_id=report.id,
        after={"category": category.slug, "target_type": target_type, "is_public": is_public},
    )
    return report


async def transition_report(
    db: AsyncSession,
    report: Report,
    *,
    to_status: ReportStatus,
    actor: User,
    note: str | None,
    resolution_note: str | None = None,
) -> Report:
    if to_status == report.status:
        return report
    if to_status not in ALLOWED_REPORT_TRANSITIONS.get(report.status, set()):
        raise AppError(
            409,
            "invalid_report_transition",
            f"Cannot move a report from {report.status.value} to {to_status.value}",
        )
    previous = report.status
    report.status = to_status
    if to_status == ReportStatus.verified:
        report.verification_status = EvidenceStatus.verified
    if to_status == ReportStatus.resolved:
        report.resolved_by = actor.id
        report.resolved_at = datetime.now(UTC)
        report.resolution_note = resolution_note or note
        if report.is_public and report.location is not None and report.public_location is None:
            shape = to_geojson(report.location)
            if shape:
                lat, lng = shape["coordinates"][1], shape["coordinates"][0]
                approx_lat, approx_lng = snap_coordinate(lat, lng, 100)
                report.public_location = wkt_point(approx_lat, approx_lng)
    if to_status == ReportStatus.dismissed:
        report.resolution_note = resolution_note or note
    db.add(
        ReportStatusHistory(
            report_id=report.id,
            from_status=previous,
            to_status=to_status,
            changed_by=actor.id,
            note=note,
        )
    )
    await record_audit(
        db,
        actor_id=actor.id,
        action="report.transition",
        entity_type="report",
        entity_id=report.id,
        before={"status": previous.value},
        after={"status": to_status.value, "note": note},
    )
    return report


async def report_history(db: AsyncSession, report_id) -> list[dict[str, Any]]:
    rows = (
        await db.execute(
            select(ReportStatusHistory, User.display_name)
            .outerjoin(User, User.id == ReportStatusHistory.changed_by)
            .where(ReportStatusHistory.report_id == report_id)
            .order_by(ReportStatusHistory.created_at)
        )
    ).all()
    return [
        {
            "from_status": history.from_status.value if history.from_status else None,
            "to_status": history.to_status.value,
            "changed_by": display_name or "system",
            "note": history.note,
            "created_at": history.created_at.isoformat(),
        }
        for history, display_name in rows
    ]


async def _target_owner(db: AsyncSession, target_type: str, target_id: uuid.UUID) -> uuid.UUID | None:
    if target_type == "nature_observation":
        observation = await db.get(NatureObservation, target_id)
        return observation.user_id if observation else None
    if target_type == "report":
        report = await db.get(Report, target_id)
        return report.reporter_id if report else None
    if target_type == "social_ride":
        ride = await db.get(SocialRide, target_id)
        return ride.host_id if ride else None
    if target_type == "ride_report":
        ride_report = await db.get(RideReport, target_id)
        return ride_report.reporter_id if ride_report else None
    if target_type == "user":
        return target_id
    if target_type == "media":
        media = await db.get(MediaAsset, target_id)
        return media.owner_id if media else None
    return None


async def apply_moderation_action(
    db: AsyncSession,
    actor: User,
    *,
    target_type: str,
    target_id: str,
    action: ModerationActionKind,
    reason: str,
    notes: str | None,
) -> dict[str, Any]:
    try:
        tid = uuid.UUID(target_id)
    except ValueError as exc:
        raise AppError(422, "invalid_target_id", "Invalid moderation target id") from exc
    if target_type not in {"nature_observation", "report", "social_ride", "ride_report", "user", "media"}:
        raise AppError(422, "invalid_target_type", "Unsupported moderation target type")
    previous: dict[str, Any] = {}
    new: dict[str, Any] = {}
    owner_id: uuid.UUID | None = None
    notification_title = ""
    notification_body = ""

    if target_type == "nature_observation":
        observation = await db.get(NatureObservation, tid)
        if observation is None:
            raise AppError(404, "target_not_found", "Observation not found")
        owner_id = observation.user_id
        previous = {"review_status": observation.review_status.value, "is_public": observation.is_public}
        if action == ModerationActionKind.approve:
            if observation.sensitivity.value == "restricted":
                raise AppError(422, "restricted_cannot_publish", "Restricted observations cannot be published")
            observation.review_status = ObservationReviewStatus.approved
            observation.is_public = True
            notification_title = "Observation approved"
            notification_body = "Your nature observation passed moderation and is now public with an approximate location."
        elif action in {ModerationActionKind.reject, ModerationActionKind.hide}:
            observation.review_status = (
                ObservationReviewStatus.rejected
                if action == ModerationActionKind.reject
                else ObservationReviewStatus.hidden
            )
            observation.is_public = False
            notification_title = "Observation not published"
            notification_body = f"A moderator {action.value}d your observation. Reason: {reason}"
        elif action == ModerationActionKind.restore:
            observation.review_status = ObservationReviewStatus.pending_review
            observation.is_public = False
            notification_title = "Observation restored to review"
            notification_body = "Your observation has been returned to the moderation queue."
        else:
            raise AppError(422, "unsupported_action", f"Action {action.value} is not valid for an observation")
        observation.moderated_by = actor.id
        observation.moderated_at = datetime.now(UTC)
        observation.moderation_note = notes or reason
        new = {"review_status": observation.review_status.value, "is_public": observation.is_public}
    elif target_type == "report":
        report = await db.get(Report, tid)
        if report is None:
            raise AppError(404, "target_not_found", "Report not found")
        owner_id = report.reporter_id
        previous = {"status": report.status.value}
        mapping = {
            ModerationActionKind.verify: ReportStatus.verified,
            ModerationActionKind.resolve: ReportStatus.resolved,
            ModerationActionKind.dismiss: ReportStatus.dismissed,
            ModerationActionKind.escalate: ReportStatus.triaged,
        }
        if action not in mapping:
            raise AppError(422, "unsupported_action", f"Action {action.value} is not valid for a report")
        await transition_report(
            db,
            report,
            to_status=mapping[action],
            actor=actor,
            note=notes or reason,
            resolution_note=notes or reason,
        )
        notification_title = f"Report update: {mapping[action].value}"
        notification_body = f"Your path report is now {mapping[action].value}. {notes or ''}".strip()
        new = {"status": report.status.value}
    elif target_type == "social_ride":
        ride = await db.get(SocialRide, tid)
        if ride is None:
            raise AppError(404, "target_not_found", "Social ride not found")
        owner_id = ride.host_id
        previous = {"status": ride.status.value}
        if action in {ModerationActionKind.hide, ModerationActionKind.reject, ModerationActionKind.ban}:
            ride.status = SocialRideStatus.hidden
        elif action == ModerationActionKind.restore:
            ride.status = SocialRideStatus.published
        elif action == ModerationActionKind.warn:
            pass
        else:
            raise AppError(422, "unsupported_action", f"Action {action.value} is not valid for a social ride")
        notification_title = "Social ride moderation"
        notification_body = f"A moderator {action.value}d your ride. Reason: {reason}"
        new = {"status": ride.status.value}
    elif target_type == "ride_report":
        ride_report = await db.get(RideReport, tid)
        if ride_report is None:
            raise AppError(404, "target_not_found", "Ride report not found")
        owner_id = ride_report.reporter_id
        previous = {"status": ride_report.status}
        if action in {ModerationActionKind.resolve, ModerationActionKind.dismiss, ModerationActionKind.verify}:
            ride_report.status = "resolved" if action != ModerationActionKind.dismiss else "dismissed"
        else:
            raise AppError(422, "unsupported_action", f"Action {action.value} is not valid for a ride report")
        ride_report.resolution_note = notes or reason
        ride_report.resolved_at = datetime.now(UTC)
        ride_report.resolved_by = actor.id
        notification_title = "Ride report reviewed"
        notification_body = f"Your report was {ride_report.status}. {notes or ''}".strip()
        new = {"status": ride_report.status}
    elif target_type == "user":
        target_user = await db.get(User, tid)
        if target_user is None:
            raise AppError(404, "target_not_found", "User not found")
        if target_user.id == actor.id:
            raise AppError(422, "cannot_moderate_self", "You cannot moderate your own account")
        if target_user.role == UserRole.admin and actor.role != UserRole.admin:
            raise AppError(403, "forbidden", "Only an administrator can moderate an administrator")
        owner_id = target_user.id
        previous = {"is_active": target_user.is_active, "deleted_at": str(target_user.deleted_at)}
        if action in {ModerationActionKind.suspend, ModerationActionKind.ban}:
            target_user.is_active = False
            await revoke_all_sessions(db, target_user.id)
        elif action == ModerationActionKind.restore or action == ModerationActionKind.approve:
            target_user.is_active = True
        elif action != ModerationActionKind.warn:
            raise AppError(422, "unsupported_action", f"Action {action.value} is not valid for a user")
        notification_title = f"Account moderation: {action.value}"
        notification_body = f"A moderator has {action.value}ned your account. Reason: {reason}"
        new = {"is_active": target_user.is_active}
    elif target_type == "media":
        media = await db.get(MediaAsset, tid)
        if media is None:
            raise AppError(404, "target_not_found", "Media not found")
        owner_id = media.owner_id
        previous = {"is_public": media.is_public, "access_policy": media.access_policy.value}
        if action in {ModerationActionKind.hide, ModerationActionKind.reject}:
            media.is_public = False
            media.access_policy = "private"
        elif action == ModerationActionKind.restore:
            media.is_public = False
            media.access_policy = "private"
        else:
            raise AppError(422, "unsupported_action", f"Action {action.value} is not valid for media")
        media.metadata_json = {**(media.metadata_json or {}), "moderated_by": str(actor.id), "moderation_reason": reason}
        notification_title = "Media moderation"
        notification_body = f"One of your uploads has been restricted: {reason}"
        new = {"is_public": media.is_public, "access_policy": media.access_policy.value}

    moderation_action = ModerationAction(
        moderator_id=actor.id,
        target_type=target_type,
        target_id=tid,
        action=action,
        reason=reason,
        notes=notes,
        previous_state=previous,
        new_state=new,
    )
    db.add(moderation_action)
    await db.flush()
    await record_audit(
        db,
        actor_id=actor.id,
        action=f"moderation.{action.value}",
        entity_type=target_type,
        entity_id=tid,
        before=previous,
        after=new,
    )
    if owner_id:
        queue_notification(
            db,
            user_id=owner_id,
            kind=NotificationKind.moderation_action,
            title=notification_title,
            body=notification_body,
            data={"action_id": str(moderation_action.id), "target_type": target_type, "target_id": str(tid)},
        )
    return {
        "moderation_action_id": str(moderation_action.id),
        "target_type": target_type,
        "target_id": str(tid),
        "action": action.value,
        "previous_state": previous,
        "new_state": new,
        "appeal_available": target_type != "report",
    }


async def create_appeal(
    db: AsyncSession, user: User, action_id: str, reason: str
) -> ModerationAppeal:
    try:
        aid = uuid.UUID(action_id)
    except ValueError as exc:
        raise AppError(404, "action_not_found", "Moderation action not found") from exc
    action = await db.get(ModerationAction, aid)
    if action is None:
        raise AppError(404, "action_not_found", "Moderation action not found")
    owner_id = await _target_owner(db, action.target_type, action.target_id)
    if owner_id != user.id and user.role not in {UserRole.moderator, UserRole.admin}:
        raise AppError(403, "forbidden", "Only the affected user can appeal this action")
    existing = (
        await db.execute(
            select(ModerationAppeal).where(
                ModerationAppeal.moderation_action_id == action.id,
                ModerationAppeal.status == "submitted",
            )
        )
    ).scalar_one_or_none()
    if existing:
        raise AppError(409, "appeal_already_submitted", "An appeal for this action is already under review")
    appeal = ModerationAppeal(
        moderation_action_id=action.id,
        user_id=user.id,
        reason=reason,
        status="submitted",
    )
    db.add(appeal)
    await record_audit(
        db,
        actor_id=user.id,
        action="moderation.appeal_created",
        entity_type="moderation_action",
        entity_id=action.id,
        after={"appeal_reason": reason},
    )
    await db.flush()
    return appeal


async def review_appeal(
    db: AsyncSession,
    actor: User,
    appeal_id: str,
    *,
    upheld: bool,
    note: str,
) -> dict[str, Any]:
    try:
        apid = uuid.UUID(appeal_id)
    except ValueError as exc:
        raise AppError(404, "appeal_not_found", "Appeal not found") from exc
    appeal = await db.get(ModerationAppeal, apid)
    if appeal is None:
        raise AppError(404, "appeal_not_found", "Appeal not found")
    if appeal.status != "submitted":
        raise AppError(409, "appeal_already_reviewed", "This appeal has already been reviewed")
    action = await db.get(ModerationAction, appeal.moderation_action_id)
    appeal.status = "upheld" if upheld else "granted"
    appeal.reviewed_by = actor.id
    appeal.reviewed_at = datetime.now(UTC)
    appeal.resolution_note = note
    if not upheld and action is not None:
        # Best-effort reversal for the common content states.
        if action.target_type == "nature_observation":
            observation = await db.get(NatureObservation, action.target_id)
            if observation is not None:
                observation.review_status = ObservationReviewStatus.pending_review
                observation.is_public = False
                observation.moderation_note = f"Appeal granted: {note}"
        elif action.target_type == "social_ride":
            ride = await db.get(SocialRide, action.target_id)
            if ride is not None and ride.status == SocialRideStatus.hidden:
                ride.status = SocialRideStatus.published
        elif action.target_type == "user":
            target_user = await db.get(User, action.target_id)
            if target_user is not None and actor.role == UserRole.admin:
                target_user.is_active = True
    queue_notification(
        db,
        user_id=appeal.user_id,
        kind=NotificationKind.moderation_action,
        title="Appeal reviewed",
        body=f"Your appeal was {'upheld' if upheld else 'granted'}. {note}",
        data={"appeal_id": str(appeal.id)},
    )
    await record_audit(
        db,
        actor_id=actor.id,
        action="moderation.appeal_reviewed",
        entity_type="moderation_appeal",
        entity_id=appeal.id,
        after={"status": appeal.status, "note": note},
    )
    return {
        "appeal_id": str(appeal.id),
        "status": appeal.status,
        "resolution_note": appeal.resolution_note,
        "reviewed_at": appeal.reviewed_at.isoformat(),
    }


async def moderation_queue(db: AsyncSession, limit: int = 100) -> dict[str, Any]:
    observations = (
        await db.execute(
            select(NatureObservation)
            .where(
                NatureObservation.review_status == ObservationReviewStatus.pending_review,
                NatureObservation.deleted_at.is_(None),
            )
            .order_by(NatureObservation.created_at)
            .limit(limit)
        )
    ).scalars().all()
    reports = (
        await db.execute(
            select(Report)
            .where(
                Report.status.in_(
                    [ReportStatus.submitted, ReportStatus.triaged, ReportStatus.appealed]
                ),
                Report.deleted_at.is_(None),
            )
            .order_by(Report.created_at)
            .limit(limit)
        )
    ).scalars().all()
    ride_reports = (
        await db.execute(
            select(RideReport).where(RideReport.status == "submitted").order_by(RideReport.created_at).limit(limit)
        )
    ).scalars().all()
    pending_media = (
        await db.execute(
            select(MediaAsset).where(
                MediaAsset.scan_status == "pending", MediaAsset.deleted_at.is_(None)
            ).limit(limit)
        )
    ).scalars().all()
    appeals = (
        await db.execute(
            select(ModerationAppeal).where(ModerationAppeal.status == "submitted").order_by(ModerationAppeal.created_at).limit(limit)
        )
    ).scalars().all()
    heritage_review = (
        await db.execute(
            select(HeritageStop).where(HeritageStop.review_status == "in_review").limit(limit)
        )
    ).scalars().all()
    items: list[dict[str, Any]] = []
    for observation in observations:
        items.append(
            {
                "kind": "nature_observation",
                "id": str(observation.id),
                "title": "Nature observation awaiting review",
                "summary": observation.note[:240],
                "status": observation.review_status.value,
                "sensitivity": observation.sensitivity.value,
                "reported_at": observation.created_at.isoformat(),
                "links": {"api": f"/api/v1/nature/observations/{observation.id}"},
            }
        )
    for report in reports:
        items.append(
            {
                "kind": "report",
                "id": str(report.id),
                "title": f"Path report ({report.status.value})",
                "summary": report.description[:240],
                "status": report.status.value,
                "severity": report.severity,
                "reported_at": report.created_at.isoformat(),
                "links": {"api": f"/api/v1/reports/{report.id}"},
            }
        )
    for ride_report in ride_reports:
        items.append(
            {
                "kind": "ride_report",
                "id": str(ride_report.id),
                "title": f"Social ride report: {ride_report.reason_category}",
                "summary": ride_report.details[:240],
                "status": ride_report.status,
                "reported_at": ride_report.created_at.isoformat(),
                "links": {"api": f"/api/v1/social/rides/{ride_report.ride_id}"},
            }
        )
    for appeal in appeals:
        items.append(
            {
                "kind": "moderation_appeal",
                "id": str(appeal.id),
                "title": "Moderation appeal",
                "summary": appeal.reason[:240],
                "status": appeal.status,
                "reported_at": appeal.created_at.isoformat(),
                "links": {"api": f"/api/v1/moderation/appeals/{appeal.id}"},
            }
        )
    for stop in heritage_review:
        items.append(
            {
                "kind": "heritage_content",
                "id": str(stop.id),
                "title": "Heritage content awaiting review",
                "summary": stop.title,
                "status": stop.review_status.value,
                "reported_at": stop.created_at.isoformat(),
                "links": {"api": f"/api/v1/heritage/stops/{stop.id}"},
            }
        )
    for media in pending_media:
        items.append(
            {
                "kind": "media_scan",
                "id": str(media.id),
                "title": "Media awaiting security scan",
                "summary": media.metadata_json.get("original_filename", "upload") if media.metadata_json else "upload",
                "status": media.scan_status.value,
                "reported_at": media.created_at.isoformat(),
                "links": {"api": f"/api/v1/media/{media.id}/content"},
            }
        )
    return {
        "counts": {
            "nature_observations": len(observations),
            "reports": len(reports),
            "ride_reports": len(ride_reports),
            "moderation_appeals": len(appeals),
            "heritage_content": len(heritage_review),
            "pending_media": len(pending_media),
        },
        "items": items[:limit],
        "note": "Queue contains only items needing a moderation decision. Appeals and reports are separate records with their own history.",
    }
