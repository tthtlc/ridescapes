"""NEA / data.gov.sg weather forecasts.

Forecasts are always labelled as forecasts. The API never presents them as
street-level observations or predictions.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.core.redis import cache_get_json, cache_set_json
from app.services.geo import haversine_m

logger = get_logger(__name__)
CACHE_KEY = "weather:nea:2h-forecast:v1"


async def _fetch_forecast() -> dict[str, Any] | None:
    cached = await cache_get_json(CACHE_KEY)
    if cached:
        return cached
    url = f"{settings.weather_api_base_url}/2-hour-weather-forecast"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, headers={"User-Agent": "RideScapes/1.0 (weather preview)"})
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("weather_fetch_failed", error=str(exc))
        return None
    await cache_set_json(CACHE_KEY, payload, settings.weather_cache_seconds)
    return payload


async def weather_preview(lat: float, lng: float) -> dict[str, Any]:
    if not settings.weather_enabled:
        return {
            "available": False,
            "reason": "Weather preview is disabled for this deployment.",
            "kind": "forecast",
            "provider": "Meteorological Service Singapore via data.gov.sg",
        }
    payload = await _fetch_forecast()
    if not payload:
        return {
            "available": False,
            "reason": "The NEA forecast service could not be reached. Plan independently and check conditions before departure.",
            "kind": "forecast",
            "provider": "Meteorological Service Singapore via data.gov.sg",
        }
    try:
        areas = payload.get("area_metadata", [])
        item = payload["items"][0]
        forecasts = {entry["area"]: entry["forecast"] for entry in item["forecasts"]}
        nearest = min(
            areas,
            key=lambda area: haversine_m(
                lat,
                lng,
                area["label_location"]["latitude"],
                area["label_location"]["longitude"],
            ),
        )
        distance_km = round(
            haversine_m(
                lat,
                lng,
                nearest["label_location"]["latitude"],
                nearest["label_location"]["longitude"],
            )
            / 1000,
            2,
        )
        return {
            "available": True,
            "kind": "forecast",
            "provider": "Meteorological Service Singapore via data.gov.sg",
            "attribution": "Data: Meteorological Service Singapore / data.gov.sg",
            "area": nearest["name"],
            "distance_to_area_centre_km": distance_km,
            "forecast": forecasts.get(nearest["name"]),
            "valid_period": item.get("valid_period"),
            "updated_at": item.get("update_timestamp"),
            "fetched_at": datetime.now(UTC).isoformat(),
            "limitations": [
                "This is a 2-hour area forecast, not an observation and not a street-level prediction.",
                "Forecast area centres can be several kilometres from the route. Local conditions may differ.",
            ],
        }
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        logger.warning("weather_parse_failed", error=str(exc))
        return {
            "available": False,
            "reason": "The NEA forecast response could not be interpreted.",
            "kind": "forecast",
            "provider": "Meteorological Service Singapore via data.gov.sg",
        }
