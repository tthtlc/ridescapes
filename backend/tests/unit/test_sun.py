"""Astronomical daylight and sun-position calculations for Singapore."""

from __future__ import annotations

from datetime import date, datetime

from app.services.sun import SINGAPORE_TZ, daylight_phase, sun_conditions, sun_position


def test_singapore_sunrise_and_sunset_are_on_requested_day() -> None:
    day = date(2026, 6, 21)
    result = sun_conditions(day, 1.283, 103.851)
    assert result["available"] is True
    assert result["timezone"] == "Asia/Singapore"
    assert result["sunrise"] is not None and result["sunset"] is not None
    assert result["sunrise"].startswith(day.isoformat())
    assert result["sunset"].startswith(day.isoformat())
    assert result["sunrise"] < result["sunset"]
    assert "+08:00" in result["sunrise"]
    assert result["golden_hour_evening"]["start"] < result["golden_hour_evening"]["end"]
    assert result["limitations"]


def test_sun_position_and_daylight_phase() -> None:
    noon = datetime(2026, 6, 21, 12, 30, tzinfo=SINGAPORE_TZ)
    position = sun_position(1.283, 103.851, noon)
    assert position["available"] is True
    assert position["altitude_deg"] > 0
    assert position["above_horizon"] is True
    assert daylight_phase(noon, 1.283, 103.851) == "daylight"

    night = datetime(2026, 6, 21, 23, 30, tzinfo=SINGAPORE_TZ)
    assert sun_position(1.283, 103.851, night)["altitude_deg"] < 0
    assert daylight_phase(night, 1.283, 103.851) == "night"
