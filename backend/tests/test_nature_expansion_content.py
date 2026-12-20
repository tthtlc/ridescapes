"""Contract checks for the nature expansion routes and their generated geometry."""

from __future__ import annotations

import math

from app.seeds.nature_expansion_content import NATURE_EXPANSION_ROUTES, PLACES
from app.seeds.nature_expansion_geometry import ROUTE_GEOMETRIES
from app.services.content_policy import find_unsupported_claims

# ``lat`` south/north and ``lng`` west/east, with a small buffer around Singapore.
SINGAPORE_BOUNDS = (1.15, 1.50, 103.55, 104.15)
ACCESS_MODES = {None, "park_and_walk", "mixed_use_trail", "mountain_bike", "dismount_sections"}
NEW_ROUTE_SLUGS = {
    "kranji-lim-chu-kang-jetty-ride",
    "lim-chu-kang-jetty-to-lakeside",
    "lakeside-to-ulu-pandan-canal",
    "ulu-pandan-to-buona-vista",
    "alexandra-canal-to-clarke-quay",
    "tanah-merah-coast-to-east-coast-park",
    "sengkang-west-loop-80km",
    "sungei-buloh-wetland-centres-walk",
}
PLACE_FIELDS = (
    "name",
    "habitat",
    "prompt",
    "seasonal",
    "conservation",
    "public_area_label",
    "source_url",
)


def _distance_m(a: list[float], b: list[float]) -> float:
    lon1, lat1 = a
    lon2, lat2 = b
    radius = 6_371_000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    value = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(value))


def test_routes_and_stops_are_unique_and_new_routes_are_present() -> None:
    slugs = [route["slug"] for route in NATURE_EXPANSION_ROUTES]
    assert len(set(slugs)) == len(slugs)
    assert NEW_ROUTE_SLUGS <= set(slugs)
    assert len(NATURE_EXPANSION_ROUTES) == 61
    assert len(PLACES) == 103


def test_every_stop_is_resolvable_sourced_and_inside_singapore() -> None:
    south, north, west, east = SINGAPORE_BOUNDS
    for route in NATURE_EXPANSION_ROUTES:
        assert route["summary"].strip()
        assert route["description"].strip()
        assert route["source_url"].startswith("https://"), route["slug"]
        assert route.get("access_mode") in ACCESS_MODES, route["slug"]
        assert 2 <= len(route["stops"]) <= 15, route["slug"]
        for stop in route["stops"]:
            key = stop if isinstance(stop, str) else stop["place"]
            assert key in PLACES, (route["slug"], key)
            place = PLACES[key]
            for field in PLACE_FIELDS:
                assert str(place.get(field, "")).strip(), (key, field)
            assert place["source_url"].startswith("https://"), key
            lng, lat = place["location"]
            assert south <= lat <= north, key
            assert west <= lng <= east, key
            assert not find_unsupported_claims(place["prompt"]), key


def test_route_copy_avoids_unsupported_assurance_claims() -> None:
    for route in NATURE_EXPANSION_ROUTES:
        text = " ".join([route["summary"], route["description"]])
        assert not find_unsupported_claims(text), route["slug"]


def test_geometry_matches_route_order_and_stays_in_singapore() -> None:
    south, north, west, east = SINGAPORE_BOUNDS
    for route in NATURE_EXPANSION_ROUTES:
        slug = route["slug"]
        geometry = ROUTE_GEOMETRIES[slug]
        coordinates = geometry["geometry"]
        assert len(coordinates) >= 2, slug
        assert len(geometry["sections"]) == (
            len(route["stops"]) if route["is_loop"] else len(route["stops"]) - 1
        ), slug
        first_stop = route["stops"][0]
        first_key = first_stop if isinstance(first_stop, str) else first_stop["place"]
        last_stop = route["stops"][0] if route["is_loop"] else route["stops"][-1]
        last_key = last_stop if isinstance(last_stop, str) else last_stop["place"]
        # Generated cycling geometry may snap to the nearest bicycle-accessible
        # road or connector, so allow a generous endpoint tolerance.
        assert _distance_m(coordinates[0], PLACES[first_key]["location"]) < 1000, slug
        assert _distance_m(coordinates[-1], PLACES[last_key]["location"]) < 1000, slug
        length = sum(
            _distance_m(a, b) for a, b in zip(coordinates, coordinates[1:], strict=False)
        )
        assert 200 <= length <= 150_000, (slug, length)
        for lng, lat in coordinates[:: max(1, len(coordinates) // 40)]:
            assert south <= lat <= north, slug
            assert west <= lng <= east, slug
