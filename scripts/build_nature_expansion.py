#!/usr/bin/env python3
"""Generate cycling geometry for the nature expansion routes.

The hand-authored stop text lives in
``backend/app/seeds/nature_expansion_content.py``. This script asks the public
Valhalla routing service for a bicycle route through each route's stops, then
writes ``backend/app/seeds/nature_expansion_geometry.py`` so the seed path
never needs network access.

Run from the repository root with the backend virtualenv:
    backend/.venv/bin/python scripts/build_nature_expansion.py

The endpoint is a public community service. Keep the request count low, leave
the delay in place and do not run this in a loop.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.seeds.nature_expansion_content import NATURE_EXPANSION_ROUTES, PLACES  # noqa: E402

OUTPUT = ROOT / "backend" / "app" / "seeds" / "nature_expansion_geometry.py"
VALHALLA = "https://valhalla1.openstreetmap.de/route"
USER_AGENT = "RideScapesNatureRouteBuilder/1.0 (demo fixture generation)"


def decode_polyline6(encoded: str, precision: int = 1_000_000) -> list[list[float]]:
    """Decode Valhalla's polyline6 shape into [lng, lat] coordinates."""
    index = 0
    lat = 0
    lng = 0
    coordinates: list[list[float]] = []
    while index < len(encoded):
        values = []
        for _ in range(2):
            result = 0
            shift = 0
            while True:
                byte = ord(encoded[index]) - 63
                index += 1
                result |= (byte & 0x1F) << shift
                shift += 5
                if byte < 0x20:
                    break
            delta = ~(result >> 1) if result & 1 else result >> 1
            values.append(delta)
        lat += values[0]
        lng += values[1]
        coordinates.append([round(lng / precision, 6), round(lat / precision, 6)])
    return coordinates


def request_route(
    locations: list[dict[str, float]], *, attempts: int = 4
) -> list[list[list[float]]]:
    """Return one coordinate list per leg between consecutive locations."""
    payload = {
        "locations": locations,
        "costing": "bicycle",
        "units": "kilometers",
        "language": "en-US",
        "directions_options": {"units": "kilometers"},
    }
    body = json.dumps(payload).encode()
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        request = urllib.request.Request(
            VALHALLA,
            data=body,
            headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                data = json.load(response)
            legs = data["trip"]["legs"]
            if len(legs) != len(locations) - 1:
                raise RuntimeError(f"expected {len(locations) - 1} legs, received {len(legs)}")
            return [decode_polyline6(leg["shape"]) for leg in legs]
        except (urllib.error.URLError, TimeoutError, KeyError, RuntimeError) as exc:
            last_error = exc
            if attempt < attempts:
                time.sleep(5 * attempt)
    raise RuntimeError(f"routing failed after {attempts} attempts: {last_error}")


def _dedupe_join(legs: list[list[list[float]]]) -> list[list[float]]:
    geometry: list[list[float]] = []
    for leg in legs:
        for coordinate in leg:
            if not geometry or coordinate != geometry[-1]:
                geometry.append(coordinate)
    return geometry


def _stop_location(stop: str | dict[str, Any]) -> dict[str, Any]:
    if isinstance(stop, str):
        return PLACES[stop]
    return PLACES[stop["place"]]


def _section_note(route: dict[str, Any]) -> str:
    mode = route.get("access_mode")
    if mode == "park_and_walk":
        return (
            "Demo access connector generated from OpenStreetMap cycling routing. Park at the entrance or "
            "racks and continue on foot; the observation stop is not a cycling trail. Check the line and "
            "access on site; it is not field verified."
        )
    if mode == "mixed_use_trail":
        return (
            "Demo connector generated from OpenStreetMap cycling routing on a shared forest trail. Slow "
            "down for hikers, check trail status and ride within your ability; the line is not field "
            "verified."
        )
    if mode == "mountain_bike":
        return (
            "Demo connector generated from OpenStreetMap cycling routing near designated MTB trails. Follow "
            "signed MTB access only, check trail status and ride within your ability; the line is not a "
            "trail rating or field verification."
        )
    return (
        "Demo connector generated from OpenStreetMap cycling routing. Ride at walking pace on shared "
        "paths, dismount where signed or crowded, and check the line on site; it is not field verified."
    )


def build_geometry(route: dict[str, Any]) -> dict[str, Any]:
    stops = [_stop_location(stop) for stop in route["stops"]]
    routing_stops = list(stops)
    if route["is_loop"]:
        routing_stops.append(stops[0])
    locations = [
        {"lat": stop["location"][1], "lon": stop["location"][0]} for stop in routing_stops
    ]
    legs = request_route(locations)
    sections = []
    for index, leg in enumerate(legs, start=1):
        origin = stops[index - 1]["name"]
        destination = routing_stops[index]["name"]
        if index == len(legs) and route["is_loop"]:
            name = f"Return to {destination}"
        else:
            name = f"{origin} to {destination}"
        sections.append(
            {
                "name": name,
                "kind": "park_shared_path",
                "coords": leg,
                "notes": _section_note(route),
            }
        )
    return {"geometry": _dedupe_join(legs), "sections": sections}


def render(geometries: dict[str, dict[str, Any]]) -> str:
    lines = [
        '"""Generated nature expansion geometry. Do not edit by hand.',
        "",
        "Regenerate with ``backend/.venv/bin/python scripts/build_nature_expansion.py``.",
        '"""',
        "",
        "from __future__ import annotations",
        "",
        "from typing import Any",
        "",
        "ROUTE_GEOMETRIES: dict[str, dict[str, Any]] = {",
    ]
    for slug, geometry in geometries.items():
        lines.append(f"    {slug!r}: {{")
        lines.append(f"        'geometry': {geometry['geometry']!r},")
        lines.append("        'sections': [")
        for section in geometry["sections"]:
            lines.append("            {")
            lines.append(f"                'name': {section['name']!r},")
            lines.append(f"                'kind': {section['kind']!r},")
            lines.append(f"                'coords': {section['coords']!r},")
            lines.append(f"                'notes': {section['notes']!r},")
            lines.append("            },")
        lines.append("        ],")
        lines.append("    },")
    lines.append("}")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="Build a single route slug (for debugging)")
    args = parser.parse_args()

    routes = [
        route
        for route in NATURE_EXPANSION_ROUTES
        if not args.only or route["slug"] == args.only
    ]
    if args.only and not routes:
        raise SystemExit(f"Unknown route slug: {args.only}")

    existing: dict[str, dict[str, Any]] = {}
    if args.only and OUTPUT.exists():
        namespace: dict[str, Any] = {}
        exec(OUTPUT.read_text(), namespace)  # noqa: S102 - generated local data file
        existing = namespace.get("ROUTE_GEOMETRIES", {})

    geometries = dict(existing)
    for index, route in enumerate(routes, start=1):
        print(f"[{index}/{len(routes)}] routing {route['slug']} ...", flush=True)
        geometries[route["slug"]] = build_geometry(route)
        time.sleep(1.5)

    ordered = {
        route["slug"]: geometries[route["slug"]]
        for route in NATURE_EXPANSION_ROUTES
        if route["slug"] in geometries
    }
    OUTPUT.write_text(render(ordered))
    print(f"Wrote {len(ordered)} route geometries to {OUTPUT}")


if __name__ == "__main__":
    main()
