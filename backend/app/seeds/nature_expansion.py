"""Additively seed the nature route expansion.

Unlike ``app.seeds.seed`` this module never truncates tables. It is safe to run
against the demo database that is already serving the public site: each route is
skipped when its slug already exists, and the whole run is one transaction.

Usage from the backend directory:
    python -m app.seeds.nature_expansion
    python -m app.seeds.nature_expansion --only bedok-reservoir-loop
"""

from __future__ import annotations

import argparse
import asyncio
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import configure_logging, get_logger
from app.db.session import AsyncSessionLocal, engine
from app.models import (
    NatureGuidance,
    NatureStop,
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
    SensitivityLevel,
)
from app.seeds.nature_expansion_content import (
    ACCESS_GUIDANCE,
    EXTRA_GUIDANCE,
    NATURE_EXPANSION_ROUTES,
    PLACES,
    TIDE_GUIDANCE_SLUG,
    TIDE_THEMES,
)
from app.seeds.nature_expansion_geometry import ROUTE_GEOMETRIES
from app.seeds.seed import NOW, _finalize_route, _new_route
from app.services.geo import wkt_point

logger = get_logger(__name__)


def _stop_payload(stop_def: str | dict[str, Any]) -> dict[str, Any]:
    if isinstance(stop_def, str):
        return dict(PLACES[stop_def])
    place = PLACES[stop_def["place"]]
    payload = dict(place)
    payload.update({key: value for key, value in stop_def.items() if key != "place"})
    return payload


def _stopping_guidance(route: dict[str, Any], place: dict[str, Any]) -> str:
    mode = route.get("access_mode")
    if mode == "park_and_walk":
        return (
            "Park bicycles at the entrance or racks and continue on foot. Bicycles are not allowed on the "
            "reserve, wetland or canopy trails. Navigation pauses at this entrance point; confirm racks and "
            "opening hours on site. This stop is not field verified."
        )
    if mode == "mixed_use_trail":
        return (
            "Stop fully clear of the trail and give way to hikers. This is a shared mixed-use trail; ride "
            "within your ability and check NParks trail status before departure. This stop is not field "
            "verified."
        )
    if mode == "mountain_bike":
        return (
            "Stop clear of the trail. Ride only on signed mountain-bike trails and check trail status; hiking "
            "trails are separate. This stop is not field verified."
        )
    if mode == "dismount_sections":
        return (
            "Stop clear of the path. Dismount and push where signs require on bridges, canopy walks and "
            "crowded sections. This stop is not field verified."
        )
    return (
        "Navigation pauses here. Stop fully clear of the path, park the bicycle off the path, and confirm "
        "the stopping place on site. This stop is not field verified."
    )


GUIDANCE_BY_SLUG = {item["slug"]: item for item in EXTRA_GUIDANCE}


async def _guidance_exists(db: AsyncSession, slug: str) -> bool:
    found = (
        await db.execute(select(NatureGuidance.id).where(NatureGuidance.slug == slug))
    ).scalar_one_or_none()
    return found is not None


async def _add_route_guidance(
    db: AsyncSession,
    route: Route,
    content: dict[str, Any],
) -> None:
    slugs: list[str] = []
    access_slug = ACCESS_GUIDANCE.get(content.get("access_mode", ""))
    if access_slug:
        slugs.append(access_slug)
    if TIDE_THEMES.intersection(content.get("themes", [])):
        slugs.append(TIDE_GUIDANCE_SLUG)
    for slug in dict.fromkeys(slugs):
        definition = GUIDANCE_BY_SLUG.get(slug)
        if definition is None:
            continue
        route_slug = f"{content['slug']}-{slug}"
        if await _guidance_exists(db, route_slug):
            continue
        db.add(
            NatureGuidance(
                route_id=route.id,
                slug=route_slug,
                title=definition["title"],
                body=definition["body"],
                category=definition["category"],
                source_url=definition["source_url"],
                publisher=definition["publisher"],
                review_status=ReviewStatus.approved,
                reviewed_at=NOW,
            )
        )


async def seed_nature_expansion(
    db: AsyncSession,
    *,
    editor: User,
    skip_guidance: bool = False,
    only: str | None = None,
) -> dict[str, Any]:
    created_routes: list[Route] = []
    created_stops: list[NatureStop] = []
    skipped: list[str] = []

    for content in NATURE_EXPANSION_ROUTES:
        if only and content["slug"] != only:
            continue
        existing = (
            await db.execute(select(Route.id).where(Route.slug == content["slug"]))
        ).scalar_one_or_none()
        if existing is not None:
            skipped.append(content["slug"])
            logger.info("nature_expansion_skip_existing", slug=content["slug"])
            continue
        geometry = ROUTE_GEOMETRIES.get(content["slug"])
        if geometry is None:
            raise RuntimeError(f"No generated geometry for route {content['slug']}")
        route, sections, coverage = await _new_route(
            db,
            slug=content["slug"],
            title=content["title"],
            kind=RouteKind.nature,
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
        if not skip_guidance:
            await _add_route_guidance(db, route, content)

        evidence_defs: list[dict[str, Any]] = [
            {
                "category": EvidenceCategory.manual_curation,
                "status": EvidenceStatus.verified,
                "title": f"NParks and PCN reference pages for {content['title']}",
                "description": (
                    "Route content is reviewed against NParks park features, PCN etiquette and "
                    "wildlife-viewing guidance."
                ),
                "source_url": content["source_url"],
                "confidence": "medium",
                "limitations": (
                    "Demo route line and stop positions are hand-curated; a published route would need a "
                    "field check and park notice review."
                ),
            },
            {
                "category": EvidenceCategory.product_estimate,
                "status": EvidenceStatus.unverified,
                "title": "Generated demo route line",
                "description": (
                    "The route line was generated from OpenStreetMap cycling routing through the curated "
                    "stops."
                ),
                "confidence": "low",
                "limitations": (
                    "Not a field-verified route card. Check crossings, closures, access, surface conditions "
                    "and park notices before departure."
                ),
            },
        ]
        evidence_rows: list[RouteEvidence] = []
        for definition in evidence_defs:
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

        if coverage > 0:
            evidence = RouteEvidence(
                route_id=route.id,
                evidence_category=EvidenceCategory.official_mapped,
                evidence_status=EvidenceStatus.unverified,
                title="LTA Cycling Path Network coverage check",
                description=(
                    f"{coverage:.0f}% of the route follows geometry within 25 m of mapped cycling paths."
                ),
                source_url="https://data.gov.sg/datasets/d_8f468b25193f64be8a16fa7d8f60f553/view",
                confidence="medium",
                observed_at=NOW,
                limitations="Mapped presence is not field verification of continuity, access or condition.",
            )
            db.add(evidence)
            evidence_rows.append(evidence)

        for sequence, stop_def in enumerate(content["stops"], start=1):
            place = _stop_payload(stop_def)
            lng, lat = place["location"]
            route_stop = RouteStop(
                route_id=route.id,
                sequence=sequence,
                stop_kind=RouteStopKind.nature,
                title=place["name"],
                description=place["prompt"],
                location=wkt_point(lat, lng),
                ride_line_point=wkt_point(lat, lng),
                safe_stop=False,
                stopping_guidance=_stopping_guidance(content, place),
                access_notes=place.get("conservation"),
                public_area_label=place.get("public_area_label"),
                is_public_location=True,
                sensitivity=SensitivityLevel.public,
            )
            db.add(route_stop)
            await db.flush()
            nature_stop = NatureStop(
                route_id=route.id,
                route_stop_id=route_stop.id,
                sequence=sequence,
                name=place["name"],
                habitat=place.get("habitat"),
                observation_prompt=place["prompt"],
                seasonal_notes=place.get("seasonal"),
                conservation_notes=place.get("conservation"),
                sensitivity=SensitivityLevel.public,
                public_location=True,
                public_area_label=place.get("public_area_label"),
                source_url=place.get("source_url"),
            )
            db.add(nature_stop)
            created_stops.append(nature_stop)

        await db.flush()
        await _finalize_route(db, route, user=editor, sections=sections, evidence_rows=evidence_rows)
        created_routes.append(route)
        logger.info(
            "nature_expansion_route_created",
            slug=content["slug"],
            stops=len(content["stops"]),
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
            result = await seed_nature_expansion(
                db,
                editor=editor,
                skip_guidance=args.skip_guidance,
                only=args.only,
            )
        except Exception:
            await db.rollback()
            raise
        await db.commit()
        print(
            f"Created {len(result['routes'])} nature routes and {len(result['stops'])} stops; "
            f"skipped {len(result['skipped'])} existing route(s)."
        )
        for route in result["routes"]:
            print(f"  {route.slug}  {route.distance_m / 1000:.1f} km  {route.id}")
        if result["skipped"]:
            print("Skipped existing: " + ", ".join(result["skipped"]))


def main() -> None:
    parser = argparse.ArgumentParser(description="Additively seed the nature expansion routes")
    parser.add_argument("--skip-guidance", action="store_true", help="Do not add the route-specific guidance rows")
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
