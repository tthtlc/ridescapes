"""Contract checks for the twenty heritage expansion routes."""

from __future__ import annotations

import math

from app.seeds.heritage_expansion_content import HERITAGE_EXPANSION_ROUTES
from app.seeds.heritage_expansion_geometry import ROUTE_GEOMETRIES

SINGAPORE_BOUNDS = (1.15, 1.50, 103.55, 104.15)  # lat south, lat north, lng west, lng east


def _distance_m(a: list[float], b: list[float]) -> float:
    lon1, lat1 = a
    lon2, lat2 = b
    radius = 6_371_000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    value = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(value))


def test_twenty_routes_with_unique_slugs() -> None:
    assert len(HERITAGE_EXPANSION_ROUTES) == 20
    route_slugs = [route["slug"] for route in HERITAGE_EXPANSION_ROUTES]
    assert len(set(route_slugs)) == len(route_slugs)
    stop_slugs = [stop["slug"] for route in HERITAGE_EXPANSION_ROUTES for stop in route["stops"]]
    assert len(set(stop_slugs)) == len(stop_slugs)


def test_every_stop_is_sourced_and_inside_singapore() -> None:
    south, north, west, east = SINGAPORE_BOUNDS
    for route in HERITAGE_EXPANSION_ROUTES:
        assert 3 <= len(route["stops"]) <= 4, route["slug"]
        for stop in route["stops"]:
            lng, lat = stop["location"]
            assert south <= lat <= north, stop["slug"]
            assert west <= lng <= east, stop["slug"]
            assert stop["summary"].strip()
            assert stop["short_text"].strip()
            assert stop["long_text"].strip()
            assert stop["factual_content"].strip()
            assert stop["sources"], stop["slug"]
            for source in stop["sources"]:
                assert source["url"].startswith("https://"), stop["slug"]
                assert source["publisher"].strip()
                assert source["supports_claim"].strip()


def test_geometry_matches_route_order() -> None:
    for route in HERITAGE_EXPANSION_ROUTES:
        geometry = ROUTE_GEOMETRIES[route["slug"]]
        coordinates = geometry["geometry"]
        assert len(coordinates) >= 2, route["slug"]
        assert len(geometry["sections"]) == (
            len(route["stops"]) if route["is_loop"] else len(route["stops"]) - 1
        )
        assert _distance_m(coordinates[0], route["stops"][0]["location"]) < 250, route["slug"]
        endpoint = route["stops"][0]["location"] if route["is_loop"] else route["stops"][-1]["location"]
        assert _distance_m(coordinates[-1], endpoint) < 250, route["slug"]
