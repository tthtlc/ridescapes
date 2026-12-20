"""Mapped-lamp proximity evidence.

This module deliberately avoids the phrase "lighting coverage". A mapped lamp
point is an asset record; it does not prove illumination, reliability or night
safety. LTA and OSM lamp sources are reported separately and are never merged.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.network import DataSource, LampPost
from app.services.geo import haversine_m, sample_along_line

RADII = (10, 20, 30)
SOURCE_CONFIG = {
    "lta_lamp_post": {
        "label": "LTA Lamp Post (data.gov.sg)",
        "publisher": "Land Transport Authority",
        "attribution": "Contains information from the LTA Lamp Post dataset, data.gov.sg.",
    },
    "osm_street_lamp": {
        "label": "OpenStreetMap street lamps",
        "publisher": "OpenStreetMap contributors",
        "attribution": "© OpenStreetMap contributors, ODbL 1.0.",
    },
}
LIMITATIONS = [
    "A mapped lamp nearby is not evidence that a path is illuminated, that a lamp is working, or that riding at night is safe.",
    "Absence of a mapped lamp is not evidence that a path is unlit: the dataset may be incomplete or out of date.",
    "LTA and OpenStreetMap lamp sources are reported separately; they are not merged or de-duplicated.",
    "Proximity is measured from a mapped asset point to sampled route points, not from measured light levels.",
]


async def lighting_evidence(
    db: AsyncSession,
    coords: list[list[float]],
    *,
    sample_spacing_m: float = 20.0,
) -> dict[str, Any]:
    sampled = sample_along_line(coords, sample_spacing_m)
    if not sampled:
        return {
            "available": False,
            "reason": "No route geometry to sample for lamp proximity.",
            "terminology": "mapped-lamp proximity coverage",
            "disclaimer": LIMITATIONS[0],
            "limitations": LIMITATIONS,
        }
    wkt = "LINESTRING(" + ",".join(f"{lng} {lat}" for lat, lng, _ in sampled) + ")"
    try:
        rows = (
            await db.execute(
                text(
                    """
                    SELECT source_variant, ST_X(location) AS lng, ST_Y(location) AS lat
                    FROM lamp_posts
                    WHERE ST_DWithin(location::geography, ST_GeogFromText(:wkt), 30)
                    """
                ),
                {"wkt": wkt},
            )
        ).mappings().all()
    except Exception:
        await db.rollback()
        return {
            "available": False,
            "reason": "Lamp proximity could not be computed. The PostGIS lamp layer may not be imported.",
            "terminology": "mapped-lamp proximity coverage",
            "disclaimer": LIMITATIONS[0],
            "limitations": LIMITATIONS,
        }

    sources = []
    for variant, config in SOURCE_CONFIG.items():
        points = [(float(row["lat"]), float(row["lng"])) for row in rows if row["source_variant"] == variant]
        if not points:
            sources.append(
                {
                    "source": variant,
                    **config,
                    "available": False,
                    "mapped_lamps_within_30m": 0,
                    "reason": "No mapped lamps from this source are near the sampled route, or the source has not been imported.",
                    "mapped_lamp_proximity_coverage": [],
                }
            )
            continue
        coverage = []
        for radius in RADII:
            covered = 0
            for _lat, _lng, _distance in sampled:
                for lamp_lat, lamp_lng in points:
                    if haversine_m(_lat, _lng, lamp_lat, lamp_lng) <= radius:
                        covered += 1
                        break
            coverage.append(
                {
                    "radius_m": radius,
                    "sampled_points_with_mapped_lamp": covered,
                    "sampled_points_total": len(sampled),
                    "percentage": round(covered / len(sampled) * 100, 1),
                }
            )
        sources.append(
            {
                "source": variant,
                **config,
                "available": True,
                "mapped_lamps_within_30m": len(points),
                "mapped_lamp_proximity_coverage": coverage,
            }
        )

    dataset_versions = []
    try:
        ds_rows = (
            await db.execute(
                select(DataSource.slug, DataSource.dataset_id, DataSource.license).where(
                    DataSource.slug.in_(list(SOURCE_CONFIG))
                )
            )
        ).all()
        for slug, dataset_id, license_name in ds_rows:
            count = (
                await db.execute(select(func.count(LampPost.id)).where(LampPost.source_variant == slug))
            ).scalar_one()
            dataset_versions.append(
                {
                    "source": slug,
                    "dataset_id": dataset_id,
                    "license": license_name,
                    "mapped_lamp_records": int(count),
                }
            )
    except Exception:
        await db.rollback()

    return {
        "available": any(source.get("available") for source in sources),
        "terminology": "mapped-lamp proximity coverage",
        "not_lighting_coverage": True,
        "radii_m": list(RADII),
        "sample_spacing_m": sample_spacing_m,
        "sampled_points": len(sampled),
        "sources": sources,
        "datasets": dataset_versions,
        "disclaimer": (
            "This is mapped-lamp proximity coverage, not lighting coverage. It does not establish that a path "
            "is illuminated, that lamps work, or that a route is safe at night."
        ),
        "limitations": LIMITATIONS,
    }


def summary_note(evidence: dict[str, Any]) -> str:
    """Short, honest sentence for route evidence summaries."""
    if not evidence.get("available"):
        return "Mapped lamp data is unavailable; lighting conditions are unknown."
    best = 0.0
    for source in evidence.get("sources", []):
        for item in source.get("mapped_lamp_proximity_coverage", []):
            if item["radius_m"] == 30:
                best = max(best, item["percentage"])
    return (
        f"Mapped-lamp proximity coverage at 30 m is {best:.0f}% for sampled route points. "
        "This is not evidence of illumination or night safety."
    )
