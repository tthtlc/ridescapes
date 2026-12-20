"""Social ride discovery, participation, leaders, messaging, safety and matching."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import get_current_user, optional_user
from app.core.errors import AppError
from app.db.session import get_db
from app.models.enums import (
    ConsentType,
    NotificationKind,
    ParticipantRole,
    ParticipantStatus,
    SocialRideStatus,
    UserRole,
)
from app.models.route import Route, RouteStatus
from app.models.social import (
    LeaderChecklist,
    RideLeader,
    RideLocationShare,
    RideMatch,
    RideParticipant,
    RideReport,
    SocialRide,
    SocialRideMessage,
)
from app.models.user import User
from app.schemas.social import (
    JoinRideRequest,
    LeaderChecklistRequest,
    LocationShareRequest,
    MatchRefreshRequest,
    MessageCreate,
    ParticipantDecision,
    RideReportCreate,
    SocialRideCreate,
    SocialRideUpdate,
)
from app.services.audit import queue_notification, record_audit
from app.services.consents import require_consent
from app.services.content_policy import assert_public_copy_allowed
from app.services.geo import haversine_m, snap_coordinate, to_geojson, wkt_point
from app.services.social import (
    approved_count,
    ensure_not_blocked,
    match_payload,
    participant_status,
    refresh_matches,
    serialize_ride,
    visible_ride,
)
from app.services.sun import SINGAPORE_TZ

router = APIRouter(prefix="/social", tags=["Social rides"])


async def _require_member(db: AsyncSession, ride: SocialRide, user: User) -> None:
    status = await participant_status(db, ride.id, user.id)
    if not (
        user.id in {ride.host_id, ride.leader_id}
        or status == ParticipantStatus.approved.value
        or user.role in {UserRole.moderator, UserRole.admin}
    ):
        raise AppError(403, "not_a_participant", "Only approved participants can access this")


async def _require_leader_or_host(db: AsyncSession, ride: SocialRide, user: User) -> None:
    if user.id not in {ride.host_id, ride.leader_id} and user.role not in {
        UserRole.moderator,
        UserRole.admin,
    }:
        raise AppError(403, "not_a_ride_leader", "Only the host, assigned leader or staff can do this")


@router.get("/my-rides")
async def my_social_rides(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    hosted = (
        await db.execute(
            select(SocialRide)
            .where(SocialRide.host_id == user.id, SocialRide.deleted_at.is_(None))
            .order_by(SocialRide.start_time.desc())
        )
    ).scalars().all()
    joined = (
        await db.execute(
            select(SocialRide)
            .join(RideParticipant, RideParticipant.ride_id == SocialRide.id)
            .where(
                RideParticipant.user_id == user.id,
                RideParticipant.status == ParticipantStatus.approved,
                SocialRide.host_id != user.id,
                SocialRide.deleted_at.is_(None),
            )
            .order_by(SocialRide.start_time.desc())
        )
    ).scalars().all()
    return {
        "hosted": [await serialize_ride(db, ride, user, include_members=True) for ride in hosted],
        "joined": [await serialize_ride(db, ride, user, include_members=True) for ride in joined],
        "leader_console": "Hosted rides include the leader checklist and participant decision endpoints.",
    }


@router.get("/rides")
async def list_social_rides(
    theme: str | None = Query(default=None, max_length=80),
    beginner_friendly: bool | None = None,
    no_drop: bool | None = None,
    max_distance_km: float | None = Query(default=None, ge=1, le=200),
    accessibility_information: bool | None = None,
    near_lat: float | None = Query(default=None, ge=-90, le=90),
    near_lng: float | None = Query(default=None, ge=-180, le=180),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    viewer: User | None = Depends(optional_user),
):
    now = datetime.now(UTC)
    stmt = select(SocialRide).where(
        SocialRide.status == SocialRideStatus.published,
        SocialRide.start_time > now,
        SocialRide.deleted_at.is_(None),
        SocialRide.visibility == "public_approximate",
    )
    if theme:
        stmt = stmt.where(SocialRide.theme == theme)
    if beginner_friendly is not None:
        stmt = stmt.where(SocialRide.beginner_friendly.is_(beginner_friendly))
    if no_drop is not None:
        stmt = stmt.where(SocialRide.no_drop.is_(no_drop))
    if max_distance_km is not None:
        stmt = stmt.where(SocialRide.distance_km <= max_distance_km)
    if accessibility_information:
        stmt = stmt.where(SocialRide.accessibility_notes.is_not(None))
    rides = (
        await db.execute(stmt.order_by(SocialRide.start_time).limit(limit).offset(offset))
    ).scalars().all()
    items = []
    for ride in rides:
        payload = await serialize_ride(db, ride, viewer, include_members=False)
        if near_lat is not None and near_lng is not None:
            area = to_geojson(ride.meet_area) or {}
            coords = area.get("coordinates", [])
            if len(coords) == 2:
                payload["approximate_distance_from_you_m"] = round(
                    haversine_m(near_lat, near_lng, coords[1], coords[0]), 1
                )
        items.append(payload)
    return {
        "items": items,
        "limit": limit,
        "offset": offset,
        "has_more": len(items) == limit,
        "discovery_policy": {
            "approximate_areas_only": True,
            "no_home_or_work_locations": True,
            "exact_meeting_point_after_joining": True,
            "no_participant_list_in_public_results": True,
            "no_speed_ranking": "Pace is a preference, not a public performance ranking.",
        },
    }


@router.post("/rides", status_code=201)
async def create_social_ride(
    payload: SocialRideCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role not in {UserRole.ride_leader, UserRole.moderator, UserRole.admin}:
        raise AppError(
            403,
            "ride_leader_required",
            "Hosting a group ride requires the ride_leader role and a leader profile. Contact the RideScapes team to apply.",
        )
    leader_profile = (
        await db.execute(select(RideLeader).where(RideLeader.user_id == user.id))
    ).scalar_one_or_none()
    if leader_profile is None and user.role == UserRole.ride_leader:
        raise AppError(
            403,
            "leader_profile_missing",
            "Create or renew your ride leader profile before hosting a ride.",
        )
    now = datetime.now(UTC)
    start_time = payload.start_time if payload.start_time.tzinfo else payload.start_time.replace(tzinfo=SINGAPORE_TZ)
    end_time = payload.end_time if payload.end_time.tzinfo else payload.end_time.replace(tzinfo=SINGAPORE_TZ)
    if start_time <= now:
        raise AppError(422, "start_time_in_past", "A hosted ride must start in the future")
    if (end_time - start_time) > timedelta(hours=settings.max_ride_hours):
        raise AppError(422, "ride_too_long", f"Rides are limited to {settings.max_ride_hours} hours")
    assert_public_copy_allowed(payload.description, field="description")
    assert_public_copy_allowed(payload.expectations, field="expectations")
    assert_public_copy_allowed(payload.accessibility_notes, field="accessibility_notes")
    route = None
    if payload.route_id:
        try:
            rid = uuid.UUID(payload.route_id)
        except ValueError as exc:
            raise AppError(422, "invalid_route_id", "Invalid route id") from exc
        route = await db.get(Route, rid)
        if route is None or route.status != RouteStatus.published:
            raise AppError(422, "route_not_published", "Choose a published route for the route card")
    ride = SocialRide(
        host_id=user.id,
        leader_id=user.id,
        route_id=route.id if route else None,
        title=payload.title,
        description=payload.description,
        theme=payload.theme,
        meet_area_label=payload.meet_area_label,
        meet_area=wkt_point(payload.meet_area_lat, payload.meet_area_lng),
        exact_meeting_point=(
            wkt_point(payload.exact_meeting_lat, payload.exact_meeting_lng)
            if payload.exact_meeting_lat is not None and payload.exact_meeting_lng is not None
            else None
        ),
        exact_meeting_notes=payload.exact_meeting_notes,
        start_time=start_time,
        end_time=end_time,
        pace_preference=payload.pace_preference,
        experience_level=payload.experience_level,
        distance_km=payload.distance_km,
        break_frequency_minutes=payload.break_frequency_minutes,
        group_size_max=payload.group_size_max,
        beginner_friendly=payload.beginner_friendly,
        no_drop=payload.no_drop,
        route_familiarity_required=payload.route_familiarity_required,
        accessibility_notes=payload.accessibility_notes,
        expectations=payload.expectations,
        fallback_route_notes=payload.fallback_route_notes,
        regroup_points=payload.regroup_points,
        visibility=payload.visibility,
        chat_enabled=payload.chat_enabled,
        status=SocialRideStatus.draft,
    )
    db.add(ride)
    await db.flush()
    db.add(
        RideParticipant(
            ride_id=ride.id,
            user_id=user.id,
            role=ParticipantRole.leader,
            status=ParticipantStatus.approved,
            joined_at=now,
            approved_by=user.id,
            approved_at=now,
        )
    )
    await record_audit(
        db,
        actor_id=user.id,
        action="social_ride.create",
        entity_type="social_ride",
        entity_id=ride.id,
        after={"title": ride.title, "status": ride.status.value},
    )
    await db.commit()
    return await serialize_ride(db, ride, user)


@router.get("/rides/{ride_id}")
async def get_social_ride(
    ride_id: str,
    db: AsyncSession = Depends(get_db),
    viewer: User | None = Depends(optional_user),
):
    ride = await visible_ride(db, ride_id, viewer)
    if ride.status == SocialRideStatus.hidden and not (
        viewer and viewer.role in {UserRole.moderator, UserRole.admin}
    ):
        raise AppError(404, "ride_not_found", "Social ride not found")
    return await serialize_ride(db, ride, viewer)


@router.patch("/rides/{ride_id}")
async def update_social_ride(
    ride_id: str,
    payload: SocialRideUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ride = await visible_ride(db, ride_id, user)
    await _require_leader_or_host(db, ride, user)
    data = payload.model_dump(exclude_unset=True)
    for time_field in ("start_time", "end_time"):
        if data.get(time_field) is not None and data[time_field].tzinfo is None:
            data[time_field] = data[time_field].replace(tzinfo=SINGAPORE_TZ)
    for field in ("description", "expectations", "accessibility_notes"):
        if field in data:
            assert_public_copy_allowed(data[field], field=field)
    new_status = data.pop("status", None)
    if new_status is not None:
        if new_status == "published":
            if ride.start_time <= datetime.now(UTC):
                raise AppError(422, "start_time_in_past", "Cannot publish a ride that has already started")
            if await approved_count(db, ride.id) > ride.group_size_max:
                raise AppError(422, "group_size_exceeded", "Approved participants exceed the group size")
        ride.status = SocialRideStatus(new_status)
        if new_status in {"cancelled", "hidden"}:
            await db.execute(
                update(RideLocationShare)
                .where(RideLocationShare.ride_id == ride.id)
                .values(sharing_enabled=False)
            )
        if new_status in {"cancelled", "hidden"}:
            participants = (
                await db.execute(
                    select(RideParticipant).where(
                        RideParticipant.ride_id == ride.id,
                        RideParticipant.status == ParticipantStatus.approved,
                    )
                )
            ).scalars().all()
            for participant in participants:
                if participant.user_id != user.id:
                    queue_notification(
                        db,
                        user_id=participant.user_id,
                        kind=NotificationKind.ride_updated,
                        title=f"Ride {new_status}: {ride.title}",
                        body=f"The host has marked this ride as {new_status}. Check the ride page for details.",
                        data={"ride_id": str(ride.id)},
                    )
    for field, value in data.items():
        setattr(ride, field, value)
    await record_audit(
        db,
        actor_id=user.id,
        action="social_ride.update",
        entity_type="social_ride",
        entity_id=ride.id,
        after={"fields": sorted(data.keys()), "status": ride.status.value},
    )
    await db.commit()
    return await serialize_ride(db, ride, user)


@router.post("/rides/{ride_id}/join", status_code=201)
async def join_social_ride(
    ride_id: str,
    payload: JoinRideRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ride = await visible_ride(db, ride_id, user)
    if ride.status != SocialRideStatus.published:
        raise AppError(409, "ride_not_open", "This ride is not open for joining")
    if ride.start_time <= datetime.now(UTC):
        raise AppError(409, "ride_started", "This ride has already started")
    if user.id == ride.host_id:
        raise AppError(409, "already_joined", "You are the host")
    await ensure_not_blocked(db, user.id, ride.host_id)
    if ride.leader_id:
        await ensure_not_blocked(db, user.id, ride.leader_id)
    existing = (
        await db.execute(
            select(RideParticipant).where(
                RideParticipant.ride_id == ride.id, RideParticipant.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if existing and existing.status in {ParticipantStatus.approved, ParticipantStatus.requested}:
        raise AppError(409, "already_joined", "You already have an active request or place on this ride")
    count = await approved_count(db, ride.id)
    if count >= ride.group_size_max:
        raise AppError(409, "ride_full", "This ride is full")
    if existing:
        existing.status = ParticipantStatus.requested
        existing.message = payload.message
        existing.left_at = None
        participant = existing
    else:
        participant = RideParticipant(
            ride_id=ride.id,
            user_id=user.id,
            status=ParticipantStatus.requested,
            message=payload.message,
        )
        db.add(participant)
    queue_notification(
        db,
        user_id=ride.host_id,
        kind=NotificationKind.ride_join_request,
        title=f"Join request: {ride.title}",
        body=f"{user.display_name} requested to join your ride.",
        data={"ride_id": str(ride.id), "requester_id": str(user.id)},
    )
    await db.commit()
    return {
        "ride_id": str(ride.id),
        "status": participant.status.value,
        "message": "Request submitted. The host or assigned leader will review it.",
        "exact_meeting_point_revealed_after_approval": True,
    }


@router.post("/rides/{ride_id}/leave", status_code=200)
async def leave_social_ride(
    ride_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ride = await visible_ride(db, ride_id, user)
    participant = (
        await db.execute(
            select(RideParticipant).where(
                RideParticipant.ride_id == ride.id, RideParticipant.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if participant is None or participant.status not in {
        ParticipantStatus.approved,
        ParticipantStatus.requested,
    }:
        raise AppError(409, "not_joined", "You are not an active participant in this ride")
    if user.id == ride.host_id:
        raise AppError(
            409,
            "host_cannot_leave",
            "Hosts cannot leave their own ride. Cancel the ride or transfer hosting in the leader console.",
        )
    participant.status = ParticipantStatus.withdrawn
    participant.left_at = datetime.now(UTC)
    await db.execute(
        update(RideLocationShare)
        .where(RideLocationShare.ride_id == ride.id, RideLocationShare.user_id == user.id)
        .values(sharing_enabled=False)
    )
    queue_notification(
        db,
        user_id=ride.host_id,
        kind=NotificationKind.ride_updated,
        title=f"Participant left: {ride.title}",
        body=f"{user.display_name} left the ride.",
        data={"ride_id": str(ride.id)},
    )
    await db.commit()
    return {
        "status": "withdrawn",
        "message": "You have left this ride. Location sharing for this ride has been disabled.",
    }


@router.post("/rides/{ride_id}/participants/{user_id}/decision")
async def decide_participant(
    ride_id: str,
    user_id: str,
    payload: ParticipantDecision,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ride = await visible_ride(db, ride_id, user)
    await _require_leader_or_host(db, ride, user)
    try:
        target_id = uuid.UUID(user_id)
    except ValueError as exc:
        raise AppError(422, "invalid_user_id", "Invalid user id") from exc
    participant = (
        await db.execute(
            select(RideParticipant).where(
                RideParticipant.ride_id == ride.id, RideParticipant.user_id == target_id
            )
        )
    ).scalar_one_or_none()
    if participant is None or participant.status != ParticipantStatus.requested:
        raise AppError(404, "request_not_found", "Join request not found")
    if payload.approved:
        count = await approved_count(db, ride.id)
        if count >= ride.group_size_max:
            raise AppError(409, "ride_full", "The ride is already full")
        participant.status = ParticipantStatus.approved
        participant.joined_at = datetime.now(UTC)
        participant.approved_by = user.id
        participant.approved_at = datetime.now(UTC)
        kind = NotificationKind.ride_join_approved
        title = f"Joined: {ride.title}"
        body = "Your place is confirmed. The exact meeting point is now visible to you."
    else:
        participant.status = ParticipantStatus.declined
        kind = NotificationKind.ride_join_declined
        title = f"Request declined: {ride.title}"
        body = payload.note or "The host could not offer you a place on this ride."
    queue_notification(
        db,
        user_id=target_id,
        kind=kind,
        title=title,
        body=body,
        data={"ride_id": str(ride.id), "status": participant.status.value},
    )
    await record_audit(
        db,
        actor_id=user.id,
        action="social_ride.participant_decision",
        entity_type="ride_participant",
        entity_id=participant.id,
        after={"status": participant.status.value, "target_user_id": str(target_id)},
    )
    await db.commit()
    return {"user_id": str(target_id), "status": participant.status.value}


@router.get("/rides/{ride_id}/participants")
async def list_participants(
    ride_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ride = await visible_ride(db, ride_id, user)
    await _require_member(db, ride, user)
    rows = (
        await db.execute(
            select(RideParticipant, User)
            .join(User, User.id == RideParticipant.user_id)
            .where(RideParticipant.ride_id == ride.id)
            .order_by(RideParticipant.created_at)
        )
    ).all()
    shares = {
        share.user_id: share
        for share in (
            await db.execute(
                select(RideLocationShare).where(
                    RideLocationShare.ride_id == ride.id,
                    RideLocationShare.sharing_enabled.is_(True),
                    RideLocationShare.expires_at > datetime.now(UTC),
                )
            )
        ).scalars().all()
    }
    viewer_leader = user.id in {ride.host_id, ride.leader_id} or user.role in {UserRole.moderator, UserRole.admin}
    viewer_approved = (
        viewer_leader
        or await participant_status(db, ride.id, user.id) == ParticipantStatus.approved.value
    )
    if not viewer_leader:
        # Join requests are private to the host and assigned leader.
        rows = [(participant, member) for participant, member in rows if participant.status == ParticipantStatus.approved]
    items = []
    for participant, member in rows:
        share = shares.get(participant.user_id)
        can_see_location = viewer_approved and share is not None
        items.append(
            {
                "user_id": str(member.id),
                "display_name": member.display_name,
                "role": participant.role.value,
                "status": participant.status.value,
                "location": (
                    to_geojson(share.precise_location or share.approximate_location)
                    if can_see_location
                    else None
                ),
                "location_precision": (
                    "precise_shared_with_consent"
                    if share and share.precise_location
                    else "approximate"
                    if share
                    else None
                ),
                "location_shared_until": share.expires_at.isoformat() if share else None,
                "message": participant.message if viewer_leader else None,
                "home_or_work_location": None,
                "contact_details": None,
            }
        )
    return {
        "ride_id": str(ride.id),
        "items": items,
        "policy": {
            "live_locations_only_with_consent": True,
            "precise": "Only participants who explicitly enabled precise sharing show precise points.",
            "leave_and_hide": "Every participant can call DELETE /location-share at any time to hide their location.",
            "home_and_work_locations": "Never collected or exposed for social rides.",
        },
    }


@router.post("/rides/{ride_id}/messages", status_code=201)
async def send_message(
    ride_id: str,
    payload: MessageCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ride = await visible_ride(db, ride_id, user)
    await _require_member(db, ride, user)
    if not ride.chat_enabled:
        raise AppError(409, "chat_disabled", "The organiser has disabled chat for this ride")
    message = SocialRideMessage(ride_id=ride.id, sender_id=user.id, body=payload.body)
    db.add(message)
    await db.flush()
    recipients = (
        await db.execute(
            select(RideParticipant.user_id).where(
                RideParticipant.ride_id == ride.id,
                RideParticipant.status == ParticipantStatus.approved,
                RideParticipant.user_id != user.id,
            )
        )
    ).scalars().all()
    for recipient_id in recipients:
        queue_notification(
            db,
            user_id=recipient_id,
            kind=NotificationKind.ride_message,
            title=f"New message: {ride.title}",
            body=f"{user.display_name}: {payload.body[:120]}",
            data={"ride_id": str(ride.id)},
        )
    await db.commit()
    return {
        "id": str(message.id),
        "body": message.body,
        "sender": {"id": str(user.id), "display_name": user.display_name},
        "created_at": message.created_at.isoformat(),
        "safety_notice": (
            "Share personal contact details only with consent. Do not post another person's address, workplace, "
            "live location or private information."
        ),
    }


@router.get("/rides/{ride_id}/messages")
async def get_messages(
    ride_id: str,
    limit: int = Query(default=100, ge=1, le=300),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ride = await visible_ride(db, ride_id, user)
    await _require_member(db, ride, user)
    messages = (
        await db.execute(
            select(SocialRideMessage)
            .where(
                SocialRideMessage.ride_id == ride.id,
                SocialRideMessage.deleted_at.is_(None),
            )
            .order_by(SocialRideMessage.created_at.desc())
            .limit(limit)
        )
    ).scalars().all()
    senders = {
        member.id: member.display_name
        for member in (
            await db.execute(
                select(User).where(User.id.in_([message.sender_id for message in messages]))
            )
        ).scalars().all()
    } if messages else {}
    return {
        "ride_id": str(ride.id),
        "items": [
            {
                "id": str(message.id),
                "body": message.body,
                "sender": {
                    "id": str(message.sender_id),
                    "display_name": senders.get(message.sender_id, "Participant"),
                },
                "created_at": message.created_at.isoformat(),
            }
            for message in reversed(messages)
        ],
        "privacy": "Private to approved participants. Moderators may review messages only in response to a report.",
    }


@router.post("/rides/{ride_id}/location-share")
async def share_location(
    ride_id: str,
    payload: LocationShareRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ride = await visible_ride(db, ride_id, user)
    status = await participant_status(db, ride.id, user.id)
    if status != ParticipantStatus.approved.value:
        raise AppError(403, "not_a_participant", "Only approved participants can share a ride location")
    consent = await require_consent(db, user.id, ConsentType.social_location_sharing)
    if payload.share_precise:
        await require_consent(db, user.id, ConsentType.location_precise)
    approx_lat, approx_lng = snap_coordinate(payload.lat, payload.lng, 500)
    expires = datetime.now(UTC) + timedelta(hours=payload.hours)
    share = (
        await db.execute(
            select(RideLocationShare).where(
                RideLocationShare.ride_id == ride.id, RideLocationShare.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if share is None:
        share = RideLocationShare(
            ride_id=ride.id,
            user_id=user.id,
            consent_record_id=consent.id,
            expires_at=expires,
        )
        db.add(share)
    share.consent_record_id = consent.id
    share.sharing_enabled = True
    share.approximate_location = wkt_point(approx_lat, approx_lng)
    share.precise_location = wkt_point(payload.lat, payload.lng) if payload.share_precise else None
    share.expires_at = expires
    share.last_updated_at = datetime.now(UTC)
    await db.commit()
    return {
        "ride_id": str(ride.id),
        "sharing_enabled": True,
        "precision": "precise" if payload.share_precise else "approximate",
        "approximate_location": {"type": "Point", "coordinates": [approx_lng, approx_lat]},
        "expires_at": expires.isoformat(),
        "hide_control": {
            "instruction": "Call DELETE /api/v1/social/rides/{ride_id}/location-share at any time.",
            "immediate": True,
        },
    }


@router.delete("/rides/{ride_id}/location-share", status_code=200)
async def stop_sharing_location(
    ride_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        rid = uuid.UUID(ride_id)
    except ValueError as exc:
        raise AppError(404, "ride_not_found", "Social ride not found") from exc
    result = await db.execute(
        update(RideLocationShare)
        .where(RideLocationShare.ride_id == rid, RideLocationShare.user_id == user.id)
        .values(sharing_enabled=False, precise_location=None)
    )
    await db.commit()
    return {
        "sharing_enabled": False,
        "updated": result.rowcount or 0,
        "message": "Your location sharing for this ride has been disabled immediately.",
    }


@router.post("/rides/{ride_id}/reports", status_code=201)
async def report_ride(
    ride_id: str,
    payload: RideReportCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ride = await visible_ride(db, ride_id, user)
    existing = (
        await db.execute(
            select(RideReport.id).where(
                RideReport.ride_id == ride.id, RideReport.reporter_id == user.id, RideReport.status == "submitted"
            )
        )
    ).scalar_one_or_none()
    if existing:
        raise AppError(409, "report_already_submitted", "You already have an open report about this ride")
    report = RideReport(
        ride_id=ride.id,
        reporter_id=user.id,
        reason_category=payload.reason_category,
        details=payload.details,
        status="submitted",
    )
    db.add(report)
    await db.commit()
    return {
        "report_id": str(report.id),
        "status": "submitted",
        "message": "A moderator will review this report. Harassment, doxxing and unsafe ride promotion are not allowed.",
    }


@router.post("/rides/{ride_id}/leader-checklist")
async def save_leader_checklist(
    ride_id: str,
    payload: LeaderChecklistRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ride = await visible_ride(db, ride_id, user)
    await _require_leader_or_host(db, ride, user)
    checklist = (
        await db.execute(select(LeaderChecklist).where(LeaderChecklist.ride_id == ride.id))
    ).scalar_one_or_none()
    if checklist is None:
        checklist = LeaderChecklist(ride_id=ride.id, leader_id=user.id)
        db.add(checklist)
    checklist.leader_id = user.id
    checklist.route_reviewed = payload.route_reviewed
    checklist.participant_briefing = payload.participant_briefing
    checklist.fallback_route = payload.fallback_route
    checklist.regroup_points = payload.regroup_points
    checklist.emergency_contact_policy = payload.emergency_contact_policy
    checklist.contact_consent_collected = payload.contact_consent_collected
    checklist.emergency_contact_note = payload.emergency_contact_note
    all_complete = all(
        [
            payload.route_reviewed,
            payload.participant_briefing,
            payload.fallback_route,
            payload.regroup_points,
            payload.emergency_contact_policy,
            payload.contact_consent_collected,
        ]
    )
    checklist.completed_at = datetime.now(UTC) if all_complete else None
    await record_audit(
        db,
        actor_id=user.id,
        action="social_ride.leader_checklist",
        entity_type="social_ride",
        entity_id=ride.id,
        after={"completed": all_complete},
    )
    await db.commit()
    return {
        "ride_id": str(ride.id),
        "completed": all_complete,
        "completed_at": checklist.completed_at.isoformat() if checklist.completed_at else None,
        "items": {
            "route_reviewed": checklist.route_reviewed,
            "participant_briefing": checklist.participant_briefing,
            "fallback_route": checklist.fallback_route,
            "regroup_points": checklist.regroup_points,
            "emergency_contact_policy": checklist.emergency_contact_policy,
            "contact_consent_collected": checklist.contact_consent_collected,
        },
        "emergency_contact_policy": (
            "Collect emergency contacts only with explicit participant consent; share them only with the co-leader "
            "designated for the ride. Do not post contact details in group chat."
        ),
    }


@router.get("/rides/{ride_id}/leader-checklist")
async def get_leader_checklist(
    ride_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ride = await visible_ride(db, ride_id, user)
    await _require_leader_or_host(db, ride, user)
    checklist = (
        await db.execute(select(LeaderChecklist).where(LeaderChecklist.ride_id == ride.id))
    ).scalar_one_or_none()
    return {
        "ride_id": str(ride.id),
        "completed": bool(checklist and checklist.completed_at),
        "completed_at": checklist.completed_at.isoformat() if checklist and checklist.completed_at else None,
        "items": {} if checklist is None else {
            "route_reviewed": checklist.route_reviewed,
            "participant_briefing": checklist.participant_briefing,
            "fallback_route": checklist.fallback_route,
            "regroup_points": checklist.regroup_points,
            "emergency_contact_policy": checklist.emergency_contact_policy,
            "contact_consent_collected": checklist.contact_consent_collected,
        },
        "required": [
            "route_reviewed",
            "participant_briefing",
            "fallback_route",
            "regroup_points",
            "emergency_contact_policy",
            "contact_consent_collected",
        ],
    }


@router.get("/matches")
async def get_matches(
    limit: int = Query(default=10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    matches = (
        await db.execute(
            select(RideMatch).where(RideMatch.user_id == user.id).order_by(RideMatch.score.desc()).limit(limit)
        )
    ).scalars().all()
    if not matches:
        matches = (await refresh_matches(db, user))[:limit]
        await db.commit()
    return {
        "items": [await match_payload(db, match, user) for match in matches],
        "policy": {
            "experience_based": True,
            "not_speed_ranked": True,
            "private_to_you": True,
            "excludes_blocked_users": True,
        },
    }


@router.post("/matches/refresh")
async def refresh_my_matches(
    payload: MatchRefreshRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    matches = await refresh_matches(
        db,
        user,
        max_distance_km=payload.max_distance_km,
        interests=payload.interests,
    )
    await db.commit()
    return {
        "items": [await match_payload(db, match, user) for match in matches[:20]],
        "generated": len(matches),
        "method": (
            "Explainable scoring over riding experience, pace preference, distance, breaks, group size, "
            "beginner/no-drop format, accessibility information and shared interests. Speed is not used as a ranking."
        ),
    }
