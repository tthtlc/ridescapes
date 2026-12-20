"""Social ride serialization and explainable experience-based matching."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models.enums import (
    ParticipantStatus,
    SocialRideStatus,
    UserRole,
)
from app.models.route import Route, RouteStop
from app.models.social import (
    RideLeader,
    RideMatch,
    RideParticipant,
    SocialRide,
)
from app.models.user import RiderPreference, User, UserBlock
from app.services.geo import to_geojson
from app.services.route_service import serialize_route_summary

PUBLIC_NOTE = (
    "Public discovery shows an approximate meeting area only. Exact meeting points, participant home areas "
    "and live positions are revealed only to approved participants with explicit consent."
)


async def participant_status(db: AsyncSession, ride_id: uuid.UUID, user_id: uuid.UUID) -> str | None:
    row = (
        await db.execute(
            select(RideParticipant).where(
                RideParticipant.ride_id == ride_id, RideParticipant.user_id == user_id
            )
        )
    ).scalar_one_or_none()
    return row.status.value if row else None


async def approved_count(db: AsyncSession, ride_id: uuid.UUID) -> int:
    return int(
        (
            await db.execute(
                select(func.count(RideParticipant.id)).where(
                    RideParticipant.ride_id == ride_id,
                    RideParticipant.status == ParticipantStatus.approved,
                )
            )
        ).scalar_one()
    )


def _is_staff(user: User | None) -> bool:
    return bool(user and user.role in {UserRole.moderator, UserRole.admin})


async def ride_card(db: AsyncSession, ride: SocialRide) -> dict[str, Any] | None:
    if ride.route_id is None:
        return None
    route = await db.get(Route, ride.route_id)
    if route is None:
        return None
    from app.models.route import RouteSection

    stops = (
        await db.execute(
            select(RouteStop).where(RouteStop.route_id == route.id).order_by(RouteStop.sequence)
        )
    ).scalars().all()
    sections = (
        await db.execute(select(RouteSection).where(RouteSection.route_id == route.id))
    ).scalars().all()
    return {
        "route": serialize_route_summary(route, include_geometry=True),
        "stops": [
            {
                "id": str(stop.id),
                "sequence": stop.sequence,
                "title": stop.title,
                "stop_kind": stop.stop_kind.value,
                "safe_stop": stop.safe_stop,
                "stopping_guidance": stop.stopping_guidance,
            }
            for stop in stops
        ],
        "unverified_connector_count": sum(1 for section in sections if section.unverified),
        "regroup_points": ride.regroup_points,
        "fallback_route_notes": ride.fallback_route_notes,
        "review_note": "Review the route card, unverified sections and fallback plan before joining or leading.",
    }


async def serialize_ride(
    db: AsyncSession, ride: SocialRide, viewer: User | None, *, include_members: bool = True
) -> dict[str, Any]:
    host = await db.get(User, ride.host_id)
    leader_user = await db.get(User, ride.leader_id) if ride.leader_id else host
    leader_profile = (
        await db.execute(select(RideLeader).where(RideLeader.user_id == leader_user.id))
    ).scalar_one_or_none() if leader_user else None
    my_status = await participant_status(db, ride.id, viewer.id) if viewer else None
    is_member = bool(
        viewer
        and (
            viewer.id == ride.host_id
            or viewer.id == ride.leader_id
            or my_status == ParticipantStatus.approved.value
        )
    )
    if _is_staff(viewer):
        is_member = True
    count = await approved_count(db, ride.id)
    my_participant = (
        await db.execute(
            select(RideParticipant).where(
                RideParticipant.ride_id == ride.id, RideParticipant.user_id == viewer.id
            )
        )
    ).scalar_one_or_none() if viewer else None
    data: dict[str, Any] = {
        "id": str(ride.id),
        "title": ride.title,
        "description": ride.description,
        "theme": ride.theme,
        "status": ride.status.value,
        "visibility": ride.visibility,
        "meet_area_label": ride.meet_area_label,
        "meet_area": to_geojson(ride.meet_area),
        "exact_meeting_point": to_geojson(ride.exact_meeting_point) if is_member else None,
        "exact_meeting_notes": ride.exact_meeting_notes if is_member else None,
        "start_time": ride.start_time.isoformat(),
        "end_time": ride.end_time.isoformat(),
        "pace_preference": ride.pace_preference,
        "experience_level": ride.experience_level,
        "distance_km": ride.distance_km,
        "break_frequency_minutes": ride.break_frequency_minutes,
        "group_size_max": ride.group_size_max,
        "participant_count": count,
        "spots_remaining": max(0, ride.group_size_max - count),
        "beginner_friendly": ride.beginner_friendly,
        "no_drop": ride.no_drop,
        "route_familiarity_required": ride.route_familiarity_required,
        "accessibility_notes": ride.accessibility_notes,
        "expectations": ride.expectations,
        "regroup_points": ride.regroup_points,
        "fallback_route_notes": ride.fallback_route_notes,
        "chat_enabled": ride.chat_enabled,
        "host": {
            "id": str(host.id) if host else None,
            "display_name": host.display_name if host else None,
        },
        "leader": {
            "id": str(leader_user.id) if leader_user else None,
            "display_name": leader_user.display_name if leader_user else None,
            "bio": leader_profile.bio if leader_profile else None,
            "languages": leader_profile.languages if leader_profile else [],
            "verified": bool(leader_profile and leader_profile.verified_at),
            "verification_note": "Leader verification is a platform review, not a safety guarantee.",
        },
        "route_card": await ride_card(db, ride),
        "my_status": my_status,
        "my_message": my_participant.message if my_participant else None,
        "chat_unlocked": is_member and ride.chat_enabled,
        "location_sharing_requires_consent": True,
        "public_discovery_note": PUBLIC_NOTE,
        "safety_note": (
            "This is a participant-organized ride, not a supervised event. Review the route, meet in a public place, "
            "and arrange your own emergency contacts. Do not use this listing to pressurize or shame other riders."
        ),
    }
    if viewers_members(is_member) and include_members:
        can_manage_requests = bool(
            viewer and (viewer.id in {ride.host_id, ride.leader_id} or _is_staff(viewer))
        )
        visible_statuses = (
            [ParticipantStatus.approved, ParticipantStatus.requested]
            if can_manage_requests
            else [ParticipantStatus.approved]
        )
        rows = (
            await db.execute(
                select(RideParticipant, User)
                .join(User, User.id == RideParticipant.user_id)
                .where(
                    RideParticipant.ride_id == ride.id,
                    RideParticipant.status.in_(visible_statuses),
                )
                .order_by(RideParticipant.created_at)
            )
        ).all()
        data["participants"] = [
            {
                "user_id": str(participant.user_id),
                "display_name": user.display_name,
                "role": participant.role.value,
                "status": participant.status.value,
                "public_area": None,
                "contact_shared": False,
            }
            for participant, user in rows
        ]
    else:
        data["participants"] = None
    return data


def viewers_members(is_member: bool) -> bool:
    return is_member


async def visible_ride(db: AsyncSession, ride_id: str, viewer: User | None) -> SocialRide:
    try:
        rid = uuid.UUID(ride_id)
    except ValueError as exc:
        raise AppError(404, "ride_not_found", "Social ride not found") from exc
    ride = await db.get(SocialRide, rid)
    if ride is None or ride.deleted_at is not None:
        raise AppError(404, "ride_not_found", "Social ride not found")
    if ride.status in {SocialRideStatus.hidden} and not _is_staff(viewer):
        raise AppError(404, "ride_not_found", "Social ride not found")
    if ride.status == SocialRideStatus.draft:
        allowed = bool(viewer and (viewer.id in {ride.host_id, ride.leader_id} or _is_staff(viewer)))
        if not allowed:
            raise AppError(404, "ride_not_found", "Social ride not found")
    return ride


async def ensure_not_blocked(db: AsyncSession, user_a: uuid.UUID, user_b: uuid.UUID) -> None:
    exists = (
        await db.execute(
            select(UserBlock.id).where(
                ((UserBlock.blocker_id == user_a) & (UserBlock.blocked_id == user_b))
                | ((UserBlock.blocker_id == user_b) & (UserBlock.blocked_id == user_a))
            ).limit(1)
        )
    ).scalar_one_or_none()
    if exists:
        raise AppError(403, "blocked", "This interaction is not available because one account has blocked the other.")


async def matching_reasons(
    db: AsyncSession, user: User, prefs: RiderPreference, ride: SocialRide
) -> tuple[float, list[str]]:
    score = 0.0
    reasons: list[str] = []
    if prefs.distance_max_km and ride.distance_km:
        if ride.distance_km <= prefs.distance_max_km:
            score += 3
            reasons.append(f"Within your preferred maximum distance ({prefs.distance_max_km:g} km).")
        else:
            score -= min(3, (ride.distance_km - prefs.distance_max_km) / 5)
    if prefs.distance_min_km and ride.distance_km and ride.distance_km < prefs.distance_min_km:
        score -= 1
    pace_order = ["relaxed", "conversational", "steady"]
    if ride.pace_preference == prefs.pace_preference:
        score += 2.5
        reasons.append("Matches your preferred conversational pace preference.")
    elif abs(pace_order.index(ride.pace_preference) - pace_order.index(prefs.pace_preference)) == 1:
        score += 0.8
    if ride.beginner_friendly and prefs.beginner_friendly:
        score += 1.5
        reasons.append("Beginner-friendly format marked by the host.")
    if ride.no_drop and prefs.no_drop:
        score += 2
        reasons.append("No-drop format, which matches your preference.")
    if ride.experience_level == prefs.experience_level:
        score += 1
        reasons.append("Experience level matches yours.")
    size_bucket = "solo" if ride.group_size_max <= 2 else "small" if ride.group_size_max <= 6 else "medium" if ride.group_size_max <= 12 else "large"
    if size_bucket == prefs.group_size_preference:
        score += 1.5
        reasons.append(f"Group size is in your preferred '{prefs.group_size_preference}' range.")
    if ride.break_frequency_minutes and prefs.break_frequency_minutes:
        difference = abs(ride.break_frequency_minutes - prefs.break_frequency_minutes)
        if difference <= 15:
            score += 1.2
            reasons.append("Break frequency is close to your preference.")
        elif difference <= 30:
            score += 0.5
    route = await db.get(Route, ride.route_id) if ride.route_id else None
    interests = set(prefs.interests or [])
    route_themes = set((route.themes if route else []) or [])
    if ride.theme:
        route_themes.add(ride.theme)
    overlap = sorted(interests & route_themes)
    if overlap:
        score += min(3, len(overlap) * 1.5)
        reasons.append(f"Shares your interests: {', '.join(overlap)}.")
    if prefs.accessibility_needs and ride.accessibility_notes:
        score += 2
        reasons.append("The host has published accessibility information for review.")
    if prefs.route_familiarity == "familiar" and ride.route_familiarity_required:
        score += 0.5
    if ride.beginner_friendly is False and prefs.experience_level == "new":
        score -= 2
    return round(score, 2), reasons


async def refresh_matches(
    db: AsyncSession, user: User, *, max_distance_km: float | None = None, interests: list[str] | None = None
) -> list[RideMatch]:
    prefs = (
        await db.execute(select(RiderPreference).where(RiderPreference.user_id == user.id))
    ).scalar_one_or_none()
    if prefs is None:
        prefs = RiderPreference(user_id=user.id)
        db.add(prefs)
        await db.flush()
    if interests is not None:
        prefs.interests = interests
    if max_distance_km is not None:
        prefs.distance_max_km = max_distance_km
    now = datetime.now(UTC)
    joined = (
        await db.execute(
            select(RideParticipant.ride_id).where(RideParticipant.user_id == user.id)
        )
    ).scalars().all()
    blocked = (
        await db.execute(
            select(UserBlock.blocked_id).where(UserBlock.blocker_id == user.id)
        )
    ).scalars().all()
    blocked_by = (
        await db.execute(
            select(UserBlock.blocker_id).where(UserBlock.blocked_id == user.id)
        )
    ).scalars().all()
    excluded_users = set(blocked) | set(blocked_by) | {user.id}
    rides = (
        await db.execute(
            select(SocialRide).where(
                SocialRide.status == SocialRideStatus.published,
                SocialRide.start_time > now,
                SocialRide.deleted_at.is_(None),
                SocialRide.visibility == "public_approximate",
                SocialRide.id.not_in(joined) if joined else sa.true(),
            )
        )
    ).scalars().all()
    await db.execute(delete(RideMatch).where(RideMatch.user_id == user.id))
    matches: list[RideMatch] = []
    for ride in rides:
        if ride.host_id in excluded_users or (ride.leader_id and ride.leader_id in excluded_users):
            continue
        count = await approved_count(db, ride.id)
        if count >= ride.group_size_max:
            continue
        score, reasons = await matching_reasons(db, user, prefs, ride)
        if not reasons:
            reasons = ["A published ride that meets your basic discovery filters."]
        match = RideMatch(
            user_id=user.id, ride_id=ride.id, score=score, reasons=reasons, generated_at=datetime.now(UTC)
        )
        db.add(match)
        matches.append(match)
    await db.flush()
    matches.sort(key=lambda item: item.score, reverse=True)
    return matches


async def match_payload(db: AsyncSession, match: RideMatch, viewer: User) -> dict[str, Any]:
    ride = await db.get(SocialRide, match.ride_id)
    if ride is None:
        return {}
    return {
        "ride": await serialize_ride(db, ride, viewer, include_members=False),
        "match_score": match.score,
        "reasons": match.reasons,
        "ranking_note": "Matches are private to you and are based on preferences, format and interests. Speed is not a public ranking metric.",
        "generated_at": match.generated_at.isoformat(),
    }
