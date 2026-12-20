#!/usr/bin/env python3
"""Copy downloaded NParks GeoJSON snapshots into committed fixtures.

Reads the per-dataset ``source.metadata.json`` produced by
``scripts/fetch_nparks_datasets.py`` and writes a dated fixture plus a
``.provenance.json`` manifest. The full published snapshot is archived; no
geometry is clipped or simplified.

Usage:
    backend/.venv/bin/python -I scripts/prepare_nparks_fixtures.py \
        --raw backend/data/raw/nparks --fixtures backend/data/fixtures
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path

FIXTURE_NAMES = {
    "parks_and_nature_reserves": "nparks_parks_nature_reserves_2026-11-27.geojson",
    "nparks_tracks": "nparks_tracks_2026-10-30.geojson",
    "nature_playgardens": "nparks_nature_playgardens_2026-11-11.geojson",
    "community_gardens": "nparks_community_gardens_2024-11-21.geojson",
    "heritage_road_green_buffers": "nparks_heritage_road_green_buffers_2026-10-29.geojson",
    "coastal_marine_habitat": "nparks_coastal_marine_habitat_2026-10-29.geojson",
    "tree_conservation_areas": "nparks_tree_conservation_areas_2026-10-29.geojson",
    "heritage_trees": "nparks_heritage_trees_2026-10-29.geojson",
}

ATTRIBUTION = (
    "Contains information from the {name} dataset, National Parks Board, via data.gov.sg."
)
USAGE_NOTES = {
    "parks_and_nature_reserves": (
        "Indicative managed-area boundaries only; not a legal survey or an access/opening-hours "
        "statement. Reference layer, never part of the routing graph."
    ),
    "nparks_tracks": (
        "Indicative tracks with source ALLOW_* attributes. Attributes can be incomplete or stale; "
        "signage and ground conditions govern. Not a field-verified cycling route."
    ),
    "nature_playgardens": (
        "Location only; play features and opening arrangements can change. Check NParks before "
        "travelling."
    ),
    "community_gardens": (
        "Indicative access locations; a registered community garden may not be publicly "
        "accessible. Check with the garden operator."
    ),
    "heritage_road_green_buffers": (
        "Indicative buffer extents; works within a buffer require approval. Not a legal survey."
    ),
    "coastal_marine_habitat": (
        "Historical 2010/2011 habitat baseline, not current extent, condition or public access."
    ),
    "tree_conservation_areas": (
        "Indicative gazetted boundaries; check the current Parks and Trees Act and NParks guidance."
    ),
    "heritage_trees": (
        "Mapped Heritage Trees are not public access points; do not disturb the tree or root zone."
    ),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1_048_576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", default="backend/data/raw/nparks")
    parser.add_argument("--fixtures", default="backend/data/fixtures")
    args = parser.parse_args()
    raw_root = Path(args.raw).resolve()
    fixtures = Path(args.fixtures).resolve()
    fixtures.mkdir(parents=True, exist_ok=True)

    summary = {}
    for slug, fixture_name in FIXTURE_NAMES.items():
        source = raw_root / slug / "source.geojson"
        metadata_path = raw_root / slug / "source.metadata.json"
        if not source.exists() or not metadata_path.exists():
            raise SystemExit(f"Missing downloaded dataset: {source} or {metadata_path}")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        target = fixtures / fixture_name
        shutil.copyfile(source, target)
        manifest = {
            "name": metadata.get("name"),
            "publisher": metadata.get("publisher"),
            "dataset_id": metadata.get("dataset_id"),
            "source_url": metadata.get("source_url"),
            "license": "Singapore Open Data Licence (data.gov.sg)",
            "retrieved_at": metadata.get("retrieved_at"),
            "source_last_updated_at": metadata.get("source_last_updated_at"),
            "attribution": ATTRIBUTION.format(name=metadata.get("name")),
            "modifications": "None. Full official snapshot archived for reproducible demo ingestion.",
            "usage_note": USAGE_NOTES[slug],
            "fixture_file": target.name,
            "fixture_bytes": target.stat().st_size,
            "fixture_sha256": sha256(target),
            "prepared_at": datetime.now(UTC).isoformat(),
        }
        (target.with_suffix(target.suffix + ".provenance.json")).write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        summary[slug] = {"fixture": fixture_name, "bytes": target.stat().st_size}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
