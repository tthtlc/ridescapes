#!/usr/bin/env python3
"""Pre-generate bicycle access routes from landmarks to UA flying areas.

The public site should not call an external router on page load, so the routes
are generated once here and committed as a Python module. The generator asks
the running RideScapes planner, which prefers mapped cycling geometry and
otherwise returns a clearly-labelled third-party BRouter/OSM fallback.

Usage (with the API running):
    backend/.venv/bin/python scripts/build_uav_access_routes.py

To rebuild from a saved planner response without network access:
    backend/.venv/bin/python scripts/build_uav_access_routes.py \
        --previews /tmp/uav_access_previews.json
"""

from __future__ import annotations

import argparse
import json
import pprint
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "backend" / "app" / "seeds" / "uav_access_routes_geometry.py"
API_URL = "http://127.0.0.1:8000/api/v1/routes/preview"
USER_AGENT = "RideScapes-UAV-Access-Builder/1.0"

# Landmark coordinates were looked up via OpenStreetMap Nominatim on
# 2026-11-27 and cross-checked against the map. They are landmarks, not survey
# points; the route line starts at the mapped station/campus access point.
LANDMARKS: list[dict[str, Any]] = [
    {
        "key": "dover:Dover MRT (EW22)",
        "zone_key": "dover",
        "zone_name": "Dover Road Unmanned Aircraft Flying Area",
        "slug": "dover-road-uafa-from-dover-mrt",
        "landmark_name": "Dover MRT (EW22)",
        "landmark_kind": "mrt_station",
        "lat": 1.3115587,
        "lng": 103.7779185,
    },
    {
        "key": "dover:Singapore Polytechnic",
        "zone_key": "dover",
        "zone_name": "Dover Road Unmanned Aircraft Flying Area",
        "slug": "dover-road-uafa-from-singapore-polytechnic",
        "landmark_name": "Singapore Polytechnic",
        "landmark_kind": "building",
        "lat": 1.3113489,
        "lng": 103.7771814,
    },
    {
        "key": "dover:Buona Vista MRT (EW21/CC22)",
        "zone_key": "dover",
        "zone_name": "Dover Road Unmanned Aircraft Flying Area",
        "slug": "dover-road-uafa-from-buona-vista-mrt",
        "landmark_name": "Buona Vista MRT (EW21/CC22)",
        "landmark_kind": "mrt_station",
        "lat": 1.3070851,
        "lng": 103.7905791,
    },
    {
        "key": "dover:Kent Ridge MRT (CC24)",
        "zone_key": "dover",
        "zone_name": "Dover Road Unmanned Aircraft Flying Area",
        "slug": "dover-road-uafa-from-kent-ridge-mrt",
        "landmark_name": "Kent Ridge MRT (CC24)",
        "landmark_kind": "mrt_station",
        "lat": 1.2925676,
        "lng": 103.7844452,
    },
    {
        "key": "pandan:Jurong East MRT (NS1/EW24)",
        "zone_key": "pandan",
        "zone_name": "Pandan Reservoir Unmanned Aircraft Flying Area",
        "slug": "pandan-reservoir-uafa-from-jurong-east-mrt",
        "landmark_name": "Jurong East MRT (NS1/EW24)",
        "landmark_kind": "mrt_station",
        "lat": 1.3330895,
        "lng": 103.7423097,
    },
    {
        "key": "pandan:JEM (Jurong East mall)",
        "zone_key": "pandan",
        "zone_name": "Pandan Reservoir Unmanned Aircraft Flying Area",
        "slug": "pandan-reservoir-uafa-from-jem-jurong-east",
        "landmark_name": "JEM (Jurong East mall)",
        "landmark_kind": "building",
        "lat": 1.3332962,
        "lng": 103.7433912,
    },
    {
        "key": "pandan:Clementi MRT (EW23)",
        "zone_key": "pandan",
        "zone_name": "Pandan Reservoir Unmanned Aircraft Flying Area",
        "slug": "pandan-reservoir-uafa-from-clementi-mrt",
        "landmark_name": "Clementi MRT (EW23)",
        "landmark_kind": "mrt_station",
        "lat": 1.3153897,
        "lng": 103.7650466,
    },
    {
        "key": "labrador:Labrador Park MRT (CC27)",
        "zone_key": "labrador",
        "zone_name": "Radio Modellers Singapore",
        "slug": "radio-modellers-uafa-from-labrador-park-mrt",
        "landmark_name": "Labrador Park MRT (CC27)",
        "landmark_kind": "mrt_station",
        "lat": 1.2727917,
        "lng": 103.8009606,
    },
    {
        "key": "labrador:HarbourFront MRT (NE1/CC29)",
        "zone_key": "labrador",
        "zone_name": "Radio Modellers Singapore",
        "slug": "radio-modellers-uafa-from-harbourfront-mrt",
        "landmark_name": "HarbourFront MRT (NE1/CC29)",
        "landmark_kind": "mrt_station",
        "lat": 1.2654987,
        "lng": 103.8215735,
    },
]

ZONE_DESTINATIONS = {
    "dover": {
        "lat": 1.305652,
        "lng": 103.778615,
        "source_record_id": "caas_uafa_open_areas-0001-096628e814",
    },
    "pandan": {
        "lat": 1.319153,
        "lng": 103.736483,
        "source_record_id": "caas_uafa_open_areas-0002-214865ccb9",
    },
    "labrador": {
        "lat": 1.27166742899999,
        "lng": 103.802197169,
        "source_record_id": "caas_uafa_comm_areas-0001-edd332d721",
    },
}

SECTION_KIND_MAP = {
    "mapped_cycling_path": "mapped_cycling_path",
    "verified_connector": "verified_connector",
    "unverified_connector": "unverified_connector",
    "access_link": "access_link",
    "external_route": "road_link",
    "road_link": "road_link",
    "park_shared_path": "park_shared_path",
}


def _source_url(lat: float, lng: float) -> str:
    return f"https://www.openstreetmap.org/?mlat={lat:.7f}&mlon={lng:.7f}#map=18/{lat:.5f}/{lng:.5f}"


def _request_preview(landmark: dict[str, Any], destination: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps(
        {
            "start": {"lat": landmark["lat"], "lng": landmark["lng"]},
            "end": {"lat": destination["lat"], "lng": destination["lng"]},
            "preferences": {"pace": "conversational"},
        }
    ).encode()
    request = urllib.request.Request(
        API_URL,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)


def _sections(alternative: dict[str, Any]) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = []
    for section in alternative["sections"]:
        sections.append(
            {
                "name": section["name"],
                "kind": SECTION_KIND_MAP.get(section["section_kind"], "road_link"),
                "source_category": section["source_category"],
                "distance_m": section["distance_m"],
                "coords": section["geometry"]["coordinates"],
                "notes": section.get("note"),
            }
        )
    return sections


def _build_records(previews: dict[str, Any] | None) -> list[dict[str, Any]]:
    generated_at = datetime.now(UTC).isoformat()
    records: list[dict[str, Any]] = []
    for landmark in LANDMARKS:
        zone_key = landmark["zone_key"]
        destination = ZONE_DESTINATIONS[zone_key]
        if previews is not None:
            preview = previews.get(landmark["key"])
            if preview is None:
                raise SystemExit(f"Saved preview missing key: {landmark['key']}")
            alternative = {
                "geometry": preview["geometry"],
                "distance_m": preview["distance_m"],
                "duration_min_low": preview["duration_low"],
                "duration_min_high": preview["duration_high"],
                "sections": preview["sections"],
                "mapped_cycling_path_coverage_pct": preview.get("mapped_pct"),
                "fallback_used": preview.get("fallback", False),
                "router": preview.get("provider"),
                "evidence_summary": preview.get("evidence_summary"),
                "limitations": preview.get("limitations", []),
            }
        else:
            response = _request_preview(landmark, destination)
            alternative = response["alternatives"][0]
            alternative["limitations"] = response.get("limitations", [])
        records.append(
            {
                "slug": f"uav-access-{landmark['slug']}",
                "zone_key": zone_key,
                "zone_name": landmark["zone_name"],
                "zone_source_record_id": ZONE_DESTINATIONS[zone_key]["source_record_id"],
                "landmark_name": landmark["landmark_name"],
                "landmark_kind": landmark["landmark_kind"],
                "landmark_lat": landmark["lat"],
                "landmark_lng": landmark["lng"],
                "landmark_source_url": _source_url(landmark["lat"], landmark["lng"]),
                "zone_lat": destination["lat"],
                "zone_lng": destination["lng"],
                "distance_m": alternative["distance_m"],
                "duration_min_low": alternative["duration_min_low"],
                "duration_min_high": alternative["duration_min_high"],
                "mapped_coverage_pct": alternative.get("mapped_cycling_path_coverage_pct"),
                "fallback_used": alternative.get("fallback_used", False),
                "provider": alternative.get("router"),
                "generated_at": generated_at,
                "geometry": alternative["geometry"]["coordinates"],
                "sections": _sections(alternative),
                "evidence_summary": alternative.get("evidence_summary"),
                "limitations": alternative.get("limitations", []),
            }
        )
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previews", type=Path, help="Saved planner response JSON")
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()
    previews = json.loads(args.previews.read_text()) if args.previews else None
    records = _build_records(previews)
    # Sort each zone's routes by straight-line landmark distance is left to the
    # seeder, which knows the display geometry.
    body = pprint.pformat(records, width=110, sort_dicts=False)
    header = (
        '"""Pre-generated bicycle access routes to unmanned-aircraft flying areas.\n\n'
        "Generated by ``scripts/build_uav_access_routes.py``. Do not edit by hand.\n"
        "The generator asks the RideScapes planner; routes are labelled with their\n"
        "actual provider and evidence status. They are planning aids, not field\n"
        "verification or permission to fly.\n"
        '"""\n\n'
        "from __future__ import annotations\n\n"
        "from typing import Any\n\n"
        "UAV_ACCESS_ROUTES: list[dict[str, Any]] = "
    )
    args.out.write_text(header + body + "\n")
    print(f"Wrote {args.out} ({len(records)} routes)")


if __name__ == "__main__":
    main()
