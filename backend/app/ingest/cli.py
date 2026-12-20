"""Command-line dataset ingestion and content-package validation."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys

from app.core.config import settings
from app.db.session import AsyncSessionLocal, engine
from app.ingest.bicycle_parking import ingest_bicycle_parking
from app.ingest.content import validate_package
from app.ingest.cycling_paths import ingest_cycling_paths
from app.ingest.lamps import ingest_lamp_posts
from app.ingest.nparks_reference import ingest_nparks_dataset
from app.ingest.osm import ingest_osm_supplementary
from app.ingest.pcn import ingest_park_connectors
from app.ingest.planned import ingest_hdb_under_construction, ingest_ura_planning
from app.ingest.uav_zones import ingest_uav_zones
from app.models.enums import NparksDatasetKind


def _parse_bbox(value: str) -> tuple[float, float, float, float]:
    parts = [float(item) for item in value.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("bbox must be minLng,minLat,maxLng,maxLat")
    return tuple(parts)  # type: ignore[return-value]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ridescapes-ingest",
        description="Import Singapore datasets with validation, provenance and versioning.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def common(name: str, help_text: str) -> argparse.ArgumentParser:
        command = sub.add_parser(name, help=help_text)
        command.add_argument("--file", help="Local GeoJSON/JSON file; avoids a network download")
        command.add_argument("--url", help="Dataset URL")
        command.add_argument("--version", help="Explicit dataset version label")
        command.add_argument("--dry-run", action="store_true", help="Validate and report without writing")
        return command

    common("cycling-paths", "LTA Cycling Path Network")
    common("pcn", "NParks Park Connector Loop")
    common("bicycle-parking", "LTA Bicycle Rack (GEOJSON)")
    common("uav-zones", "Normalized UAV flying-zone snapshot")
    nparks = common("nparks-reference", "Official NParks reference dataset (parks, tracks, trees, habitat)")
    nparks.add_argument(
        "--dataset",
        required=True,
        choices=[kind.value for kind in NparksDatasetKind],
        help="NParks dataset to import",
    )
    common("lamp-posts", "LTA Lamp Post")
    common("hdb-under-construction", "HDB Cycling Paths Under-Construction")
    common("ura-planning", "URA Master Plan cycling planning layer (manual file required)")
    osm = common("osm-supplementary", "OpenStreetMap supplementary lamps/viewpoints")
    osm.add_argument("--bbox", type=_parse_bbox, help="minLng,minLat,maxLng,maxLat for an Overpass query")
    osm.add_argument("--limit", type=int, default=20000)

    validate = sub.add_parser("validate-content", help="Validate a manually curated content package")
    validate.add_argument("--kind", choices=["heritage", "nature", "photo"], required=True)
    validate.add_argument("--package", required=True, help="Path to a JSON content package")
    return parser


async def _dispatch(args: argparse.Namespace, db) -> dict:
    if args.command == "cycling-paths":
        summary = await ingest_cycling_paths(
            db, file_path=args.file, url=args.url, version_label=args.version, dry_run=args.dry_run
        )
    elif args.command == "pcn":
        summary = await ingest_park_connectors(
            db, file_path=args.file, url=args.url, version_label=args.version, dry_run=args.dry_run
        )
    elif args.command == "bicycle-parking":
        summary = await ingest_bicycle_parking(
            db, file_path=args.file, url=args.url, version_label=args.version, dry_run=args.dry_run
        )
    elif args.command == "uav-zones":
        summary = await ingest_uav_zones(
            db, file_path=args.file, url=args.url, version_label=args.version, dry_run=args.dry_run
        )
    elif args.command == "nparks-reference":
        summary = await ingest_nparks_dataset(
            db,
            args.dataset,
            file_path=args.file,
            url=args.url,
            version_label=args.version,
            dry_run=args.dry_run,
        )
    elif args.command == "lamp-posts":
        summary = await ingest_lamp_posts(
            db, file_path=args.file, url=args.url, version_label=args.version, dry_run=args.dry_run
        )
    elif args.command == "hdb-under-construction":
        summary = await ingest_hdb_under_construction(
            db, file_path=args.file, url=args.url, version_label=args.version, dry_run=args.dry_run
        )
    elif args.command == "ura-planning":
        summary = await ingest_ura_planning(
            db, file_path=args.file, url=args.url, version_label=args.version, dry_run=args.dry_run
        )
    elif args.command == "osm-supplementary":
        summary = await ingest_osm_supplementary(
            db,
            bbox=args.bbox,
            file_path=args.file,
            url=args.url,
            dry_run=args.dry_run,
            limit=args.limit,
        )
    else:  # pragma: no cover - argparse prevents this
        raise SystemExit(f"Unknown command {args.command}")
    if args.dry_run:
        await db.rollback()
    else:
        await db.commit()
    return summary.to_dict()


async def run(args: argparse.Namespace) -> dict:
    if args.command == "validate-content":
        return validate_package(args.package, args.kind)
    if settings.is_production and not args.dry_run:
        if os.getenv("RS_ALLOW_PRODUCTION_IMPORT") != "yes":
            raise SystemExit(
                "Refusing a production import from the CLI without RS_ALLOW_PRODUCTION_IMPORT=yes. "
                "Prefer the scheduled worker or a reviewed runbook."
            )
    try:
        async with AsyncSessionLocal() as db:
            return await _dispatch(args, db)
    finally:
        await engine.dispose()


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        result = asyncio.run(run(args))
    except KeyboardInterrupt:
        raise SystemExit(130) from None
    except SystemExit:
        raise
    except Exception as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, indent=2), file=sys.stderr)
        raise SystemExit(1) from exc
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
