#!/usr/bin/env python3
"""Download NParks datasets from data.gov.sg for fixture preparation.

Each dataset is written to its own empty directory under the requested output
root, together with a metadata JSON file. Network-only; no local imports from
the download directory are made.

Usage:
    python3 -I scripts/fetch_nparks_datasets.py --out backend/data/raw/nparks
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

API_BASE = "https://api-open.data.gov.sg/v1/public/api"
META_BASE = "https://api-production.data.gov.sg/v2/public/api"

DATASETS = {
    "parks_and_nature_reserves": "d_77d7ec97be83d44f61b85454f844382f",
    "nature_playgardens": "d_0bb9834ae2256f7840bd6cb5129d1113",
    "community_gardens": "d_f91a8b057cfb2bebf2e531ad8061e1c1",
    "nparks_tracks": "d_306cc1018cb733346681883ee6d73054",
    "heritage_road_green_buffers": "d_9233bdb05de067c3b3db21b836467a6a",
    "prohibited_drone_areas": "d_15457a8f67905fb6ed890fca2ebac5f7",
    "coastal_marine_habitat": "d_37d905893542417ee27c2f9153c08330",
    "tree_conservation_areas": "d_52b9eabe398353bd6acd9aee15b13f72",
    "park_connector_loop": "d_a69ef89737379f231d2ae93fd1c5707f",
    "heritage_trees": "d_644ff187b6d14d6316f47284a4a6c81f",
}

HEADERS = {"User-Agent": "RideScapes/1.0 (dataset fixture preparation)"}


def _get(url: str, timeout: float = 120.0) -> bytes:
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def _get_json(url: str) -> dict:
    return json.loads(_get(url).decode("utf-8"))


def download(dataset_id: str, target_dir: Path) -> dict:
    target_dir.mkdir(parents=True, exist_ok=True)
    if any(target_dir.iterdir()):
        raise SystemExit(f"Output directory must be empty: {target_dir}")

    metadata: dict = {}
    try:
        payload = _get_json(f"{META_BASE}/datasets/{dataset_id}/metadata")
        metadata = payload.get("data") or {}
    except (urllib.error.URLError, ValueError) as exc:
        print(f"  metadata unavailable: {exc}")

    download_url = None
    for attempt in range(8):
        try:
            payload = _get_json(f"{API_BASE}/datasets/{dataset_id}/initiate-download")
        except urllib.error.HTTPError as exc:
            if exc.code != 429:
                raise
            payload = {"code": 24}
        if payload.get("code") == 24:
            wait = 20 + attempt * 10
            print(f"  rate limited; sleeping {wait}s")
            time.sleep(wait)
            continue
        data = payload.get("data") or {}
        download_url = data.get("url")
        if download_url:
            break
        raise SystemExit(
            f"initiate-download failed for {dataset_id}: {payload.get('errorMsg') or payload}"
        )
    if not download_url:
        raise SystemExit(f"could not obtain a download URL for {dataset_id}")

    content = _get(download_url, timeout=300.0)
    target = target_dir / "source.geojson"
    target.write_bytes(content)

    manifest = {
        "dataset_id": dataset_id,
        "name": metadata.get("name"),
        "publisher": metadata.get("managedBy"),
        "format": metadata.get("format"),
        "source_url": f"https://data.gov.sg/datasets/{dataset_id}/view",
        "source_last_updated_at": metadata.get("lastUpdatedAt"),
        "retrieved_at": datetime.now(UTC).isoformat(),
        "dataset_size_bytes": metadata.get("datasetSize"),
        "downloaded_bytes": len(content),
        "file": target.name,
        "description": metadata.get("description"),
        "geo_json_properties": metadata.get("geoJsonMetadata", {}).get("properties", []),
    }
    (target_dir / "source.metadata.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, help="Root directory for per-dataset downloads")
    parser.add_argument("--only", nargs="*", choices=sorted(DATASETS), help="Limit to these slugs")
    args = parser.parse_args()

    root = Path(args.out).resolve()
    root.mkdir(parents=True, exist_ok=True)
    wanted = args.only or sorted(DATASETS)
    summary = {}
    for slug in wanted:
        dataset_id = DATASETS[slug]
        print(f"Downloading {slug} ({dataset_id})")
        existing = root / slug / "source.geojson"
        if existing.exists():
            print("  already downloaded; skipping")
            summary[slug] = {"status": "exists", "bytes": existing.stat().st_size}
            continue
        manifest = download(dataset_id, root / slug)
        summary[slug] = {
            "status": "downloaded",
            "bytes": manifest["downloaded_bytes"],
            "name": manifest["name"],
            "last_updated_at": manifest["source_last_updated_at"],
        }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
