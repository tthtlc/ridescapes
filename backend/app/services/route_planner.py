"""Explainable route generation over mapped Singapore cycling geometry.

The planner only traverses mapped cycling-path geometry, verified connectors
and explicitly-labelled synthetic access links. It never invents a path through
an unmapped area. When no connected route exists it returns a clear failure.
"""

from __future__ import annotations

import asyncio
import math
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import networkx as nx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models.enums import EvidenceCategory, EvidenceStatus
from app.models.network import CyclingPathSegment, CyclingPathVersion, DataSource, VerifiedConnector
from app.services.content_policy import evidence_summary_narrative
from app.services.elevation import (
    estimate_duration_minutes,
    get_provider,
    profile_for_coords,
)
from app.services.general_router import route_between
from app.services.geo import haversine_m, to_geojson
from app.services.lighting import lighting_evidence, summary_note
from app.services.weather import weather_preview

MAX_SNAP_DISTANCE_M = 400.0
BBoxPadDegrees = 0.022
# Source network segments often meet at a T-junction: one segment ends on the
# interior of another. Link those joins within a small tolerance, splitting the
# crossed segment at the projection so the graph remains a faithful planar
# representation.
T_JUNCTION_TOLERANCE_M = 5.0
T_JUNCTION_MIN_OFFSET_M = 0.5
_SEGMENT_GRID_CELL_DEG = 0.001


@dataclass
class Edge:
    a: Any
    b: Any
    coords: list[list[float]]
    distance_m: float
    kind: str
    section_name: str
    source_category: EvidenceCategory
    evidence_status: EvidenceStatus
    segment_ids: list[str] = field(default_factory=list)
    connector_ids: list[str] = field(default_factory=list)
    note: str | None = None


@dataclass
class NetworkGraph:
    graph_nodes: dict[Any, tuple[float, float]]
    edges: list[Edge]
    version: CyclingPathVersion | None
    source_name: str
    limitations: list[str]
    connector_count: int


def _node_key(lng: float, lat: float) -> tuple[float, float]:
    return (round(lng, 5), round(lat, 5))


def _bbox_around(start: tuple[float, float], end: tuple[float, float], pad: float = BBoxPadDegrees):
    min_lat = min(start[0], end[0]) - pad
    max_lat = max(start[0], end[0]) + pad
    min_lng = min(start[1], end[1]) - pad
    max_lng = max(start[1], end[1]) + pad
    return min_lng, min_lat, max_lng, max_lat


async def _load_network(
    db: AsyncSession, start: tuple[float, float], end: tuple[float, float]
) -> NetworkGraph:
    version = (
        await db.execute(
            select(CyclingPathVersion)
            .where(CyclingPathVersion.status == "active")
            .order_by(CyclingPathVersion.ingested_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if version is None:
        raise AppError(
            503,
            "cycling_network_unavailable",
            "The official cycling-path dataset has not been imported. RideScapes will not invent a route.",
            details={"remedy": "Run the LTA Cycling Path Network ingestion job before planning."},
        )
    source_name = (
        await db.execute(select(DataSource.name).where(DataSource.id == version.data_source_id))
    ).scalar_one_or_none() or "Cycling Path Network"

    bbox = _bbox_around(start, end)
    # Expand the bbox by half a kilometre to give the graph room to connect.
    lat_pad = 500 / 111_320
    lng_pad = 500 / 111_320
    env = (
        bbox[0] - lng_pad,
        bbox[1] - lat_pad,
        bbox[2] + lng_pad,
        bbox[3] + lat_pad,
    )
    envelope = func.ST_MakeEnvelope(env[0], env[1], env[2], env[3], 4326)
    segments = (
        await db.execute(
            select(CyclingPathSegment).where(
                CyclingPathSegment.version_id == version.id,
                CyclingPathSegment.is_operational.is_(True),
                func.ST_Intersects(CyclingPathSegment.derived_geometry, envelope),
            )
        )
    ).scalars().all()
    limitations = [
        "Official mapped geometry is not a field verification of rideability, continuity, lighting or traffic conditions.",
        "The source dataset does not enumerate every crossing; crossing counts are not inferred.",
    ]
    if not segments:
        raise AppError(
            422,
            "no_route_found",
            "No mapped cycling paths exist near these points. Reduce the distance, choose a point closer to the "
            "network, or use a curated route.",
            details={"reason": "no_mapped_segments_in_search_area"},
        )

    node_positions: dict[Any, tuple[float, float]] = {}
    edges: list[Edge] = []
    for segment in segments:
        geom = to_geojson(segment.derived_geometry)
        if not geom or geom.get("type") != "LineString":
            continue
        coords = geom["coordinates"]
        if len(coords) < 2:
            continue
        a = _node_key(coords[0][0], coords[0][1])
        b = _node_key(coords[-1][0], coords[-1][1])
        if a == b:
            continue
        node_positions[a] = (coords[0][1], coords[0][0])
        node_positions[b] = (coords[-1][1], coords[-1][0])
        distance = sum(
            haversine_m(p[1], p[0], q[1], q[0]) for p, q in zip(coords, coords[1:], strict=False)
        )
        if distance <= 0:
            continue
        edges.append(
            Edge(
                a=a,
                b=b,
                coords=coords,
                distance_m=distance,
                kind="mapped_cycling_path",
                section_name="Mapped cycling path",
                source_category=EvidenceCategory.official_mapped,
                evidence_status=EvidenceStatus.unverified,
                segment_ids=[str(segment.id)],
                note="Official mapped geometry; not field verified.",
            )
        )

    # Connect endpoints that are close but not identical. These are inferred
    # links, never presented as verified cycling connectivity.
    positions = list(node_positions.items())
    for _idx, (key, (lat, lng)) in enumerate(positions):
        neighbours = []
        for other_key, (other_lat, other_lng) in positions:
            if other_key == key:
                continue
            distance = haversine_m(lat, lng, other_lat, other_lng)
            if distance <= 12:
                neighbours.append((distance, other_key, other_lat, other_lng))
        neighbours.sort(key=lambda item: item[0])
        for distance, other_key, other_lat, other_lng in neighbours[:2]:
            edges.append(
                Edge(
                    a=key,
                    b=other_key,
                    coords=[[lng, lat], [other_lng, other_lat]],
                    distance_m=distance,
                    kind="unverified_connector",
                    section_name="Connector requiring review",
                    source_category=EvidenceCategory.product_estimate,
                    evidence_status=EvidenceStatus.unverified,
                    note="Inferred short link between nearby mapped path endpoints; review before departure.",
                )
            )

    connectors = (
        await db.execute(
            select(VerifiedConnector).where(
                VerifiedConnector.is_operational.is_(True),
                func.ST_Intersects(
                    VerifiedConnector.geom,
                    func.ST_MakeEnvelope(env[0], env[1], env[2], env[3], 4326),
                ),
            )
        )
    ).scalars().all()
    connector_count = 0
    connector_edges = 0
    for connector in connectors:
        geom = to_geojson(connector.geom)
        if not geom or geom.get("type") != "LineString" or len(geom["coordinates"]) < 2:
            continue
        coords = geom["coordinates"]
        start_point = coords[0]
        end_point = coords[-1]
        nearest_start = min(
            node_positions.items(),
            key=lambda item: haversine_m(item[1][0], item[1][1], start_point[1], start_point[0]),
            default=None,
        )
        nearest_end = min(
            node_positions.items(),
            key=lambda item: haversine_m(item[1][0], item[1][1], end_point[1], end_point[0]),
            default=None,
        )
        if not nearest_start or not nearest_end:
            continue
        start_dist = haversine_m(nearest_start[1][0], nearest_start[1][1], start_point[1], start_point[0])
        end_dist = haversine_m(nearest_end[1][0], nearest_end[1][1], end_point[1], end_point[0])
        if start_dist > 40 or end_dist > 40:
            limitations.append(
                f"Connector '{connector.name}' endpoints are more than 40 m from mapped path endpoints; it was not used."
            )
            continue
        verified = connector.status == "verified"
        distance = sum(
            haversine_m(p[1], p[0], q[1], q[0]) for p, q in zip(coords, coords[1:], strict=False)
        )
        edges.append(
            Edge(
                a=nearest_start[0],
                b=nearest_end[0],
                coords=coords,
                distance_m=distance,
                kind="verified_connector" if verified else "unverified_connector",
                section_name="Verified connector" if verified else "Connector requiring review",
                source_category=EvidenceCategory.verified_connector
                if verified
                else EvidenceCategory.product_estimate,
                evidence_status=EvidenceStatus.verified if verified else EvidenceStatus.unverified,
                connector_ids=[str(connector.id)],
                note=connector.access_notes,
            )
        )
        connector_count += 1
        connector_edges += 1
        limitations.append(
            f"Connector '{connector.name}' status: {connector.status}. "
            "A connector is an access link, not a continuous cycling path."
        )

    edges, inferred_junction_count = _add_inferred_junction_links(edges, node_positions)
    if inferred_junction_count:
        limitations.append(
            f"{inferred_junction_count} junction link(s) were inferred where mapped-path geometry touches. "
            "The source does not publish junction topology; these joins are not field verified."
        )

    return NetworkGraph(
        graph_nodes=node_positions,
        edges=edges,
        version=version,
        source_name=source_name,
        limitations=limitations,
        connector_count=connector_edges,
    )


def _nearest_node(
    nodes: dict[Any, tuple[float, float]], lat: float, lng: float
) -> tuple[Any, float] | None:
    best: tuple[Any, float] | None = None
    for key, (node_lat, node_lng) in nodes.items():
        distance = haversine_m(lat, lng, node_lat, node_lng)
        if best is None or distance < best[1]:
            best = (key, distance)
    return best


def _project_onto_polyline(
    lat: float, lng: float, coords: list[list[float]]
) -> tuple[float, float, float, float] | None:
    """Closest point on a polyline as (distance_m, along_m, lng, lat).

    Uses a local equirectangular projection: this runs for every candidate
    source segment near every graph endpoint, so it must stay cheap. Errors at
    the metre scale are far below the junction tolerance.
    """
    metres_per_deg_lat = 111_320.0
    metres_per_deg_lng = 111_320.0 * math.cos(math.radians(lat))
    px = lng * metres_per_deg_lng
    py = lat * metres_per_deg_lat
    best: tuple[float, float, float, float] | None = None
    along = 0.0
    for (lng1, lat1), (lng2, lat2) in zip(coords, coords[1:], strict=False):
        ax = lng1 * metres_per_deg_lng
        ay = lat1 * metres_per_deg_lat
        bx = lng2 * metres_per_deg_lng
        by = lat2 * metres_per_deg_lat
        dx = bx - ax
        dy = by - ay
        segment_length = math.hypot(dx, dy)
        if segment_length <= 0:
            continue
        t = ((px - ax) * dx + (py - ay) * dy) / (segment_length * segment_length)
        t = max(0.0, min(1.0, t))
        qx = ax + t * dx
        qy = ay + t * dy
        distance = math.hypot(px - qx, py - qy)
        if best is None or distance < best[0]:
            proj_lng = lng1 + t * (lng2 - lng1)
            proj_lat = lat1 + t * (lat2 - lat1)
            best = (distance, along + t * segment_length, proj_lng, proj_lat)
        along += segment_length
    return best


def _split_polyline(
    coords: list[list[float]], cuts: list[tuple[float, tuple[float, float]]]
) -> list[list[list[float]]]:
    """Split a polyline at (along_m, (lng, lat)) points, sorted by along_m."""
    metres_per_deg_lat = 111_320.0
    metres_per_deg_lng = 111_320.0 * math.cos(math.radians(coords[0][1]))
    cumulative = [0.0]
    for (lng1, lat1), (lng2, lat2) in zip(coords, coords[1:], strict=False):
        cumulative.append(
            cumulative[-1]
            + math.hypot(
                (lng2 - lng1) * metres_per_deg_lng,
                (lat2 - lat1) * metres_per_deg_lat,
            )
        )
    boundaries: list[tuple[float, tuple[float, float]]] = [
        (0.0, (coords[0][0], coords[0][1])),
        *sorted(cuts, key=lambda cut: cut[0]),
        (cumulative[-1], (coords[-1][0], coords[-1][1])),
    ]
    pieces: list[list[list[float]]] = []
    for (start_along, start_point), (end_along, end_point) in zip(
        boundaries, boundaries[1:], strict=False
    ):
        if end_along - start_along <= 0.01:
            continue
        piece: list[list[float]] = [[start_point[0], start_point[1]]]
        for index, vertex_along in enumerate(cumulative):
            if start_along + 1e-9 < vertex_along < end_along - 1e-9:
                piece.append([coords[index][0], coords[index][1]])
        piece.append([end_point[0], end_point[1]])
        deduped = [piece[0]]
        for point in piece[1:]:
            if point != deduped[-1]:
                deduped.append(point)
        if len(deduped) >= 2:
            pieces.append(deduped)
    return pieces


def _build_segment_grid(segments: list[Edge]) -> dict[tuple[int, int], list[int]]:
    grid: dict[tuple[int, int], list[int]] = {}
    for index, segment in enumerate(segments):
        lngs = [coord[0] for coord in segment.coords]
        lats = [coord[1] for coord in segment.coords]
        for cell_x in range(
            math.floor(min(lngs) / _SEGMENT_GRID_CELL_DEG),
            math.floor(max(lngs) / _SEGMENT_GRID_CELL_DEG) + 1,
        ):
            for cell_y in range(
                math.floor(min(lats) / _SEGMENT_GRID_CELL_DEG),
                math.floor(max(lats) / _SEGMENT_GRID_CELL_DEG) + 1,
            ):
                grid.setdefault((cell_x, cell_y), []).append(index)
    return grid


def _grid_candidates(
    grid: dict[tuple[int, int], list[int]], lng: float, lat: float
) -> set[int]:
    cell_x = math.floor(lng / _SEGMENT_GRID_CELL_DEG)
    cell_y = math.floor(lat / _SEGMENT_GRID_CELL_DEG)
    candidates: set[int] = set()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            candidates.update(grid.get((cell_x + dx, cell_y + dy), ()))
    return candidates


def _add_inferred_junction_links(
    edges: list[Edge], node_positions: dict[Any, tuple[float, float]]
) -> tuple[list[Edge], int]:
    """Join mapped-path endpoints that land on another mapped path's interior.

    The source dataset is segmented by object, not by topology, so a segment
    frequently ends in the middle of a neighbouring segment. Without this pass
    the graph treats those T-junctions as disconnected even though the mapped
    geometry touches. The crossed segment is split at the projection, and any
    real offset is labelled as an inferred connector (never as mapped).
    """
    mapped = [edge for edge in edges if edge.kind == "mapped_cycling_path"]
    if not mapped or not node_positions:
        return edges, 0
    grid = _build_segment_grid(mapped)
    splits_by_segment: dict[int, list[tuple[float, tuple[float, float], Any, float]]] = {}
    for node_key, (lat, lng) in node_positions.items():
        for segment_index in _grid_candidates(grid, lng, lat):
            segment = mapped[segment_index]
            if segment.a == node_key or segment.b == node_key:
                continue
            projection = _project_onto_polyline(lat, lng, segment.coords)
            if projection is None:
                continue
            distance, along, proj_lng, proj_lat = projection
            if distance > T_JUNCTION_TOLERANCE_M:
                continue
            if along < T_JUNCTION_MIN_OFFSET_M or along > segment.distance_m - T_JUNCTION_MIN_OFFSET_M:
                continue
            split_key = _node_key(proj_lng, proj_lat)
            if split_key == segment.a or split_key == segment.b:
                continue
            splits_by_segment.setdefault(segment_index, []).append(
                (along, split_key, node_key, distance)
            )
    if not splits_by_segment:
        return edges, 0

    by_segment: dict[int, dict[tuple[float, float], tuple[float, list[tuple[Any, float]]]]] = {}
    for segment_index, requests in splits_by_segment.items():
        grouped: dict[tuple[float, float], tuple[float, list[tuple[Any, float]]]] = {}
        for along, split_key, node_key, distance in sorted(requests):
            if split_key not in grouped:
                grouped[split_key] = (along, [])
            grouped[split_key][1].append((node_key, distance))
        by_segment[segment_index] = grouped

    junction_edges: list[Edge] = []
    connector_edges: list[Edge] = []
    for segment_index, segment in enumerate(mapped):
        grouped = by_segment.get(segment_index)
        if not grouped:
            continue
        cuts = sorted(
            (along, (split_key[0], split_key[1])) for split_key, (along, _) in grouped.items()
        )
        for piece in _split_polyline(segment.coords, cuts):
            distance = sum(
                haversine_m(a[1], a[0], b[1], b[0])
                for a, b in zip(piece, piece[1:], strict=False)
            )
            piece_start = _node_key(piece[0][0], piece[0][1])
            piece_end = _node_key(piece[-1][0], piece[-1][1])
            if distance <= 0 or piece_start == piece_end:
                continue
            junction_edges.append(
                Edge(
                    a=piece_start,
                    b=piece_end,
                    coords=piece,
                    distance_m=distance,
                    kind=segment.kind,
                    section_name=segment.section_name,
                    source_category=segment.source_category,
                    evidence_status=segment.evidence_status,
                    segment_ids=list(segment.segment_ids),
                    note=segment.note,
                )
            )
        for split_key, (_along, requests) in grouped.items():
            node_positions.setdefault(split_key, (split_key[1], split_key[0]))
            split_lng, split_lat = split_key
            for node_key, distance in requests:
                if node_key == split_key:
                    continue
                node_lat, node_lng = node_positions[node_key]
                connector_edges.append(
                    Edge(
                        a=node_key,
                        b=split_key,
                        coords=[[node_lng, node_lat], [split_lng, split_lat]],
                        distance_m=distance,
                        kind="unverified_connector",
                        section_name="Inferred junction link",
                        source_category=EvidenceCategory.product_estimate,
                        evidence_status=EvidenceStatus.unverified,
                        note=(
                            "Inferred join where mapped geometry meets another mapped path; "
                            "the source does not publish junction topology."
                        ),
                    )
                )

    remaining = [edge for edge in edges if edge.kind != "mapped_cycling_path"]
    unsplit = [
        segment for index, segment in enumerate(mapped) if index not in by_segment
    ]
    return remaining + unsplit + junction_edges + connector_edges, len(connector_edges)


def _build_weighted_graph(edges: list[Edge], weight_fn) -> nx.Graph:
    graph = nx.Graph()
    for edge in edges:
        weight = weight_fn(edge)
        existing = graph.get_edge_data(edge.a, edge.b)
        if existing is None or weight < existing["weight"]:
            graph.add_edge(edge.a, edge.b, weight=weight, edge=edge)
    return graph


def _edge_weight(
    edge: Edge,
    *,
    variant: str,
    avoid_unverified: bool,
    node_elevations: dict[Any, float | None] | None,
    max_gradient_pct: float | None,
) -> float:
    if edge.kind == "mapped_cycling_path":
        base = edge.distance_m
    elif edge.kind == "verified_connector":
        base = edge.distance_m * 1.06
    elif edge.kind == "unverified_connector":
        base = edge.distance_m * (12.0 if variant == "best_evidence" else 2.2)
    else:
        base = edge.distance_m * (20.0 if variant == "best_evidence" else 3.0)
    if avoid_unverified and edge.kind in {"unverified_connector", "access_link"}:
        base *= 40.0
    if node_elevations is not None and max_gradient_pct is not None and edge.distance_m > 0:
        start = node_elevations.get(edge.a)
        end = node_elevations.get(edge.b)
        if start is not None and end is not None:
            gradient = abs(end - start) / edge.distance_m * 100
            if gradient > max_gradient_pct:
                base *= 1 + min(20, (gradient - max_gradient_pct) * 2)
    return base


def _path_to_edges(graph: nx.Graph, node_path: list[Any]) -> list[Edge]:
    result = []
    for u, v in zip(node_path, node_path[1:], strict=False):
        data = graph.get_edge_data(u, v)
        if not data:
            continue
        edge: Edge = data["edge"]
        coords = edge.coords
        if edge.a != u:
            coords = list(reversed(coords))
        result.append(
            Edge(
                a=u,
                b=v,
                coords=coords,
                distance_m=edge.distance_m,
                kind=edge.kind,
                section_name=edge.section_name,
                source_category=edge.source_category,
                evidence_status=edge.evidence_status,
                segment_ids=edge.segment_ids,
                connector_ids=edge.connector_ids,
                note=edge.note,
            )
        )
    return result


def _merge_coords(edges: list[Edge]) -> list[list[float]]:
    coords: list[list[float]] = []
    for edge in edges:
        for coord in edge.coords:
            if not coords or coords[-1] != coord:
                coords.append([float(coord[0]), float(coord[1])])
    return coords


def _sections_from_edges(edges: list[Edge]) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = []
    current: list[Edge] = []
    for edge in edges:
        if current and current[-1].kind != edge.kind:
            sections.append(_section_payload(current))
            current = []
        current.append(edge)
    if current:
        sections.append(_section_payload(current))
    for idx, section in enumerate(sections, start=1):
        section["sequence"] = idx
    return sections


def _section_payload(edges: list[Edge]) -> dict[str, Any]:
    coords = _merge_coords(edges)
    distance = sum(edge.distance_m for edge in edges)
    first = edges[0]
    return {
        "name": first.section_name,
        "section_kind": first.kind,
        "source_category": first.source_category.value,
        "evidence_status": first.evidence_status.value,
        "distance_m": round(distance, 1),
        "source_segment_ids": sorted({sid for e in edges for sid in e.segment_ids}),
        "source_connector_ids": sorted({cid for e in edges for cid in e.connector_ids}),
        "unverified": first.evidence_status != EvidenceStatus.verified,
        "geometry": {"type": "LineString", "coordinates": coords},
        "note": first.note,
    }


async def _apply_steepness(
    nodes: dict[Any, tuple[float, float]], max_gradient_pct: float
) -> tuple[dict[Any, float | None] | None, str]:
    provider = get_provider()
    if provider.meta.name != "local":
        return None, (
            "Steepness preference was not applied because routing requires a local DEM. "
            "A remote/coarse DEM is used for reporting only."
        )
    try:
        values = await provider.sample_many([(nodes[k][0], nodes[k][1]) for k in nodes])
    except Exception:
        return None, "Steepness preference was not applied because DEM sampling failed."
    return dict(zip(nodes.keys(), values, strict=False)), "Steepness preference applied using the local DEM."


async def _compose_alternative(
    db: AsyncSession,
    *,
    edges: list[Edge],
    node_positions: dict[Any, tuple[float, float]],
    variant: str,
    pace: str,
    weather: dict[str, Any],
    version: CyclingPathVersion | None,
    source_name: str,
    limitations: list[str],
    connector_count: int,
) -> dict[str, Any]:
    coords = _merge_coords(edges)
    if len(coords) < 2:
        raise AppError(422, "no_route_found", "The generated route had no usable geometry.")
    distance_m = sum(
        haversine_m(p[1], p[0], q[1], q[0]) for p, q in zip(coords, coords[1:], strict=False)
    )
    sections = _sections_from_edges(edges)
    mapped_distance = sum(
        section["distance_m"]
        for section in sections
        if section["section_kind"] == "mapped_cycling_path"
    )
    unverified_sections = [
        section for section in sections if section["section_kind"] in {"unverified_connector", "access_link"}
    ]
    # Count grouped sections, not individual connector edges: consecutive edges
    # of the same kind are presented to riders as one section.
    unverified_count = len(unverified_sections)
    elevation, lighting = await asyncio.gather(
        profile_for_coords(coords, spacing_m=50.0),
        lighting_evidence(db, coords),
    )
    ascent = elevation.get("ascent_m") if elevation.get("available") else None
    duration = estimate_duration_minutes(
        distance_m,
        ascent,
        pace=pace,
        elevation_available=bool(elevation.get("available")),
    )
    mapped_coverage = round(mapped_distance / distance_m * 100, 1) if distance_m else None
    lighting_available = bool(lighting.get("available"))
    lighting_note = summary_note(lighting)
    summary = evidence_summary_narrative(
        mapped_coverage_pct=mapped_coverage,
        unverified_connector_count=unverified_count,
        lighting_available=lighting_available,
        lighting_note=lighting_note,
        elevation_available=bool(elevation.get("available")),
    )
    evidence = [
        {
            "category": EvidenceCategory.official_mapped.value,
            "status": EvidenceStatus.unverified.value,
            "title": f"{source_name} cycling-path geometry",
            "dataset_version": version.version_label if version else None,
            "source_url": "https://data.gov.sg/datasets/d_8f468b25193f64be8a16fa7d8f60f553/view",
            "limitations": (
                "A mapped line means the path is represented in the official dataset. It does not confirm "
                "continuous rideability, access, lighting or traffic conditions."
            ),
        },
        {
            "category": EvidenceCategory.product_estimate.value,
            "status": EvidenceStatus.unverified.value if unverified_count else EvidenceStatus.not_reviewed.value,
            "title": "Route line assembled by RideScapes",
            "limitations": "The riding line is a product-generated connection of mapped segments, not a field-reviewed route card.",
        },
        {
            "category": EvidenceCategory.product_estimate.value,
            "status": EvidenceStatus.unverified.value,
            "title": "Duration and terrain estimates",
            "limitations": "Durations are planning ranges, not targets or guarantees. Elevation is DEM-derived."
            if elevation.get("available")
            else "Elevation data is unavailable for this route, so terrain and duration uncertainty is wider.",
        },
        {
            "category": EvidenceCategory.official_mapped.value,
            "status": EvidenceStatus.unverified.value,
            "title": "Mapped-lamp proximity evidence",
            "limitations": lighting.get("disclaimer"),
        },
    ]
    return {
        "variant": variant,
        "geometry": {"type": "LineString", "coordinates": coords},
        "distance_m": round(distance_m, 1),
        "duration_min_low": duration["duration_min_low"],
        "duration_min_high": duration["duration_min_high"],
        "duration_assumptions": duration["assumptions"],
        "mapped_cycling_path_coverage_pct": mapped_coverage,
        "unverified_connector_count": unverified_count,
        "unverified_sections": unverified_sections,
        "crossing_count": None,
        "crossing_count_status": "not_available_in_source",
        "crossing_count_note": "The source dataset does not enumerate crossings; RideScapes does not infer a count.",
        "sections": sections,
        "elevation": {
            "available": bool(elevation.get("available")),
            "ascent_m": elevation.get("ascent_m"),
            "descent_m": elevation.get("descent_m"),
            "max_sustained_gradient_pct": elevation.get("max_sustained_gradient_pct"),
            "steepness_class": elevation.get("steepness_class"),
            "confidence": elevation.get("confidence"),
            "source": elevation.get("source"),
            "resolution_m": elevation.get("resolution_m"),
            "sample_date": elevation.get("sample_date"),
            "reason": elevation.get("reason"),
            "profile": elevation.get("profile"),
            "limitations": elevation.get("limitations", []),
        },
        "lighting_evidence": lighting,
        "weather_preview": weather,
        "evidence": evidence,
        "evidence_summary": summary,
        "uncertainty": {
            "geometry": "assembled from mapped segments; continuity not field verified",
            "duration": duration["uncertainty"],
            "elevation": "DEM surface elevation, not bridge deck or underpass",
            "lighting": "mapped-lamp proximity only; illumination unknown",
            "crossings": "not available in source dataset",
        },
        "route_version_id": None,
    }


def _alternatives_from_graph(
    graph: nx.Graph, start_node: Any, end_node: Any, *, max_alternatives: int = 2
) -> list[list[Edge]]:
    node_paths: list[list[Any]] = []
    try:
        node_paths.append(nx.shortest_path(graph, start_node, end_node, weight="weight"))
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return []
    result = [_path_to_edges(graph, node_paths[0])]
    if max_alternatives > 1:
        try:
            second = nx.shortest_path(graph, start_node, end_node, weight="weight")
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            second = None
        # A second path requires different edge ordering; we re-weight the first
        # path's edges to encourage a genuinely different option.
        if second:
            used = set()
            for u, v in zip(second, second[1:], strict=False):
                used.add((u, v))
            graph2 = graph.copy()
            for u, v in used:
                if graph2.has_edge(u, v):
                    graph2[u][v]["weight"] = graph2[u][v]["weight"] * 6.0
            try:
                alt = nx.shortest_path(graph2, start_node, end_node, weight="weight")
                if alt != second:
                    result.append(_path_to_edges(graph2, alt))
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                pass
    return result


async def _preview_mapped_route(
    db: AsyncSession,
    *,
    start: tuple[float, float],
    end: tuple[float, float],
    is_loop: bool = False,
    loop_distance_km: float | None = None,
    pace: str = "conversational",
    avoid_steep_climbs: bool = False,
    max_gradient_pct: float | None = None,
    avoid_unverified: bool = False,
) -> dict[str, Any]:
    """Plan point-to-point or loop alternatives from mapped cycling geometry.

    Returns alternatives with transparent data provenance. Raises AppError with
    a concrete reason when no route can be built from mapped geometry.
    """
    network = await _load_network(db, start, end if not is_loop else start)
    if not network.edges:
        raise AppError(422, "no_route_found", "No usable mapped cycling paths were found near this area.")

    node_positions = dict(network.graph_nodes)
    edges = list(network.edges)
    nearest_start = _nearest_node(network.graph_nodes, *start)
    if nearest_start is None or nearest_start[1] > MAX_SNAP_DISTANCE_M:
        raise AppError(
            422,
            "no_route_found",
            "The start point is more than 400 m from mapped cycling-path geometry. Choose a start closer to the network.",
            details={"nearest_mapped_path_m": round(nearest_start[1], 1) if nearest_start else None},
        )
    # If the supplied point is already on the network, use that node directly
    # rather than inventing a zero-length "access link".
    if nearest_start[1] <= 15:
        start_node_key = nearest_start[0]
    else:
        start_node_key = ("__start__",)
        node_positions[start_node_key] = start
        edges.append(
            Edge(
                a=start_node_key,
                b=nearest_start[0],
                coords=[
                    [start[1], start[0]],
                    [network.graph_nodes[nearest_start[0]][1], network.graph_nodes[nearest_start[0]][0]],
                ],
                distance_m=nearest_start[1],
                kind="access_link",
                section_name="Access link from start",
                source_category=EvidenceCategory.product_estimate,
                evidence_status=EvidenceStatus.unverified,
                note="Straight-line estimate from the start point to the mapped network; not a verified access route.",
            )
        )

    end_nearest = _nearest_node(network.graph_nodes, *end)
    if not is_loop:
        if end_nearest is None or end_nearest[1] > MAX_SNAP_DISTANCE_M:
            raise AppError(
                422,
                "no_route_found",
                "The destination is more than 400 m from mapped cycling-path geometry. Choose a destination closer to the network.",
                details={"nearest_mapped_path_m": round(end_nearest[1], 1) if end_nearest else None},
            )
        if end_nearest[1] <= 15:
            end_node_key = end_nearest[0]
        else:
            end_node_key = ("__end__",)
            node_positions[end_node_key] = end
            edges.append(
                Edge(
                    a=end_nearest[0],
                    b=end_node_key,
                    coords=[
                        [network.graph_nodes[end_nearest[0]][1], network.graph_nodes[end_nearest[0]][0]],
                        [end[1], end[0]],
                    ],
                    distance_m=end_nearest[1],
                    kind="access_link",
                    section_name="Access link to destination",
                    source_category=EvidenceCategory.product_estimate,
                    evidence_status=EvidenceStatus.unverified,
                    note="Straight-line estimate from the mapped network to the destination; not a verified access route.",
                )
            )
    else:
        end_node_key = start_node_key

    node_elevations = None
    steepness_note = "Steepness preference was not requested."
    if avoid_steep_climbs and max_gradient_pct:
        node_elevations, steepness_note = await _apply_steepness(node_positions, max_gradient_pct)

    weather = await weather_preview(start[0], start[1])
    alternatives: list[dict[str, Any]] = []
    seen: set[str] = set()

    if is_loop:
        base_graph = _build_weighted_graph(
            edges,
            lambda e: _edge_weight(
                e,
                variant="best_evidence",
                avoid_unverified=avoid_unverified,
                node_elevations=node_elevations,
                max_gradient_pct=max_gradient_pct,
            ),
        )
        target_km = loop_distance_km or 10.0
        if not 3 <= target_km <= 80:
            raise AppError(422, "invalid_loop_distance", "Loop distance must be between 3 km and 80 km")
        try:
            lengths = nx.single_source_dijkstra_path_length(
                base_graph, start_node_key, weight="weight"
            )
        except nx.NodeNotFound as exc:
            raise AppError(422, "no_route_found", "The start point could not be connected to the network.") from exc
        candidates = [
            (key, value)
            for key, value in lengths.items()
            if isinstance(key, tuple)
            and len(key) == 2
            and key not in {start_node_key, end_node_key}
            and target_km * 1000 * 0.38 <= value <= target_km * 1000 * 0.62
        ]
        candidates.sort(key=lambda item: item[1])
        chosen: list[Any] = []
        for key, _value in candidates:
            lat, lng = node_positions[key]
            bearing = math.atan2(lat - start[0], lng - start[1])
            if all(abs(bearing - prior) > 0.9 for prior in chosen):
                chosen.append(bearing)
                chosen_key = key
                out_path = nx.shortest_path(base_graph, start_node_key, chosen_key, weight="weight")
                used = set(zip(out_path, out_path[1:], strict=False))
                graph2 = base_graph.copy()
                for u, v in used:
                    if graph2.has_edge(u, v):
                        graph2[u][v]["weight"] *= 8
                try:
                    back_path = nx.shortest_path(graph2, chosen_key, start_node_key, weight="weight")
                except (nx.NetworkXNoPath, nx.NodeNotFound):
                    back_path = list(reversed(out_path))
                full_edges = _path_to_edges(base_graph, out_path) + _path_to_edges(graph2, back_path)
                alts = [full_edges]
                break
        else:
            alts = []
        if not alts:
            raise AppError(
                422,
                "no_route_found",
                "No loop could be assembled from mapped geometry near this start. Try a shorter loop or a point-to-point destination.",
            )
    else:
        variants = [("best_evidence", "Most mapped paths"), ("most_direct", "Most direct mapped connection")]
        alts = []
        for variant, _label in variants:
            graph = _build_weighted_graph(
                edges,
                lambda e, v=variant: _edge_weight(
                    e,
                    variant=v,
                    avoid_unverified=avoid_unverified,
                    node_elevations=node_elevations,
                    max_gradient_pct=max_gradient_pct,
                ),
            )
            paths = _alternatives_from_graph(graph, start_node_key, end_node_key, max_alternatives=1)
            if paths:
                alts.append(paths[0])

    if alts and all(
        not any(edge.kind in {"mapped_cycling_path", "verified_connector"} for edge in path)
        for path in alts
    ):
        raise AppError(
            422,
            "no_route_found",
            "The planner could only find access links, not a continuous mapped cycling route. "
            "Choose points nearer to connected mapped cycling paths.",
            details={"reason": "no_mapped_edges_in_candidate_path"},
        )
    for index, edge_path in enumerate(alts):
        if not edge_path:
            continue
        key = "|".join(f"{e.a}-{e.b}-{e.kind}" for e in edge_path)
        if key in seen:
            continue
        seen.add(key)
        variant_name = "loop" if is_loop else ("most_mapped" if index == 0 else "most_direct")
        alternative = await _compose_alternative(
            db,
            edges=edge_path,
            node_positions=node_positions,
            variant=variant_name,
            pace=pace,
            weather=weather,
            version=network.version,
            source_name=network.source_name,
            limitations=network.limitations,
            connector_count=network.connector_count,
        )
        alternatives.append(alternative)
        if len(alternatives) >= 2:
            break

    if not alternatives:
        raise AppError(
            422,
            "no_route_found",
            "The mapped cycling network is not connected between these points. RideScapes will not draw a route "
            "across unmapped roads. Try a nearer start/destination or a curated route.",
            details={"reason": "mapped_network_not_connected"},
        )

    preference_status = []
    if avoid_steep_climbs:
        preference_status.append(
            {
                "preference": "avoid_steep_climbs",
                "applied": node_elevations is not None,
                "reason": steepness_note,
            }
        )
    if avoid_unverified:
        preference_status.append(
            {
                "preference": "avoid_unverified_connectors",
                "applied": True,
                "reason": "Unverified links are heavily penalised, but may still be unavoidable; review the evidence panel.",
            }
        )

    return {
        "alternatives": alternatives,
        "generated_at": datetime.now(UTC).isoformat(),
        "methodology": (
            "Graph search over mapped cycling-path segments and verified connectors. Inferred short links and "
            "start/end access links are explicitly labelled as product estimates."
        ),
        "data_versions": [
            {
                "dataset": "LTA Cycling Path Network",
                "version_label": network.version.version_label if network.version else None,
                "source": network.source_name,
            }
        ],
        "preference_status": preference_status,
        "limitations": sorted(set(network.limitations + [
            "Routes are planning aids. Check signs, closures and conditions before departure.",
            "No UI in this route preview establishes that a path is safe, accessible or lit.",
        ])),
    }


async def _preview_road_fallback(
    db: AsyncSession,
    *,
    start: tuple[float, float],
    end: tuple[float, float],
    pace: str,
    avoid_steep_climbs: bool,
    avoid_unverified: bool,
    original_error: AppError,
) -> dict[str, Any] | None:
    """Build a clearly-labelled general road-router alternative.

    Returns ``None`` when the fallback router is disabled or unreachable, so
    callers re-raise the original mapped-network error instead of inventing a
    route.
    """
    external = await route_between(start, end)
    if external is None:
        return None

    edge = Edge(
        a=("__fallback_start__",),
        b=("__fallback_end__",),
        coords=external.coords,
        distance_m=external.distance_m,
        kind="external_route",
        section_name=f"General road-router fallback ({external.provider}, OpenStreetMap)",
        source_category=EvidenceCategory.product_estimate,
        evidence_status=EvidenceStatus.unverified,
        note=external.note,
    )
    weather = await weather_preview(start[0], start[1])
    alternative = await _compose_alternative(
        db,
        edges=[edge],
        node_positions={},
        variant="road_fallback",
        pace=pace,
        weather=weather,
        version=None,
        source_name=external.provider,
        limitations=[],
        connector_count=0,
    )

    section = alternative["sections"][0]
    alternative["mapped_cycling_path_coverage_pct"] = 0.0
    alternative["unverified_connector_count"] = 1
    alternative["unverified_sections"] = [section]
    alternative["fallback_used"] = True
    alternative["router"] = external.provider
    alternative["router_profile"] = external.profile
    alternative["attribution"] = external.attribution
    if external.duration_s:
        router_minutes = round(external.duration_s / 60, 1)
        alternative["router_duration_min"] = router_minutes
        alternative["duration_assumptions"] = [
            f"{external.provider} road-routing time: {router_minutes:.0f} min.",
            *alternative["duration_assumptions"],
        ]

    fallback_evidence = {
        "category": EvidenceCategory.product_estimate.value,
        "status": EvidenceStatus.unverified.value,
        "title": f"General road-router fallback ({external.provider} over OpenStreetMap)",
        "dataset_version": None,
        "source_url": external.source_url,
        "limitations": (
            "No connected route exists in the official mapped cycling-path network. This line comes "
            "from a third-party router over OpenStreetMap and may use roads or paths unsuitable for cycling. "
            "It is not an official LTA cycling-path route and has not been reviewed by RideScapes."
        ),
    }
    kept_evidence = [
        item
        for item in alternative["evidence"]
        if "cycling-path geometry" not in str(item.get("title", ""))
    ]
    for item in kept_evidence:
        if item.get("title") == "Route line assembled by RideScapes":
            item["status"] = EvidenceStatus.unverified.value
            item["limitations"] = (
                "This line was assembled by a general road router, not from RideScapes' mapped-path graph."
            )
    alternative["evidence"] = [fallback_evidence, *kept_evidence]

    warning = (
        "No connected route exists in the official mapped cycling-path network. This line is a general "
        f"road-router fallback ({external.provider} over OpenStreetMap), not an LTA cycling-path route; "
        "it may use roads or paths unsuitable for cycling and is not a rideability assessment."
    )
    alternative["evidence_summary"] = f"{warning} {alternative['evidence_summary']}"

    preference_status: list[dict[str, Any]] = []
    if avoid_steep_climbs:
        preference_status.append(
            {
                "preference": "avoid_steep_climbs",
                "applied": False,
                "reason": "Steepness avoidance was not applied to the general road-router fallback.",
            }
        )
    if avoid_unverified:
        preference_status.append(
            {
                "preference": "avoid_unverified_connectors",
                "applied": False,
                "reason": "The fallback is third-party routing with no mapped alternative available.",
            }
        )

    return {
        "alternatives": [alternative],
        "generated_at": datetime.now(UTC).isoformat(),
        "methodology": (
            "The mapped cycling-path graph could not connect the requested points, so a general road-router "
            "fallback over OpenStreetMap is returned and labelled as third-party, unverified evidence."
        ),
        "data_versions": [
            {
                "dataset": "OpenStreetMap road network",
                "version_label": f"{external.provider} profile {external.profile}",
                "source": external.source_url,
            }
        ],
        "preference_status": preference_status,
        "limitations": [
            "No connected route was found in the mapped cycling-path network.",
            "This alternative is a general road-router fallback over OpenStreetMap, not an official LTA cycling-path route.",
            "The fallback may use roads or paths where cycling is not permitted or suitable; verify signs and local rules.",
            "The router snaps the start and end to the nearest routable way, so the line may not begin or end exactly at the entered coordinates.",
            f"Mapped route could not be built: {original_error.message}",
            external.attribution,
            "Routes are planning aids. Check signs, closures and conditions before departure.",
            "No UI in this route preview establishes that a path is safe, accessible or lit.",
        ],
    }


async def preview_route(
    db: AsyncSession,
    *,
    start: tuple[float, float],
    end: tuple[float, float],
    is_loop: bool = False,
    loop_distance_km: float | None = None,
    pace: str = "conversational",
    avoid_steep_climbs: bool = False,
    max_gradient_pct: float | None = None,
    avoid_unverified: bool = False,
) -> dict[str, Any]:
    """Plan a route, falling back to clearly-labelled general road routing.

    Mapped cycling geometry is always preferred. A general router is used only
    for point-to-point requests where no connected mapped route exists, and its
    output is marked ``fallback_used`` with third-party evidence and attribution.
    """
    try:
        return await _preview_mapped_route(
            db,
            start=start,
            end=end,
            is_loop=is_loop,
            loop_distance_km=loop_distance_km,
            pace=pace,
            avoid_steep_climbs=avoid_steep_climbs,
            max_gradient_pct=max_gradient_pct,
            avoid_unverified=avoid_unverified,
        )
    except AppError as exc:
        if is_loop or exc.code not in {"no_route_found", "cycling_network_unavailable"}:
            raise
        fallback = await _preview_road_fallback(
            db,
            start=start,
            end=end,
            pace=pace,
            avoid_steep_climbs=avoid_steep_climbs,
            avoid_unverified=avoid_unverified,
            original_error=exc,
        )
        if fallback is None:
            raise
        return fallback
