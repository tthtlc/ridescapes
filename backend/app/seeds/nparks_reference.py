"""Additively seed the official NParks reference layers.

Unlike ``app.seeds.seed`` this module never truncates tables. It imports the
eight reference snapshots, creates their map-layer catalogue rows and skips a
dataset whose active snapshot already matches the committed fixture checksum.

Usage from the backend directory:
    python -m app.seeds.nparks_reference
    python -m app.seeds.nparks_reference --only nparks_tracks heritage_trees
"""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import configure_logging, get_logger
from app.db.session import AsyncSessionLocal, engine
from app.ingest.base import checksum_bytes
from app.ingest.nparks_reference import ingest_nparks_dataset
from app.models import DataSource, MapLayer, NparksReferenceVersion
from app.models.enums import DatasetLayerType, EvidenceCategory, NparksDatasetKind
from app.services.nparks import NPARKS_DATASETS, NPARKS_DATASETS_BY_KIND

logger = get_logger(__name__)

FIXTURES = Path(__file__).resolve().parents[2] / "data" / "fixtures"

FIXTURE_FILES: dict[NparksDatasetKind, tuple[str, str]] = {
    NparksDatasetKind.parks_and_nature_reserves: (
        "nparks_parks_nature_reserves_2026-11-27.geojson",
        "NPARKS-PARKS-AND-NATURE-RESERVES-2026-11-27",
    ),
    NparksDatasetKind.nparks_tracks: (
        "nparks_tracks_2026-10-30.geojson",
        "NPARKS-TRACKS-2026-10-30",
    ),
    NparksDatasetKind.nature_playgardens: (
        "nparks_nature_playgardens_2026-11-11.geojson",
        "NPARKS-NATURE-PLAYGARDENS-2026-11-11",
    ),
    NparksDatasetKind.community_gardens: (
        "nparks_community_gardens_2024-11-21.geojson",
        "NPARKS-COMMUNITY-GARDENS-2024-11-21",
    ),
    NparksDatasetKind.heritage_road_green_buffers: (
        "nparks_heritage_road_green_buffers_2026-10-29.geojson",
        "NPARKS-HERITAGE-ROAD-GREEN-BUFFERS-2026-10-29",
    ),
    NparksDatasetKind.coastal_marine_habitat: (
        "nparks_coastal_marine_habitat_2026-10-29.geojson",
        "NPARKS-COASTAL-MARINE-HABITAT-2026-10-29",
    ),
    NparksDatasetKind.tree_conservation_areas: (
        "nparks_tree_conservation_areas_2026-10-29.geojson",
        "NPARKS-TREE-CONSERVATION-AREAS-2026-10-29",
    ),
    NparksDatasetKind.heritage_trees: (
        "nparks_heritage_trees_2026-10-29.geojson",
        "NPARKS-HERITAGE-TREES-2026-10-29",
    ),
}


async def ensure_nparks_layer(
    db: AsyncSession, dataset_kind: NparksDatasetKind
) -> MapLayer:
    definition = NPARKS_DATASETS_BY_KIND[dataset_kind]
    layer = (
        await db.execute(select(MapLayer).where(MapLayer.slug == definition.map_layer))
    ).scalar_one_or_none()
    if layer is not None:
        return layer
    source = (
        await db.execute(select(DataSource).where(DataSource.slug == definition.source_slug))
    ).scalar_one_or_none()
    layer = MapLayer(
        slug=definition.map_layer,
        name=definition.map_layer_name,
        description=definition.description,
        layer_type=DatasetLayerType.nparks_reference,
        source_category=EvidenceCategory.official_mapped,
        data_source_id=source.id if source else None,
        style={"colour": definition.colour},
        layer_metadata={
            "legend": True,
            "dataset_kind": definition.kind.value,
            "source_url": definition.source_url,
            "limitations": definition.limitations,
        },
        is_public=True,
        display_order=definition.display_order,
    )
    db.add(layer)
    await db.flush()
    return layer


async def _active_version(
    db: AsyncSession, dataset_kind: NparksDatasetKind
) -> NparksReferenceVersion | None:
    return (
        await db.execute(
            select(NparksReferenceVersion)
            .where(
                NparksReferenceVersion.dataset_kind == dataset_kind,
                NparksReferenceVersion.status == "active",
            )
            .order_by(NparksReferenceVersion.ingested_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()


async def seed_nparks_reference(
    db: AsyncSession, *, only: set[NparksDatasetKind] | None = None
) -> dict[str, Any]:
    results: dict[str, Any] = {}
    for definition in NPARKS_DATASETS:
        if only is not None and definition.kind not in only:
            continue
        filename, version_label = FIXTURE_FILES[definition.kind]
        fixture = FIXTURES / filename
        if not fixture.exists():
            results[definition.kind.value] = {
                "status": "fixture_missing",
                "fixture": filename,
            }
            logger.warning("nparks_fixture_missing", dataset=definition.kind.value, fixture=filename)
            continue
        expected_checksum = checksum_bytes(fixture.read_bytes())
        active = await _active_version(db, definition.kind)
        if active is not None and active.checksum == expected_checksum:
            await ensure_nparks_layer(db, definition.kind)
            results[definition.kind.value] = {
                "status": "already_imported",
                "version_label": active.version_label,
                "feature_count": active.feature_count,
            }
            continue
        summary = await ingest_nparks_dataset(
            db,
            definition.kind,
            file_path=str(fixture),
            version_label=version_label,
        )
        await ensure_nparks_layer(db, definition.kind)
        results[definition.kind.value] = {
            "status": summary.status,
            "version_label": summary.version_label,
            "total": summary.records_total,
            "created": summary.records_created,
            "updated": summary.records_updated,
            "failed": summary.records_failed,
        }
        logger.info(
            "seeded_nparks_reference",
            dataset=definition.kind.value,
            created=summary.records_created,
            failed=summary.records_failed,
        )
        await db.commit()
    return results


async def main_async(args: argparse.Namespace) -> None:
    only = None
    if args.only:
        only = {NparksDatasetKind(value) for value in args.only}
    configure_logging()
    async with AsyncSessionLocal() as db:
        try:
            result = await seed_nparks_reference(db, only=only)
            await db.commit()
        except Exception:
            await db.rollback()
            raise
    print(json.dumps(result, indent=2, default=str))


def main() -> None:
    parser = argparse.ArgumentParser(description="Additively seed NParks reference datasets")
    parser.add_argument(
        "--only",
        nargs="+",
        choices=[definition.kind.value for definition in NPARKS_DATASETS],
        help="Seed only these dataset kinds",
    )
    args = parser.parse_args()

    async def _run() -> None:
        try:
            await main_async(args)
        finally:
            await engine.dispose()

    asyncio.run(_run())


if __name__ == "__main__":
    main()
