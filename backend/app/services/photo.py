"""Photo itinerary generation with separate riding and photography points."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from shapely.geometry import LineString, Point
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models.enums import (
    PhotoItineraryStatus,
    RouteKind,
    RouteStatus,
    ViewpointStatus,
)
from app.models.experience import PhotoItinerary, PhotoItineraryStop, Viewpoint
from app.models.route import Route
from app.models.user import User
from app.services.geo import line_length_m, to_geojson
from app.services.sun import SINGAPORE_TZ, daylight_phase, sun_conditions, sun_position

SAFETY_PROMPT = (
    "Stop first. Do not block the path or cycle lane. Park your bicycle safely off the path. "
    "Do not trespass on private property. Check for moving traffic before crossing."
)
NOMINAL_SPEED_KMH = 13.5
LOW_SPEED_KMH = 11.0
HIGH_SPEED_KMH = 16.0


def _route_line(route: Route) -> LineString:
    geometry = to_geojson(route.geometry) or {}
    coords = geometry.get("coordinates", [])
    if len(coords) < 2:
        raise AppError(422, "invalid_route_geometry", "The route has no usable geometry")
    return LineString([(lng, lat) for lng, lat in coords])


def _position_on_route(line: LineString, lat: float, lng: float) -> tuple[float, float]:
    """Return (distance along route as fraction, distance to line in metres)."""
    point = Point(lng, lat)
    fraction = line.project(point) / line.length if line.length else 0.0
    distance_deg = point.distance(line)
    return fraction, distance_deg * 111_320


def _viewpoint_payload(viewpoint: Viewpoint) -> dict[str, Any]:
    return {
        "id": str(viewpoint.id),
        "slug": viewpoint.slug,
        "name": viewpoint.name,
        "description": viewpoint.description,
        "themes": viewpoint.themes,
        "subject_tags": viewpoint.subject_tags,
        "location": to_geojson(viewpoint.location),
        "ride_line_point": to_geojson(viewpoint.ride_line_point),
        "access_hours": viewpoint.access_hours,
        "entrance_notes": viewpoint.entrance_notes,
        "photography_permissions": viewpoint.photography_permissions,
        "drone_notes": viewpoint.drone_notes,
        "tripod_notes": viewpoint.tripod_notes,
        "private_property_notes": viewpoint.private_property_notes,
        "safety_notes": viewpoint.safety_notes,
        "best_light_notes": viewpoint.best_light_notes,
        "status": viewpoint.status.value,
        "source_url": viewpoint.source_url,
        "source_attribution": viewpoint.source_attribution,
        "evidence_status": viewpoint.evidence_status,
        "photo_permission_prompt": (
            "Confirm you have permission to publish imagery taken here, including any identifiable people. "
            "Do not fly drones without the required CAAS approval and landowner permission."
        ),
    }


async def published_viewpoints(db: AsyncSession) -> list[Viewpoint]:
    return (
        await db.execute(
            select(Viewpoint)
            .where(Viewpoint.status == ViewpointStatus.published)
            .order_by(Viewpoint.name)
        )
    ).scalars().all()


async def choose_viewpoints(
    db: AsyncSession,
    route: Route,
    *,
    viewpoint_ids: list[str] | None,
    stop_count: int,
    direction: str | None,
) -> list[Viewpoint]:
    line = _route_line(route)
    if viewpoint_ids:
        viewpoints = []
        for raw_id in viewpoint_ids:
            try:
                vid = uuid.UUID(raw_id)
            except ValueError as exc:
                raise AppError(422, "invalid_viewpoint_id", "Invalid viewpoint id") from exc
            viewpoint = await db.get(Viewpoint, vid)
            if viewpoint is None or viewpoint.status != ViewpointStatus.published:
                raise AppError(404, "viewpoint_not_found", "Viewpoint not found")
            _fraction, distance_m = _position_on_route(line, *_lat_lng(viewpoint.ride_line_point or viewpoint.location))
            if distance_m > 350:
                raise AppError(
                    422,
                    "viewpoint_off_route",
                    f"'{viewpoint.name}' is more than 350 m from the selected route. Choose a viewpoint served by this route.",
                )
            viewpoints.append(viewpoint)
        if len(viewpoints) < 2:
            raise AppError(422, "too_few_viewpoints", "A photo itinerary needs at least two viewpoints")
    else:
        candidates = []
        for viewpoint in await published_viewpoints(db):
            lat, lng = _lat_lng(viewpoint.ride_line_point or viewpoint.location)
            fraction, distance_m = _position_on_route(line, lat, lng)
            if distance_m <= 350:
                candidates.append((fraction, viewpoint))
        candidates.sort(key=lambda item: item[0])
        if len(candidates) < 2:
            raise AppError(
                422,
                "too_few_viewpoints",
                "This route has fewer than two published viewpoints within 350 m. Choose another photo route.",
            )
        if len(candidates) > stop_count:
            positions = [round(i * (len(candidates) - 1) / (stop_count - 1)) for i in range(stop_count)]
            candidates = [candidates[min(index, len(candidates) - 1)] for index in positions]
        viewpoints = [viewpoint for _fraction, viewpoint in candidates]
    if direction in {"reverse", "counterclockwise"}:
        viewpoints = list(reversed(viewpoints))
    elif direction not in {"forward", "clockwise", "manual", None}:
        raise AppError(422, "invalid_direction", "direction must be forward, reverse or manual")
    return viewpoints


def _lat_lng(geom) -> tuple[float, float]:
    shape = to_geojson(geom)
    if not shape:
        raise AppError(422, "missing_location", "A viewpoint has no location")
    return shape["coordinates"][1], shape["coordinates"][0]


def _arrival_payload(
    viewpoints: list[Viewpoint],
    route: Route,
    itinerary_date: date,
    start_time: time,
    dwell_minutes: int,
    direction: str | None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    line = _route_line(route)
    total_m = line_length_m([list(coord) for coord in line.coords])
    fractions = []
    for viewpoint in viewpoints:
        fraction, _distance = _position_on_route(line, *_lat_lng(viewpoint.ride_line_point or viewpoint.location))
        fractions.append(fraction)
    if direction in {"reverse", "counterclockwise"}:
        # Keep the physical line but compute legs in reverse order.
        pass
    start_dt = datetime.combine(itinerary_date, start_time, tzinfo=SINGAPORE_TZ)
    cursor = start_dt
    previous_fraction = 0.0 if direction not in {"reverse", "counterclockwise"} else 1.0
    estimates = []
    warnings = []
    for index, (viewpoint, fraction) in enumerate(zip(viewpoints, fractions, strict=False), start=1):
        leg_fraction = abs(fraction - previous_fraction)
        leg_m = leg_fraction * total_m
        low_min = leg_m / 1000 / LOW_SPEED_KMH * 60
        nominal_min = leg_m / 1000 / NOMINAL_SPEED_KMH * 60
        high_min = leg_m / 1000 / HIGH_SPEED_KMH * 60
        nominal_arrival = cursor + timedelta(minutes=nominal_min)
        low_arrival = cursor + timedelta(minutes=low_min)
        high_arrival = cursor + timedelta(minutes=high_min)
        sun = sun_position(*_lat_lng(viewpoint.location), nominal_arrival)
        phase = daylight_phase(nominal_arrival, *_lat_lng(viewpoint.location))
        if phase in {"night", "nautical_twilight"}:
            before_noon = nominal_arrival.astimezone(SINGAPORE_TZ).hour < 12
            warnings.append(
                f"Arrival at {viewpoint.name} is {'before sunrise' if before_noon else 'after sunset'}. "
                "Do not photograph from dark paths without a safe, legal plan; many paths have no verified lighting information."
            )
        estimates.append(
            {
                "viewpoint_id": str(viewpoint.id),
                "viewpoint_name": viewpoint.name,
                "sequence": index,
                "ride_distance_from_previous_m": round(leg_m, 1),
                "arrival_at": nominal_arrival.astimezone(UTC).isoformat(),
                "arrival_local": nominal_arrival.isoformat(),
                "arrival_range_local": [low_arrival.isoformat(), high_arrival.isoformat()],
                "dwell_minutes": dwell_minutes,
                "departure_local": (nominal_arrival + timedelta(minutes=dwell_minutes)).isoformat(),
                "sun": sun,
                "daylight_phase": phase,
                "ride_line_point": to_geojson(viewpoint.ride_line_point or viewpoint.location),
                "photography_point": to_geojson(viewpoint.location),
            }
        )
        cursor = nominal_arrival + timedelta(minutes=dwell_minutes)
        previous_fraction = fraction
    total_minutes = (cursor - start_dt).total_seconds() / 60
    return estimates, {
        "start_local": start_dt.isoformat(),
        "end_local": cursor.isoformat(),
        "total_minutes": round(total_minutes),
        "route_distance_m": round(total_m, 1),
        "speed_assumptions_kmh": [LOW_SPEED_KMH, NOMINAL_SPEED_KMH, HIGH_SPEED_KMH],
        "warnings": warnings,
        "note": "Arrival times are planning estimates with a range; photography dwell time is additional.",
    }


async def create_itinerary(
    db: AsyncSession,
    user: User,
    *,
    title: str,
    theme: str,
    subject: str,
    itinerary_date: date,
    start_time: time,
    direction: str | None,
    stop_count: int,
    route_id: str,
    viewpoint_ids: list[str] | None,
    dwell_minutes: int,
    is_private: bool,
) -> PhotoItinerary:
    if itinerary_date < datetime.now(SINGAPORE_TZ).date():
        raise AppError(422, "itinerary_date_in_past", "Choose today or a future date for a photo itinerary")
    try:
        rid = uuid.UUID(route_id)
    except ValueError as exc:
        raise AppError(422, "invalid_route_id", "Invalid route id") from exc
    route = await db.get(Route, rid)
    if route is None or route.status != RouteStatus.published or route.deleted_at is not None:
        raise AppError(404, "route_not_found", "Published route not found")
    if route.kind not in {RouteKind.photo, RouteKind.general}:
        raise AppError(422, "route_not_photo_suitable", "Choose a published photo route for this itinerary")
    viewpoints = await choose_viewpoints(
        db, route, viewpoint_ids=viewpoint_ids, stop_count=stop_count, direction=direction
    )
    estimates, summary = _arrival_payload(
        viewpoints, route, itinerary_date, start_time, dwell_minutes, direction
    )
    itinerary = PhotoItinerary(
        user_id=user.id,
        title=title,
        theme=theme,
        subject=subject,
        itinerary_date=itinerary_date,
        start_time=start_time,
        direction=direction,
        stop_count=len(viewpoints),
        is_private=is_private,
        route_id=route.id,
        geometry=route.geometry,
        arrival_estimates={"summary": summary, "stops": estimates},
        photo_permission_confirmed=False,
        status=PhotoItineraryStatus.private if is_private else PhotoItineraryStatus.draft,
    )
    db.add(itinerary)
    await db.flush()
    for estimate, viewpoint in zip(estimates, viewpoints, strict=False):
        db.add(
            PhotoItineraryStop(
                itinerary_id=itinerary.id,
                viewpoint_id=viewpoint.id,
                sequence=estimate["sequence"],
                arrival_at=datetime.fromisoformat(estimate["arrival_at"]),
                dwell_minutes=dwell_minutes,
                riding_instruction=(
                    f"Ride to the stopping point near {viewpoint.name}. Continue past the viewpoint on the riding line; "
                    "do not stop on the riding line itself."
                ),
                photography_instruction=(
                    f"Stop and photograph: {viewpoint.best_light_notes or viewpoint.description}. "
                    f"Permissions: {viewpoint.photography_permissions or 'Check local rules before publishing.'}"
                ),
                sun_azimuth_deg=estimate["sun"].get("azimuth_deg"),
                sun_altitude_deg=estimate["sun"].get("altitude_deg"),
                daylight_phase=estimate["daylight_phase"],
                safety_prompt=SAFETY_PROMPT,
            )
        )
    await db.flush()
    return itinerary


async def itinerary_detail(db: AsyncSession, itinerary: PhotoItinerary) -> dict[str, Any]:
    stops = (
        await db.execute(
            select(PhotoItineraryStop)
            .where(PhotoItineraryStop.itinerary_id == itinerary.id)
            .order_by(PhotoItineraryStop.sequence)
        )
    ).scalars().all()
    viewpoints = {
        viewpoint.id: viewpoint
        for viewpoint in (
            await db.execute(
                select(Viewpoint).where(Viewpoint.id.in_([stop.viewpoint_id for stop in stops]))
            )
        ).scalars().all()
    } if stops else {}
    sun = sun_conditions(itinerary.itinerary_date, 1.283, 103.851) if itinerary.itinerary_date else None
    return {
        "id": str(itinerary.id),
        "title": itinerary.title,
        "theme": itinerary.theme,
        "subject": itinerary.subject,
        "itinerary_date": itinerary.itinerary_date.isoformat(),
        "start_time": itinerary.start_time.isoformat(),
        "direction": itinerary.direction,
        "stop_count": itinerary.stop_count,
        "is_private": itinerary.is_private,
        "status": itinerary.status.value,
        "route_id": str(itinerary.route_id) if itinerary.route_id else None,
        "published_route_id": str(itinerary.published_route_id) if itinerary.published_route_id else None,
        "geometry": to_geojson(itinerary.geometry),
        "arrival_estimates": itinerary.arrival_estimates,
        "photo_permission_confirmed": itinerary.photo_permission_confirmed,
        "stops": [
            {
                "sequence": stop.sequence,
                "viewpoint": _viewpoint_payload(viewpoints[stop.viewpoint_id]) if stop.viewpoint_id in viewpoints else None,
                "arrival_at": stop.arrival_at.isoformat(),
                "dwell_minutes": stop.dwell_minutes,
                "riding_instruction": stop.riding_instruction,
                "photography_instruction": stop.photography_instruction,
                "sun_azimuth_deg": stop.sun_azimuth_deg,
                "sun_altitude_deg": stop.sun_altitude_deg,
                "daylight_phase": stop.daylight_phase,
                "safety_prompt": stop.safety_prompt,
            }
            for stop in stops
        ],
        "sun_conditions": sun,
        "workflow": {
            "stop_first_then_photograph": True,
            "riding_line_separate_from_photo_point": True,
            "photo_prompts": "Every stop includes do-not-block-path, park-bicycle-safely and do-not-trespass reminders.",
        },
    }


async def recompute_itinerary(db: AsyncSession, itinerary: PhotoItinerary, dwell_minutes: int) -> None:
    stops = (
        await db.execute(
            select(PhotoItineraryStop)
            .where(PhotoItineraryStop.itinerary_id == itinerary.id)
            .order_by(PhotoItineraryStop.sequence)
        )
    ).scalars().all()
    if not stops:
        return
    route = await db.get(Route, itinerary.route_id) if itinerary.route_id else None
    if route is None:
        return
    viewpoints = []
    for stop in stops:
        viewpoint = await db.get(Viewpoint, stop.viewpoint_id)
        if viewpoint is not None:
            viewpoints.append(viewpoint)
    estimates, summary = _arrival_payload(
        viewpoints, route, itinerary.itinerary_date, itinerary.start_time, dwell_minutes, itinerary.direction
    )
    itinerary.arrival_estimates = {"summary": summary, "stops": estimates}
    for stop, estimate in zip(stops, estimates, strict=False):
        stop.dwell_minutes = dwell_minutes
        stop.arrival_at = datetime.fromisoformat(estimate["arrival_at"])
        stop.sun_azimuth_deg = estimate["sun"].get("azimuth_deg")
        stop.sun_altitude_deg = estimate["sun"].get("altitude_deg")
        stop.daylight_phase = estimate["daylight_phase"]
    await db.flush()
