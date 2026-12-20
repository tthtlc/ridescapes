"""Additively seed the twenty heritage expansion routes.

Unlike ``app.seeds.seed`` this module never truncates tables. It is safe to run
against the demo database that is already serving the public site: each route is
skipped when its slug already exists, and the whole run is one transaction.

Usage from the backend directory:
    python -m app.seeds.heritage_expansion
    python -m app.seeds.heritage_expansion --skip-media
    python -m app.seeds.heritage_expansion --only changi-village-beach-wartime-memory
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import configure_logging, get_logger
from app.db.session import AsyncSessionLocal, engine
from app.models import (
    HeritageStop,
    HeritageStopSource,
    HeritageStory,
    Route,
    RouteEvidence,
    RouteStop,
    User,
)
from app.models.enums import (
    EvidenceCategory,
    EvidenceStatus,
    ReviewStatus,
    RouteKind,
    RouteStopKind,
)
from app.seeds.heritage_expansion_content import ACCESSED, HERITAGE_EXPANSION_ROUTES
from app.seeds.heritage_expansion_geometry import ROUTE_GEOMETRIES
from app.seeds.seed import (
    NOW,
    _finalize_route,
    _new_route,
    _seed_heritage_media,
)
from app.services.geo import wkt_point

logger = get_logger(__name__)


def _accessed_at() -> datetime:
    return datetime.fromisoformat(f"{ACCESSED}T00:00:00+00:00")


async def seed_heritage_expansion(
    db: AsyncSession,
    *,
    editor: User,
    skip_media: bool = False,
    only: str | None = None,
) -> dict[str, Any]:
    created_routes: list[Route] = []
    created_stops: list[HeritageStop] = []
    skipped: list[str] = []
    for content in HERITAGE_EXPANSION_ROUTES:
        if only and content["slug"] != only:
            continue
        existing = (
            await db.execute(select(Route.id).where(Route.slug == content["slug"]))
        ).scalar_one_or_none()
        if existing is not None:
            skipped.append(content["slug"])
            logger.info("heritage_expansion_skip_existing", slug=content["slug"])
            continue
        geometry = ROUTE_GEOMETRIES.get(content["slug"])
        if geometry is None:
            raise RuntimeError(f"No generated geometry for route {content['slug']}")
        route, sections, coverage = await _new_route(
            db,
            slug=content["slug"],
            title=content["title"],
            kind=RouteKind.heritage,
            themes=content["themes"],
            summary=content["summary"],
            description=content["description"],
            geometry=geometry["geometry"],
            authored_sections=geometry["sections"],
            user=editor,
            is_loop=content["is_loop"],
        )
        route.source_note = (
            "Demo fixture. Stop coordinates are curated; route geometry is generated from OpenStreetMap "
            "cycling routing. Not an official trail or field-verified route card."
        )
        evidence_rows: list[RouteEvidence] = []
        first_source_url = content["stops"][0]["sources"][0]["url"]
        for definition in (
            {
                "category": EvidenceCategory.manual_curation,
                "status": EvidenceStatus.verified,
                "title": f"Curated stop-level sources for {content['title']}",
                "description": "Every stop carries its own source list; the route line itself is a demo fixture.",
                "source_url": first_source_url,
                "confidence": "high",
                "limitations": "Editorial selection for a demo. A published trail would need an independent content review and field check.",
            },
            {
                "category": EvidenceCategory.product_estimate,
                "status": EvidenceStatus.unverified,
                "title": "Hand-curated demo route line",
                "description": "The route line was generated from OpenStreetMap cycling routing through the curated stops.",
                "confidence": "low",
                "limitations": "Not a field-verified route card. Crossings, closures, access and surface conditions must be checked before departure.",
            },
        ):
            evidence = RouteEvidence(
                route_id=route.id,
                evidence_category=definition["category"],
                evidence_status=definition["status"],
                title=definition["title"],
                description=definition.get("description"),
                source_url=definition.get("source_url"),
                confidence=definition.get("confidence"),
                limitations=definition.get("limitations"),
                observed_at=NOW,
                verified_at=NOW if definition["status"] == EvidenceStatus.verified else None,
            )
            db.add(evidence)
            evidence_rows.append(evidence)

        route_stops: list[RouteStop] = []
        stories: list[HeritageStory] = []
        route_heritage_stops: list[HeritageStop] = []
        seen_urls: set[str] = set()
        for sequence, stop_def in enumerate(content["stops"], start=1):
            lng, lat = stop_def["location"]
            route_stop = RouteStop(
                route_id=route.id,
                sequence=sequence,
                stop_kind=RouteStopKind.heritage,
                title=stop_def["title"],
                description=stop_def["summary"],
                location=wkt_point(lat, lng),
                ride_line_point=wkt_point(lat, lng),
                safe_stop=False,
                stopping_guidance=(
                    f"Designated demo stop in {content['area_label']}. Stop fully clear of the path, park the bicycle "
                    "off the walking line and confirm conditions on site. This stop is not field verified as a safe "
                    "stopping place."
                ),
                access_notes=stop_def.get("accessibility_notes"),
                public_area_label=content["area_label"],
                is_public_location=True,
            )
            db.add(route_stop)
            await db.flush()
            route_stops.append(route_stop)

            story = HeritageStory(
                route_id=route.id,
                slug=stop_def["slug"],
                title=stop_def["title"],
                themes=stop_def["themes"],
                summary=stop_def["summary"],
                short_text=stop_def["short_text"],
                long_text=stop_def["long_text"],
                factual_content=stop_def["factual_content"],
                editorial_interpretation=stop_def.get("editorial_interpretation"),
                transcript=stop_def["long_text"],
                languages=stop_def["languages"],
                review_status=ReviewStatus.approved,
                reviewed_by=editor.id,
                published_at=NOW,
            )
            db.add(story)
            await db.flush()
            stories.append(story)

            heritage_stop = HeritageStop(
                route_id=route.id,
                route_stop_id=route_stop.id,
                story_id=story.id,
                sequence=sequence,
                title=stop_def["title"],
                short_text=stop_def["short_text"],
                long_text=stop_def["long_text"],
                transcript=stop_def["long_text"],
                languages=stop_def["languages"],
                opening_hours=stop_def.get("opening_hours", {}),
                admission_notes=stop_def.get("admission_notes"),
                accessibility_notes=stop_def.get("accessibility_notes"),
                bicycle_parking_notes=stop_def.get("bicycle_parking_notes"),
                review_status=ReviewStatus.approved,
                reviewed_by=editor.id,
                published_at=NOW,
            )
            db.add(heritage_stop)
            await db.flush()
            route_heritage_stops.append(heritage_stop)
            created_stops.append(heritage_stop)

            for source_def in stop_def["sources"]:
                db.add(
                    HeritageStopSource(
                        stop_id=heritage_stop.id,
                        title=source_def["title"],
                        publisher=source_def["publisher"],
                        url=source_def["url"],
                        citation=source_def.get("citation"),
                        supports_claim=source_def.get("supports_claim"),
                        accessed_at=_accessed_at(),
                        is_primary=source_def.get("is_primary", False),
                    )
                )
                if source_def["url"] in seen_urls:
                    continue
                seen_urls.add(source_def["url"])
                evidence = RouteEvidence(
                    route_id=route.id,
                    evidence_category=EvidenceCategory.manual_curation,
                    evidence_status=EvidenceStatus.verified,
                    title=source_def["title"],
                    description=f"Stop source: {source_def.get('supports_claim', '')}",
                    source_url=source_def["url"],
                    dataset_version=None,
                    confidence="high",
                    limitations="Source supports the cited statements; editorial selection is a demo fixture.",
                    observed_at=NOW,
                    verified_at=NOW,
                )
                db.add(evidence)
                evidence_rows.append(evidence)

        if coverage > 0:
            evidence = RouteEvidence(
                route_id=route.id,
                evidence_category=EvidenceCategory.official_mapped,
                evidence_status=EvidenceStatus.unverified,
                title="LTA Cycling Path Network coverage check",
                description=f"{coverage:.0f}% of the route follows geometry within 25 m of mapped cycling paths.",
                source_url="https://data.gov.sg/datasets/d_8f468b25193f64be8a16fa7d8f60f553/view",
                confidence="medium",
                observed_at=NOW,
                limitations="Mapped presence is not field verification of continuity, access or condition.",
            )
            db.add(evidence)
            evidence_rows.append(evidence)

        await db.flush()
        await _finalize_route(db, route, user=editor, sections=sections, evidence_rows=evidence_rows)
        if not skip_media:
            await _seed_heritage_media(
                db,
                route_heritage_stops,
                stories,
                editor,
                subtitle=f"{content['area_label']} heritage demo stop",
                filename_prefix=f"heritage-expansion-{content['slug']}",
                compact_audio=True,
            )
        created_routes.append(route)
        logger.info(
            "heritage_expansion_route_created",
            slug=content["slug"],
            stops=len(route_heritage_stops),
            distance_m=route.distance_m,
        )
    await db.flush()
    return {
        "routes": created_routes,
        "stops": created_stops,
        "skipped": skipped,
    }


async def _editor(db: AsyncSession) -> User:
    user = (
        await db.execute(select(User).where(User.email == "editor@ridescapes.demo"))
    ).scalar_one_or_none()
    if user is None:
        raise SystemExit("editor@ridescapes.demo is missing; run the base seed first.")
    return user


async def main_async(args: argparse.Namespace) -> None:
    configure_logging()
    async with AsyncSessionLocal() as db:
        editor = await _editor(db)
        try:
            result = await seed_heritage_expansion(
                db,
                editor=editor,
                skip_media=args.skip_media,
                only=args.only,
            )
        except Exception:
            await db.rollback()
            raise
        await db.commit()
        print(
            f"Created {len(result['routes'])} heritage routes and {len(result['stops'])} stops; "
            f"skipped {len(result['skipped'])} existing route(s)."
        )
        for route in result["routes"]:
            print(f"  {route.slug}  {route.distance_m / 1000:.1f} km  {route.id}")
        if result["skipped"]:
            print("Skipped existing: " + ", ".join(result["skipped"]))


def main() -> None:
    parser = argparse.ArgumentParser(description="Additively seed the heritage expansion routes")
    parser.add_argument("--skip-media", action="store_true", help="Do not generate demo images or audio")
    parser.add_argument("--only", help="Seed a single route slug (for debugging)")
    args = parser.parse_args()

    async def _run() -> None:
        try:
            await main_async(args)
        finally:
            await engine.dispose()

    asyncio.run(_run())


if __name__ == "__main__":
    main()
