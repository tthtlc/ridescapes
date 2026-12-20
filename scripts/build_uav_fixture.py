#!/usr/bin/env python3
"""Build the normalized unmanned-aircraft flying-zone fixture.

Inputs are untrusted downloaded snapshots kept outside the repository:

* ``--themes-dir``: JSON files saved from the OneMap Drone Query theme
  service (``theme_<queryName>.json``). The Drone Query tool is the map CAAS
  points the public to; the theme responses are session-gated rather than a
  documented bulk API, so a snapshot is archived here for reproducibility.
  To refresh: load ``https://www.onemap.gov.sg/droneQuery`` with a cookie jar,
  read ``/omapi/ss/mobilethemes`` for the query names, then save
  ``/omapi/om/api/private/themesvc/retrieveTheme?queryName=<name>`` for each
  layer listed in ``_THEME_LAYERS``.
* ``--nparks``: the data.gov.sg GeoJSON for dataset
  ``d_15457a8f67905fb6ed890fca2ebac5f7`` (NParks prohibited drone areas).

The two designated UAFA polygons are transcribed from CAAS AIP ENR 5.5
(coordinates in degrees/minutes/seconds, up to 200 ft AMSL) because OneMap
publishes point markers for them. The AIP is authoritative for the boundary.

Output: ``backend/data/fixtures/uav_zones_<date>.geojson`` and its provenance
JSON. This script performs no database writes and never modifies source data.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "backend" / "data" / "fixtures" / "uav_zones_2026-11-27.geojson"

NPARKS_DATASET_ID = "d_15457a8f67905fb6ed890fca2ebac5f7"
NPARKS_URL = f"https://data.gov.sg/datasets/{NPARKS_DATASET_ID}/view"
ONEMAP_DRONE_URL = "https://www.onemap.gov.sg/droneQuery"
CAAS_NO_FLY_URL = "https://www.caas.gov.sg/unmanned-aircraft/no-fly-zones-and-ua-flying-areas/"
CAAS_AIP_URL = (
    "https://aim-sg.caas.gov.sg/aim-content/uploads/aip/17-SEP-2026/AIP/"
    "2026-09-03-000000/pdf/SG-ENR-5.5.pdf"
)

SINGAPORE_BOUNDS = (1.10, 1.55, 103.55, 104.20)  # lat south/north, lng west/east

# CAAS AIP ENR 5.5, section 4.2 and 5.1. DDMMSS N / DDDMMSS E converted below.
_AIP_UAFA = {
    "dover": {
        "name": "Dover Road Unmanned Aircraft Flying Area",
        "coordinates": [
            "011824N 1034642E",
            "011823N 1034641E",
            "011818N 1034642E",
            "011818N 1034644E",
            "011824N 1034643E",
        ],
        "altitude_limit_ft": 200,
        "aip_reference": "ENR 5.5 section 4.2",
    },
    "pandan": {
        "name": "Pandan Reservoir Unmanned Aircraft Flying Area",
        "coordinates": [
            "011905N 1034414E",
            "011905N 1034427E",
            "011854N 1034426E",
            "011854N 1034414E",
        ],
        "altitude_limit_ft": 200,
        "aip_reference": "ENR 5.5 section 5.1",
    },
}

# OneMap layer definition -> normalized zone classification.
_THEME_LAYERS = {
    "boundary_5km": {
        "source_slug": "caas_uav_zone_layers",
        "zone_kind": "aerodrome_proximity",
        "restriction_status": "permit_required",
        "authority": "Civil Aviation Authority of Singapore",
        "source_url": ONEMAP_DRONE_URL,
        "altitude_limit_ft": None,
        "name_prefix": "",
        "notes": (
            "Within 5 km of an aerodrome. Unmanned aircraft operations are not allowed unless a permit "
            "has been obtained from CAAS."
        ),
    },
    "prohibited_areas": {
        "source_slug": "caas_uav_zone_layers",
        "zone_kind": "prohibited_area",
        "restriction_status": "prohibited",
        "authority": "Civil Aviation Authority of Singapore",
        "source_url": ONEMAP_DRONE_URL,
        "altitude_limit_ft": None,
        "name_prefix": "Prohibited area ",
        "notes": "Flying of unmanned aircraft is not allowed in this prohibited area.",
    },
    "restricted_areaspoly": {
        "source_slug": "caas_uav_zone_layers",
        "zone_kind": "restricted_area",
        "restriction_status": "permit_required",
        "authority": "Civil Aviation Authority of Singapore",
        "source_url": ONEMAP_DRONE_URL,
        "altitude_limit_ft": None,
        "name_prefix": "Restricted area ",
        "notes": "Unauthorised aerial activity is not allowed. CAAS authorisation is required.",
    },
    "danger_areas": {
        "source_slug": "caas_uav_zone_layers",
        "zone_kind": "danger_area",
        "restriction_status": "permit_required",
        "authority": "Civil Aviation Authority of Singapore",
        "source_url": ONEMAP_DRONE_URL,
        "altitude_limit_ft": None,
        "name_prefix": "Danger area ",
        "notes": "Flying of unmanned aircraft is not allowed unless a permit has been obtained from CAAS.",
    },
    "mha_uav_2015": {
        "source_slug": "mha_uav_protected",
        "zone_kind": "protected_area",
        "restriction_status": "prohibited",
        "authority": "Ministry of Home Affairs",
        "source_url": ONEMAP_DRONE_URL,
        "altitude_limit_ft": None,
        "name_prefix": "",
        "notes": (
            "Protected area under the Air Navigation Act. Treat as no-fly unless an authorisation has "
            "been granted; check OneMap and the current Act before operating."
        ),
    },
    "caas_uafa_open_areas": {
        "source_slug": "caas_uav_zone_layers",
        "zone_kind": "open_uafa",
        "restriction_status": "recommended",
        "authority": "Civil Aviation Authority of Singapore",
        "source_url": CAAS_AIP_URL,
        "altitude_limit_ft": 200,
        "name_prefix": "",
        "notes": (
            "Designated Unmanned Aircraft Flying Area (UAFA), open use, up to 200 ft AMSL. The UAFA "
            "designation does not replace landowner permission or other current restrictions; confirm "
            "the exact point and conditions on OneMap before flying."
        ),
    },
    "caas_uafa_comm_areas": {
        "source_slug": "caas_uav_zone_layers",
        "zone_kind": "community_uafa",
        "restriction_status": "conditional",
        "authority": "Civil Aviation Authority of Singapore",
        "source_url": ONEMAP_DRONE_URL,
        "altitude_limit_ft": None,
        "name_prefix": "",
        "description_override": (
            "Community-led Unmanned Aircraft Flying Area. Contact the operator for current site "
            "rules, membership arrangements and access before flying."
        ),
        "notes": (
            "Community-led UAFA. This is not an unrestricted public flying site: contact the operator "
            "and check current site rules before flying."
        ),
    },
    "tra_poly": {
        "source_slug": "caas_uav_zone_layers",
        "zone_kind": "temporary_restricted_area",
        "restriction_status": "permit_required",
        "authority": "Civil Aviation Authority of Singapore",
        "source_url": ONEMAP_DRONE_URL,
        "altitude_limit_ft": None,
        "name_prefix": "",
        "notes": (
            "Temporary Restricted Area snapshot. Temporary restrictions change frequently; a snapshot "
            "cannot establish whether a TRA is active today. Check OneMap."
        ),
    },
}


def _ddmmss(value: str) -> float:
    """Convert ``011824N`` / ``1034642E`` to decimal degrees."""
    hemisphere = value[-1].upper()
    digits = value[:-1]
    degrees = int(digits[:-4])
    minutes = int(digits[-4:-2])
    seconds = int(digits[-2:])
    decimal = degrees + minutes / 60 + seconds / 3600
    if hemisphere in {"S", "W"}:
        decimal = -decimal
    return round(decimal, 8)


def _aip_polygon(entry: dict[str, Any]) -> list[list[float]]:
    ring: list[list[float]] = []
    for token in entry["coordinates"]:
        north, east = token.split()
        ring.append([_ddmmss(east), _ddmmss(north)])
    if ring[0] != ring[-1]:
        ring.append(ring[0])
    return ring


def _ring_area(ring: list[list[float]]) -> float:
    """Signed planar area, used only to deduplicate/reject degenerate rings."""
    total = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:], strict=False):
        total += x1 * y2 - x2 * y1
    return total / 2


def _normalize_ring(ring: list[list[float]]) -> list[list[float]]:
    """Drop duplicate consecutive points, close the ring and enforce orientation."""
    cleaned: list[list[float]] = []
    for point in ring:
        coordinate = [round(float(point[0]), 8), round(float(point[1]), 8)]
        if not cleaned or cleaned[-1] != coordinate:
            cleaned.append(coordinate)
    if len(cleaned) < 4:
        raise ValueError("polygon ring has fewer than four distinct coordinates")
    if cleaned[0] != cleaned[-1]:
        cleaned.append(cleaned[0])
    if _ring_area(cleaned) > 0:
        cleaned.reverse()
    return cleaned


def _one_map_geometry(row: dict[str, Any]) -> dict[str, Any]:
    kind = row.get("Type")
    if kind == "Point":
        lat, lng = (float(part) for part in str(row["LatLng"]).split(",")[:2])
        return {"type": "Point", "coordinates": [round(lng, 8), round(lat, 8)]}
    if kind == "Polygon":
        # OneMap serializes separate polygon parts (MultiPolygon members) with
        # ";" between parts and "|" between vertices.
        parts = [part for part in str(row["LatLng"]).split(";") if part.strip()]
        rings: list[list[list[float]]] = []
        for part in parts:
            points = []
            for token in part.split("|"):
                lat, lng = (float(value) for value in token.split(",")[:2])
                points.append([lng, lat])
            rings.append(_normalize_ring(points))
        if len(rings) == 1:
            return {"type": "Polygon", "coordinates": rings}
        return {"type": "MultiPolygon", "coordinates": [[ring] for ring in rings]}
    raise ValueError(f"unsupported OneMap geometry type {kind!r}")


def _label_point(geometry: dict[str, Any]) -> tuple[float, float] | None:
    if geometry["type"] == "Point":
        lng, lat = geometry["coordinates"]
        return round(lat, 8), round(lng, 8)
    if geometry["type"] == "Polygon":
        ring = geometry["coordinates"][0][:-1]
    elif geometry["type"] == "MultiPolygon":
        ring = geometry["coordinates"][0][0][:-1]
    else:
        return None
    # A vertex is preferable to a centroid for a concave park boundary: it is
    # guaranteed to be on the mapped area. The first vertex is the source's
    # own starting point, not an invented location.
    lng, lat = ring[0]
    return round(lat, 8), round(lng, 8)


def _geometry_points(geometry: dict[str, Any]) -> list[list[float]]:
    if geometry["type"] == "Point":
        return [geometry["coordinates"]]
    if geometry["type"] == "Polygon":
        return [point for ring in geometry["coordinates"] for point in ring]
    if geometry["type"] == "MultiPolygon":
        return [
            point
            for polygon in geometry["coordinates"]
            for ring in polygon
            for point in ring
        ]
    return []


def _within_singapore(geometry: dict[str, Any]) -> bool:
    south, north, west, east = SINGAPORE_BOUNDS
    return all(
        west <= point[0] <= east and south <= point[1] <= north
        for point in _geometry_points(geometry)
    )


def _slug(value: str) -> str:
    cleaned = "".join(character.lower() if character.isalnum() else "-" for character in value)
    return "-".join(part for part in cleaned.split("-") if part)[:80]


def _record_id(layer: str, name: str, geometry: dict[str, Any], index: int) -> str:
    anchor = _geometry_points(geometry)[0] if _geometry_points(geometry) else []
    digest = hashlib.sha1(
        json.dumps([layer, name, anchor], separators=(",", ":")).encode()
    ).hexdigest()[:10]
    return f"{layer}-{index:04d}-{digest}"


def _theme_features(theme_dir: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    features: list[dict[str, Any]] = []
    layer_meta: dict[str, Any] = {}
    for query_name, definition in _THEME_LAYERS.items():
        path = theme_dir / f"theme_{query_name}.json"
        if not path.exists():
            raise SystemExit(f"Missing OneMap theme snapshot: {path}")
        rows = json.loads(path.read_text())["SrchResults"]
        meta, rows = rows[0], rows[1:]
        layer_meta[query_name] = {
            "theme_name": meta.get("Theme_Name"),
            "owner": meta.get("Owner"),
            "source_updated_at": meta.get("DateTime"),
            "published_at": meta.get("Published_Date"),
            "feature_count": len(rows),
        }
        for index, row in enumerate(rows, start=1):
            name = str(row.get("NAME") or row.get("MAPTIP") or f"{query_name}-{index}").strip()
            geometry = _one_map_geometry(row)
            if not _within_singapore(geometry):
                raise SystemExit(f"Feature outside Singapore bounds: {query_name} {name}")
            source_attributes = {
                key: value for key, value in row.items() if key != "LatLng"
            }
            source_attributes["source_latlng_converted_to_geometry"] = True
            features.append(
                {
                    "type": "Feature",
                    "geometry": geometry,
                    "properties": {
                        "source_slug": definition["source_slug"],
                        "source_record_id": _record_id(query_name, name, geometry, index),
                        "name": f"{definition['name_prefix']}{name}".strip(),
                        "zone_kind": definition["zone_kind"],
                        "restriction_status": definition["restriction_status"],
                        "authority": definition["authority"],
                        "description": definition.get("description_override")
                        or str(row.get("DESCRIPTION") or "").strip(),
                        "restriction_text": definition.get("description_override")
                        or str(row.get("DESCRIPTION") or "").strip(),
                        "altitude_limit_ft": definition["altitude_limit_ft"],
                        "source_url": definition["source_url"],
                        "source_updated_at": meta.get("DateTime"),
                        "effective_from": None,
                        "effective_to": None,
                        "label_lat": _label_point(geometry)[0] if _label_point(geometry) else None,
                        "label_lng": _label_point(geometry)[1] if _label_point(geometry) else None,
                        "notes": definition["notes"],
                        "source_layer": query_name,
                        "source_attributes": source_attributes,
                    },
                }
            )
    return features, layer_meta


def _apply_uafa_overrides(features: list[dict[str, Any]]) -> None:
    """Use the AIP polygon boundary for the two open-use UAFAs.

    OneMap publishes a point marker at the access point. The AIP publishes the
    legal boundary. Both are retained: the polygon is the displayed geometry,
    and the OneMap marker becomes the label/access point.
    """
    overrides = {
        "Dover Road Unmanned Aircraft Flying Area": _AIP_UAFA["dover"],
        "Pandan Reservoir Unmanned Aircraft Flying Area": _AIP_UAFA["pandan"],
    }
    for feature in features:
        properties = feature["properties"]
        if properties["zone_kind"] != "open_uafa":
            continue
        override = overrides.get(properties["name"])
        if override is None:
            continue
        marker = feature["geometry"]["coordinates"] if feature["geometry"]["type"] == "Point" else None
        ring = _aip_polygon(override)
        feature["geometry"] = {"type": "Polygon", "coordinates": [ring]}
        properties["source_url"] = CAAS_AIP_URL
        properties["source_attributes"]["aip_reference"] = override["aip_reference"]
        properties["source_attributes"]["onemap_marker"] = marker
        properties["altitude_limit_ft"] = override["altitude_limit_ft"]
        properties["description"] = (
            f"Designated Unmanned Aircraft Flying Area (UAFA) boundary from CAAS AIP ENR 5.5, "
            f"up to {override['altitude_limit_ft']} ft AMSL. The OneMap marker is the mapped access "
            "point; the polygon is the published boundary."
        )
        properties["restriction_text"] = (
            "Open-use UAFA. Fly within the designated boundary and altitude limit, and only where "
            "landowner or site permission allows. Check OneMap for current restrictions."
        )
        properties["label_lat"], properties["label_lng"] = (
            (round(marker[1], 8), round(marker[0], 8)) if marker else _label_point(feature["geometry"])
        )
        properties["notes"] = (
            "Designated Unmanned Aircraft Flying Area (UAFA) boundary from CAAS AIP ENR 5.5, "
            "up to 200 ft AMSL. The map marker is the OneMap access point; the polygon is the "
            "published boundary. The UAFA designation does not replace landowner permission or "
            "other current restrictions. Check OneMap before flying."
        )


def _apply_tra_effective_window(features: list[dict[str, Any]]) -> None:
    for feature in features:
        if feature["properties"]["zone_kind"] != "temporary_restricted_area":
            continue
        # Last published window in the F1 2026 description ends 12 Oct 03:00 SGT.
        feature["properties"]["effective_from"] = "2026-10-08T14:00:00+08:00"
        feature["properties"]["effective_to"] = "2026-10-12T03:00:00+08:00"


def _nparks_features(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text())
    if payload.get("type") != "FeatureCollection":
        raise SystemExit("NParks input is not a GeoJSON FeatureCollection")
    features: list[dict[str, Any]] = []
    for index, feature in enumerate(payload["features"], start=1):
        geometry = feature.get("geometry") or {}
        if geometry.get("type") not in {"Polygon", "MultiPolygon"}:
            raise SystemExit(f"NParks feature {index} has unexpected geometry {geometry.get('type')!r}")
        if not _within_singapore(geometry):
            raise SystemExit(f"NParks feature {index} is outside Singapore bounds")
        properties = feature.get("properties") or {}
        name = str(properties.get("PARK_NAME") or f"NParks prohibited area {index}").strip()
        record_id = str(properties.get("INC_CRC") or properties.get("OBJECTID") or index)
        reason = str(properties.get("REASON") or "").strip()
        label_lat, label_lng = _label_point(geometry) or (None, None)
        features.append(
            {
                "type": "Feature",
                "geometry": geometry,
                "properties": {
                    "source_slug": "nparks_uav_prohibited",
                    "source_record_id": f"nparks-{record_id}",
                    "name": name,
                    "zone_kind": "nparks_prohibited",
                    "restriction_status": "prohibited",
                    "authority": "National Parks Board",
                    "description": reason,
                    "restriction_text": reason,
                    "altitude_limit_ft": None,
                    "source_url": NPARKS_URL,
                    "source_updated_at": "2026-10-29T10:06:49+08:00",
                    "effective_from": None,
                    "effective_to": None,
                    "label_lat": label_lat,
                    "label_lng": label_lng,
                    "notes": (
                        "Official NParks prohibited drone flying area. A mapped boundary is not a "
                        "field inspection and park rules can change; check current notices and OneMap."
                    ),
                    "source_layer": "drone_no_fly",
                    "source_attributes": properties,
                },
            }
        )
    return features


def _checksum(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--themes-dir", type=Path, required=True)
    parser.add_argument("--nparks", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--version", default="uav-2026-11-27")
    args = parser.parse_args()

    onemap_features, layer_meta = _theme_features(args.themes_dir)
    nparks_features = _nparks_features(args.nparks)
    features = [*onemap_features, *nparks_features]
    _apply_uafa_overrides(features)
    _apply_tra_effective_window(features)

    seen: set[tuple[str, str]] = set()
    for feature in features:
        key = (feature["properties"]["source_slug"], feature["properties"]["source_record_id"])
        if key in seen:
            raise SystemExit(f"Duplicate source record id: {key}")
        seen.add(key)

    payload = {
        "type": "FeatureCollection",
        "name": "RideScapes UAV flying zones snapshot",
        "features": features,
    }
    content = json.dumps(payload, separators=(",", ":"), sort_keys=False).encode()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(content)

    counts: dict[str, int] = {}
    for feature in features:
        slug = feature["properties"]["source_slug"]
        counts[slug] = counts.get(slug, 0) + 1

    provenance = {
        "name": "Singapore unmanned aircraft flying-zone snapshot",
        "version": args.version,
        "retrieved_at": datetime.now(UTC).isoformat(),
        "generated_by": "scripts/build_uav_fixture.py",
        "checksum_sha256": _checksum(content),
        "feature_count": len(features),
        "counts_by_source": counts,
        "sources": {
            "caas_uav_zone_layers": {
                "name": "OneMap Drone Query — CAAS no-fly zones and UAFA layers",
                "publisher": "Civil Aviation Authority of Singapore",
                "source_url": ONEMAP_DRONE_URL,
                "caas_reference": CAAS_NO_FLY_URL,
                "aip_uafa_reference": CAAS_AIP_URL,
                "access_method": (
                    "Snapshot of the layers displayed by the OneMap Drone Query tool. The tool's "
                    "theme responses were retrieved on 2026-11-27; this is not a documented bulk API."
                ),
                "layer_metadata": {
                    key: value
                    for key, value in layer_meta.items()
                    if key
                    in {
                        "boundary_5km",
                        "prohibited_areas",
                        "restricted_areaspoly",
                        "danger_areas",
                        "caas_uafa_open_areas",
                        "caas_uafa_comm_areas",
                        "tra_poly",
                    }
                },
                "modifications": (
                    "Source LatLng strings converted to GeoJSON coordinates exactly; Dover Road and "
                    "Pandan Reservoir UAFA point markers replaced by the AIP ENR 5.5 boundary polygons, "
                    "with the OneMap marker retained in source_attributes.onemap_marker."
                ),
                "license_note": (
                    "OneMap © Singapore Land Authority. CAAS layer terms apply. This demo snapshot is "
                    "attributed in the UI; verify terms before any production redistribution."
                ),
            },
            "nparks_uav_prohibited": {
                "name": "Prohibited Drone flying areas at NParks Nature Reserves, Nature Parks and Gardens",
                "publisher": "National Parks Board",
                "dataset_id": NPARKS_DATASET_ID,
                "source_url": NPARKS_URL,
                "license": "Singapore Open Data Licence (data.gov.sg)",
                "attribution": (
                    "Contains information from the NParks prohibited drone flying areas dataset, "
                    "National Parks Board, via data.gov.sg."
                ),
                "source_last_updated_at": "2026-10-29T10:06:49+08:00",
                "modifications": "None; source attributes and geometry retained.",
            },
            "mha_uav_protected": {
                "name": "Protected Areas under the Air Navigation Act (OneMap Drone Query layer)",
                "publisher": "Ministry of Home Affairs",
                "source_url": ONEMAP_DRONE_URL,
                "access_method": (
                    "Snapshot of the OneMap Drone Query 'Protected Areas under Air Navigation Act' layer "
                    "retrieved on 2026-11-27."
                ),
                "modifications": "Source LatLng strings converted to GeoJSON coordinates exactly.",
                "license_note": (
                    "OneMap © Singapore Land Authority. MHA layer terms apply. This demo snapshot is "
                    "attributed in the UI; verify terms before any production redistribution."
                ),
                "layer_metadata": layer_meta["mha_uav_2015"],
            },
        },
        "usage_note": (
            "This layer is a point-in-time snapshot for trip planning. It is not exhaustive, not a "
            "permit, and not legal advice. Temporary restrictions and permit rules change; OneMap's "
            "Drone Query is the authoritative check before every flight."
        ),
    }
    provenance_path = args.out.with_suffix(args.out.suffix + ".provenance.json")
    provenance_path.write_text(json.dumps(provenance, indent=2) + "\n")

    print(f"Wrote {args.out} ({len(features)} features, {len(content)} bytes)")
    print(f"Wrote {provenance_path}")
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
