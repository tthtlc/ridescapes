"""Sun and moon conditions for photo planning (astral-based, Singapore default)."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from astral import Observer, moon
from astral.sun import azimuth, elevation, sun, time_at_elevation

SINGAPORE_TZ = ZoneInfo("Asia/Singapore")
SUN_LIMITATIONS = [
    "Sun times are astronomical calculations for a point location, not local horizon, building or weather conditions.",
    "Golden- and blue-hour windows describe sun altitude only; check the forecast and site access before relying on them.",
]


def _safe_time(
    observer: Observer, elevation_deg: float, day: date, *, setting: bool, tz: ZoneInfo
) -> datetime | None:
    try:
        from astral.sun import SunDirection

        direction = SunDirection.SETTING if setting else SunDirection.RISING
        value = time_at_elevation(observer, elevation_deg, day, direction=direction, tzinfo=tz)
        if value is not None and hasattr(value, "replace"):
            # astral's rising calculation can return the following day's
            # occurrence. Singapore has one sunrise/sunset per day, so normalise
            # the date while keeping the calculated time of day.
            if value.date() != day:
                value = value.replace(year=day.year, month=day.month, day=day.day)
            return value
        # Some astral versions return minutes after midnight.
        if isinstance(value, (int, float)):
            midnight = datetime.combine(day, time.min, tzinfo=tz)
            return midnight + timedelta(minutes=float(value))
    except (ValueError, TypeError, AttributeError):
        return None
    return None


def compass(degrees: float | None) -> str | None:
    if degrees is None:
        return None
    names = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    return names[int((degrees % 360) / 45 + 0.5) % 8]


def _phase_name(phase: float) -> str:
    if phase < 1.0 or phase >= 27.0:
        return "new_moon"
    if phase < 6.5:
        return "waxing_crescent"
    if phase < 8.0:
        return "first_quarter"
    if phase < 13.5:
        return "waxing_gibbous"
    if phase < 15.5:
        return "full_moon"
    if phase < 21.0:
        return "waning_gibbous"
    if phase < 22.5:
        return "last_quarter"
    return "waning_crescent"


def sun_conditions(day: date, lat: float, lng: float) -> dict[str, Any]:
    observer = Observer(latitude=lat, longitude=lng)
    try:
        times = sun(observer, date=day, tzinfo=SINGAPORE_TZ)
    except (ValueError, OverflowError) as exc:
        return {
            "available": False,
            "reason": f"Sun conditions cannot be calculated for this date at this location ({exc}).",
            "limitations": SUN_LIMITATIONS,
        }
    sunset = times.get("sunset")
    sunrise = times.get("sunrise")
    try:
        phase = moon.phase(day)
        phase_name = _phase_name(phase)
    except Exception:  # pragma: no cover - astral version differences
        phase = None
        phase_name = None
    try:
        illumination = moon.illumination(day)
    except Exception:  # pragma: no cover - older astral
        illumination = None

    golden_evening = None
    blue_evening = None
    golden_morning = None
    blue_morning = None
    if sunset:
        golden_start = _safe_time(observer, 6.0, day, setting=True, tz=SINGAPORE_TZ)
        blue_start = _safe_time(observer, -0.833, day, setting=True, tz=SINGAPORE_TZ)
        blue_end = _safe_time(observer, -6.0, day, setting=True, tz=SINGAPORE_TZ)
        if golden_start and blue_start:
            golden_evening = {"start": golden_start.isoformat(), "end": blue_start.isoformat()}
        if blue_start and blue_end:
            blue_evening = {"start": blue_start.isoformat(), "end": blue_end.isoformat()}
    if sunrise:
        golden_end = _safe_time(observer, 6.0, day, setting=False, tz=SINGAPORE_TZ)
        blue_start = _safe_time(observer, -6.0, day, setting=False, tz=SINGAPORE_TZ)
        blue_end = _safe_time(observer, -0.833, day, setting=False, tz=SINGAPORE_TZ)
        if sunrise and golden_end:
            golden_morning = {"start": sunrise.isoformat(), "end": golden_end.isoformat()}
        if blue_start and blue_end:
            blue_morning = {"start": blue_start.isoformat(), "end": blue_end.isoformat()}

    return {
        "available": True,
        "date": day.isoformat(),
        "location": {"lat": lat, "lng": lng},
        "timezone": "Asia/Singapore",
        "sunrise": sunrise.isoformat() if sunrise else None,
        "sunset": sunset.isoformat() if sunset else None,
        "solar_noon": times["noon"].isoformat() if times.get("noon") else None,
        "dawn": times["dawn"].isoformat() if times.get("dawn") else None,
        "dusk": times["dusk"].isoformat() if times.get("dusk") else None,
        "golden_hour_morning": golden_morning,
        "golden_hour_evening": golden_evening,
        "blue_hour_morning": blue_morning,
        "blue_hour_evening": blue_evening,
        "moon_phase": phase,
        "moon_phase_name": phase_name,
        "moon_illumination": illumination,
        "limitations": SUN_LIMITATIONS,
    }


def sun_position(lat: float, lng: float, local_dt: datetime) -> dict[str, Any]:
    observer = Observer(latitude=lat, longitude=lng)
    if local_dt.tzinfo is None:
        local_dt = local_dt.replace(tzinfo=SINGAPORE_TZ)
    utc_dt = local_dt.astimezone(UTC)
    try:
        az = azimuth(observer, utc_dt)
        alt = elevation(observer, utc_dt)
    except (ValueError, TypeError):
        return {"available": False, "azimuth_deg": None, "altitude_deg": None, "direction": None}
    return {
        "available": True,
        "azimuth_deg": round(az, 1),
        "altitude_deg": round(alt, 1),
        "direction": compass(az),
        "above_horizon": alt > 0,
        "label": "sun position at the photographing point, astronomical calculation",
    }


def daylight_phase(local_dt: datetime, lat: float, lng: float) -> str:
    position = sun_position(lat, lng, local_dt)
    altitude = position.get("altitude_deg")
    if altitude is None:
        return "unknown"
    if altitude > 6:
        return "daylight"
    if altitude > -0.833:
        return "golden_hour"
    if altitude > -6:
        return "blue_hour"
    if altitude > -12:
        return "nautical_twilight"
    return "night"
