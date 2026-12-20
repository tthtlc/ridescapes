"""OneMap geocoding with caching, attribution and a manual-selection fallback.

OneMap is used only for search and address context. The app does not require a
proprietary map API, and a failed geocoder never blocks manual map selection.
"""

from __future__ import annotations

import hashlib
from typing import Any

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.core.redis import cache_get_json, cache_set_json

logger = get_logger(__name__)
ATTRIBUTION = "OneMap © Singapore Land Authority"
LIMITATIONS = [
    "Geocoder results may be approximate or stale; confirm the meet-up or stop location on the map.",
    "OneMap API terms and rate limits apply.",
]


def _key(prefix: str, value: str) -> str:
    return f"geocode:{prefix}:{hashlib.sha256(value.encode()).hexdigest()[:24]}"


async def search_places(q: str, *, limit: int = 8) -> dict[str, Any]:
    q = q.strip()
    if len(q) < 2:
        return {
            "available": True,
            "results": [],
            "attribution": ATTRIBUTION,
            "limitations": LIMITATIONS,
        }
    if not settings.onemap_enabled:
        return {
            "available": False,
            "reason": "OneMap search is disabled. Select a location on the map instead.",
            "results": [],
            "attribution": ATTRIBUTION,
        }
    cache_key = _key("search", q.lower())
    cached = await cache_get_json(cache_key)
    if cached:
        return cached
    params = {
        "searchVal": q,
        "returnGeom": "Y",
        "getAddrDetails": "Y",
        "pageNum": "1",
    }
    headers = {"User-Agent": "RideScapes/1.0 (place search)"}
    if settings.onemap_token:
        headers["Authorization"] = settings.onemap_token
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(
                f"{settings.onemap_base_url}/common/elastic/search", params=params, headers=headers
            )
            if response.status_code == 429:
                return {
                    "available": False,
                    "reason": "OneMap is rate limiting requests. Select a location manually or try again shortly.",
                    "results": [],
                    "attribution": ATTRIBUTION,
                    "limitations": LIMITATIONS,
                }
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("onemap_search_failed", error=str(exc))
        return {
            "available": False,
            "reason": "OneMap search is temporarily unavailable. Select a location on the map instead.",
            "results": [],
            "attribution": ATTRIBUTION,
            "limitations": LIMITATIONS,
        }
    results = []
    for item in payload.get("results", [])[:limit]:
        try:
            results.append(
                {
                    "name": item.get("SEARCHVAL"),
                    "address": item.get("ADDRESS"),
                    "road_name": item.get("ROAD_NAME"),
                    "block": item.get("BLK_NO"),
                    "postal_code": item.get("POSTAL"),
                    "lat": float(item["LATITUDE"]),
                    "lng": float(item["LONGITUDE"]),
                }
            )
        except (KeyError, TypeError, ValueError):
            continue
    result = {
        "available": True,
        "results": results,
        "attribution": ATTRIBUTION,
        "limitations": LIMITATIONS,
        "queried_at": None,
    }
    await cache_set_json(cache_key, result, 60 * 60 * 24)
    return result


async def reverse_geocode(lat: float, lng: float) -> dict[str, Any]:
    if not settings.onemap_token:
        return {
            "available": False,
            "reason": "Reverse geocoding needs a OneMap API token. Choose a location manually instead.",
            "attribution": ATTRIBUTION,
            "result": None,
        }
    cache_key = _key("reverse", f"{lat:.5f},{lng:.5f}")
    cached = await cache_get_json(cache_key)
    if cached:
        return cached
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(
                f"{settings.onemap_base_url}/public/revgeocode",
                params={"location": f"{lat},{lng}", "buffer": 50, "addressType": "All"},
                headers={
                    "Authorization": settings.onemap_token,
                    "User-Agent": "RideScapes/1.0 (reverse geocode)",
                },
            )
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("onemap_reverse_failed", error=str(exc))
        return {
            "available": False,
            "reason": "Reverse geocoding is temporarily unavailable.",
            "attribution": ATTRIBUTION,
            "result": None,
        }
    geocodes = payload.get("GeocodeInfo") or []
    result = None
    if geocodes:
        first = geocodes[0]
        result = {
            "address": first.get("BUILDINGNAME") or first.get("ROAD"),
            "road_name": first.get("ROAD"),
            "block": first.get("BLOCK"),
            "postal_code": first.get("POSTALCODE"),
        }
    output = {
        "available": True,
        "result": result,
        "attribution": ATTRIBUTION,
        "limitations": LIMITATIONS,
    }
    await cache_set_json(cache_key, output, 60 * 60 * 24 * 7)
    return output
