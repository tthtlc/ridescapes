#!/usr/bin/env python3
"""Prepare compact, provenance-labelled demo fixtures from downloaded open data.

Run from the repository root with the backend virtualenv:
    backend/.venv/bin/python scripts/prepare_fixtures.py
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

from shapely.geometry import Point, shape

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "backend" / "data" / "raw"
FIXTURES = ROOT / "backend" / "data" / "fixtures"
sys.path.insert(0, str(ROOT / "backend"))

from app.seeds.demo_content import (  # noqa: E402
    HERITAGE_ROUTE,
    NATURE_ROUTE,
    PHOTO_ROUTE,
    SOCIAL_ROUTE,
)

DOWNLOADED_AT = "2026-11-22T06:40:00Z"
LAMP_CLIP_BUFFER_M = 250.0


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1_048_576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def copy_with_manifest(source: Path, target: Path, provenance: dict) -> None:
    shutil.copyfile(source, target)
    manifest = {
        **provenance,
        "fixture_file": target.name,
        "fixture_bytes": target.stat().st_size,
        "fixture_sha256": sha256(target),
        "prepared_at": datetime.now(UTC).isoformat(),
    }
    (target.with_suffix(target.suffix + ".provenance.json")).write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


def clip_lamps(source: Path, target: Path) -> int:
    from shapely.geometry import LineString

    lines = []
    for route in (HERITAGE_ROUTE, NATURE_ROUTE, PHOTO_ROUTE, SOCIAL_ROUTE):
        lines.append(LineString([(lng, lat) for lng, lat in route["geometry"]]))
    deg_buffer = LAMP_CLIP_BUFFER_M / 111_320.0
    payload = json.loads(source.read_text(encoding="utf-8"))
    features = []
    for feature in payload["features"]:
        coords = (feature.get("geometry") or {}).get("coordinates") or []
        if len(coords) < 2:
            continue
        point = Point(coords[0], coords[1])
        if any(line.distance(point) <= deg_buffer for line in lines):
            features.append(feature)
    output = {
        "type": "FeatureCollection",
        "name": "LTA Lamp Post - demo corridor clip",
        "features": features,
        "properties": {
            "clipped": True,
            "clip_buffer_m": LAMP_CLIP_BUFFER_M,
            "clip_geometry": "250 m around the four demo route lines",
            "completeness_note": (
                "This clip is for demo size only. It is not a complete lamp inventory; absence from the clip is "
                "not evidence that no lamp exists. Production ingestion uses the full dataset."
            ),
        },
    }
    target.write_text(json.dumps(output, separators=(",", ":")), encoding="utf-8")
    return len(features)


def main() -> None:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    cycling = RAW / "cycling_paths" / "cycling_paths.geojson"
    hdb = RAW / "hdb_under_construction" / "hdb.geojson"
    lamps = RAW / "lamp_posts" / "lamp_posts.geojson"
    for path in (cycling, hdb, lamps):
        if not path.exists():
            raise SystemExit(f"Missing raw dataset: {path}")

    copy_with_manifest(
        cycling,
        FIXTURES / "lta_cycling_paths_2026-07-14.geojson",
        {
            "name": "Cycling Path Network (GEOJSON)",
            "publisher": "Land Transport Authority",
            "dataset_id": "d_8f468b25193f64be8a16fa7d8f60f553",
            "source_url": "https://data.gov.sg/datasets/d_8f468b25193f64be8a16fa7d8f60f553/view",
            "license": "Singapore Open Data Licence (data.gov.sg)",
            "retrieved_at": DOWNLOADED_AT,
            "source_last_updated_at": "2026-07-14T10:06:45+08:00",
            "attribution": "Contains information from the Cycling Path Network (GEOJSON) dataset, Land Transport Authority, via data.gov.sg.",
            "modifications": "None. Full official snapshot archived for reproducible demo ingestion.",
            "usage_note": "Mapped geometry is not field verification of rideability, access, lighting or traffic conditions.",
        },
    )
    copy_with_manifest(
        hdb,
        FIXTURES / "hdb_under_construction_2026-09-04.geojson",
        {
            "name": "HDB Cycling Paths Under-Construction (GEOJSON)",
            "publisher": "Housing & Development Board",
            "dataset_id": "d_9e363d0eb7910dc7f53c44e4fe654586",
            "source_url": "https://data.gov.sg/datasets/d_9e363d0eb7910dc7f53c44e4fe654586/view",
            "license": "Singapore Open Data Licence (data.gov.sg)",
            "retrieved_at": DOWNLOADED_AT,
            "source_last_updated_at": "2026-09-04T10:06:48+08:00",
            "attribution": "Contains information from the HDB Cycling Paths Under-Construction (GEOJSON) dataset, Housing & Development Board, via data.gov.sg.",
            "modifications": "None. Full snapshot archived.",
            "usage_note": "Planned/under-construction only. Never part of the operational routing network.",
        },
    )
    count = clip_lamps(lamps, FIXTURES / "lta_lamp_posts_demo_clip_2026-10-06.geojson")
    (FIXTURES / "lta_lamp_posts_demo_clip_2026-10-06.geojson.provenance.json").write_text(
        json.dumps(
            {
                "name": "LTA Lamp Post - demo corridor clip",
                "publisher": "Land Transport Authority",
                "dataset_id": "d_ca109de3e83efdd9a10bc5f3dda70a98",
                "source_url": "https://data.gov.sg/datasets/d_ca109de3e83efdd9a10bc5f3dda70a98/view",
                "license": "Singapore Open Data Licence (data.gov.sg)",
                "retrieved_at": DOWNLOADED_AT,
                "source_last_updated_at": "2026-10-06T10:07:04+08:00",
                "attribution": "Contains information from the LTA Lamp Post dataset, Land Transport Authority, via data.gov.sg.",
                "modifications": (
                    f"Clipped to {LAMP_CLIP_BUFFER_M:.0f} m around the four demo route lines. "
                    f"{count} of the full dataset's features retained. This is a demo size reduction, not a completeness filter."
                ),
                "usage_note": "Mapped-lamp proximity only; not lighting coverage and not proof of illumination or night safety.",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (FIXTURES / "README.md").write_text(
        "# Demo dataset fixtures\n\n"
        "These files are archived snapshots of Singapore open data, prepared on 2026-11-22 for reproducible\n"
        "demo ingestion. Each `.provenance.json` records the dataset ID, publisher, source URL, licence,\n"
        "retrieval time, checksum and any modification.\n\n"
        "- `lta_cycling_paths_2026-07-14.geojson`: full official LTA cycling-path snapshot (8523 features).\n"
        "- `hdb_under_construction_2026-09-04.geojson`: full HDB under-construction snapshot (planning only).\n"
        "- `lta_lamp_posts_demo_clip_2026-10-06.geojson`: size-reduced clip around the demo routes. This is\n"
        "  not a complete inventory; absence is not evidence that a lamp does not exist.\n\n"
        "These snapshots are not a live feed. Production should use the scheduled ingestion jobs so the\n"
        "active dataset version and retrieval timestamps reflect the source. Do not use the demo clip for\n"
        "claims about lamp coverage.\n",
        encoding="utf-8",
    )
    print(json.dumps({"lamp_clip_features": count, "fixtures": str(FIXTURES)}, indent=2))


if __name__ == "__main__":
    main()
