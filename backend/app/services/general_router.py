"""General road-router fallback.

RideScapes prefers the official mapped cycling-path graph. When that graph has
no connected route between two points, this module asks a general router
(BRouter by default) for a road-following line over OpenStreetMap. The result is
always labelled as third-party, unverified routing -- never as official LTA
cycling-path data.
"""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.services.geo import haversine_m

logger = get_logger(__name__)

_USER_AGENT = "RideScapes/1.0 (route fallback; +https://ridescapes.fit)"


@dataclass(frozen=True)
class ExternalRoute:
    coords: list[list[float]]
    distance_m: float
    duration_s: float | None
    provider: str
    profile: str
    source_url: str
    attribution: str
    note: str


async def route_between(
    start: tuple[float, float], end: tuple[float, float]
) -> ExternalRoute | None:
    """Fetch a road-following route from the configured general router.

    Returns ``None`` when fallback routing is disabled, unreachable, or returns
    unusable geometry. Callers should then keep the original mapped-network
    error rather than fabricating a route.
    """
    if not settings.fallback_router_enabled:
        return None

    direct_distance_m = haversine_m(start[0], start[1], end[0], end[1])
    if direct_distance_m > settings.fallback_router_max_distance_km * 1000:
        logger.warning(
            "fallback_router_distance_exceeded",
            provider=settings.fallback_router_name,
            direct_distance_m=round(direct_distance_m),
        )
        return None

    params = {
        "lonlats": f"{start[1]:.6f},{start[0]:.6f}|{end[1]:.6f},{end[0]:.6f}",
        "profile": settings.fallback_router_profile,
        "alternativeidx": "0",
        "format": "geojson",
    }
    try:
        async with httpx.AsyncClient(timeout=settings.fallback_router_timeout_seconds) as client:
            response = await client.get(
                settings.fallback_router_url,
                params=params,
                headers={"User-Agent": _USER_AGENT},
            )
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning(
            "fallback_router_failed",
            provider=settings.fallback_router_name,
            error=str(exc),
        )
        return None

    try:
        feature = payload["features"][0]
        geometry = feature["geometry"]
        if geometry.get("type") != "LineString":
            return None
        coords = [
            [float(point[0]), float(point[1])]
            for point in geometry.get("coordinates") or []
            if len(point) >= 2
        ]
        if len(coords) < 2:
            return None
        properties = feature.get("properties") or {}
        distance = _as_float(properties.get("track-length")) or 0.0
        if distance <= 0:
            distance = sum(
                haversine_m(a[1], a[0], b[1], b[0])
                for a, b in zip(coords, coords[1:], strict=False)
            )
        duration_s = _as_float(properties.get("total-time"))
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        logger.warning(
            "fallback_router_bad_response",
            provider=settings.fallback_router_name,
            error=str(exc),
        )
        return None

    return ExternalRoute(
        coords=coords,
        distance_m=distance,
        duration_s=duration_s,
        provider=settings.fallback_router_name,
        profile=settings.fallback_router_profile,
        source_url=settings.fallback_router_url,
        attribution=settings.fallback_router_attribution,
        note=(
            "Third-party general road routing over OpenStreetMap. This is not an official LTA "
            "cycling-path route and may use roads or paths unsuitable for cycling. The router "
            "snaps the start and end to the nearest routable way."
        ),
    )


def _as_float(value: object) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
