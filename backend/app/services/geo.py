"""Geometry helpers used by planners, imports and API serializers."""

from __future__ import annotations

import math
from typing import Any

from geoalchemy2.elements import WKBElement, WKTElement
from geoalchemy2.shape import to_shape
from shapely.geometry import LineString, shape
from shapely.geometry.base import BaseGeometry

EARTH_RADIUS_M = 6371008.8


def to_shape_safe(geom: Any) -> BaseGeometry | None:
    if geom is None:
        return None
    if isinstance(geom, BaseGeometry):
        return geom
    if isinstance(geom, (WKBElement, WKTElement)):
        try:
            return to_shape(geom)
        except Exception:
            return None
    if isinstance(geom, (bytes, bytearray, memoryview)):
        from shapely import wkb

        try:
            return wkb.loads(bytes(geom))
        except Exception:
            return None
    return None


def to_geojson(geom: Any) -> dict[str, Any] | None:
    shape_obj = to_shape_safe(geom)
    if shape_obj is None:
        return None
    if shape_obj.is_empty:
        return None
    if shape_obj.geom_type == "Point":
        return {"type": "Point", "coordinates": [shape_obj.x, shape_obj.y]}
    if shape_obj.geom_type == "LineString":
        return {"type": "LineString", "coordinates": [[x, y] for x, y in shape_obj.coords]}
    if shape_obj.geom_type == "Polygon":
        return {
            "type": "Polygon",
            "coordinates": [[[x, y] for x, y in ring.coords] for ring in [shape_obj.exterior, *shape_obj.interiors]],
        }
    if shape_obj.geom_type == "MultiPolygon":
        return {
            "type": "MultiPolygon",
            "coordinates": [
                [[[x, y] for x, y in ring.coords] for ring in [poly.exterior, *poly.interiors]]
                for poly in shape_obj.geoms
            ],
        }
    if shape_obj.geom_type == "MultiLineString":
        return {
            "type": "MultiLineString",
            "coordinates": [[[x, y] for x, y in line.coords] for line in shape_obj.geoms],
        }
    return None


def geojson_to_shape(data: dict[str, Any]) -> BaseGeometry:
    return shape(data)


def wkt_point(lat: float, lng: float) -> WKTElement:
    return WKTElement(f"POINT({lng} {lat})", srid=4326)


def wkt_line(coords: list[list[float]] | list[tuple[float, float]]) -> WKTElement:
    if len(coords) < 2:
        raise ValueError("A line needs at least two coordinates")
    body = ",".join(f"{float(c[0])} {float(c[1])}" for c in coords)
    return WKTElement(f"LINESTRING({body})", srid=4326)


def wkt_geometry(data: dict[str, Any]) -> WKTElement:
    geom = geojson_to_shape(data)
    return WKTElement(geom.wkt, srid=4326)


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def distance_point_to_point(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    return haversine_m(lat1, lng1, lat2, lng2)


def line_length_m(coords: list[list[float]] | list[tuple[float, float]]) -> float:
    total = 0.0
    for first, second in zip(coords, coords[1:], strict=False):
        total += haversine_m(first[1], first[0], second[1], second[0])
    return total


def line_length_of_shape(geom: Any) -> float:
    shape_obj = to_shape_safe(geom)
    if shape_obj is None or shape_obj.is_empty:
        return 0.0
    if shape_obj.geom_type == "LineString":
        coords = list(shape_obj.coords)
    elif shape_obj.geom_type == "MultiLineString":
        return sum(line_length_m(list(part.coords)) for part in shape_obj.geoms)
    else:
        return 0.0
    return line_length_m([(x, y) for x, y in coords])


def sample_along_line(
    coords: list[list[float]] | list[tuple[float, float]], spacing_m: float
) -> list[tuple[float, float, float]]:
    """Return (lat, lng, cumulative distance) samples at approximately spacing_m.

    Uses geodesic segment lengths for distance and linear interpolation in
    lon/lat (adequate at Singapore's scale; clearly labelled as approximate).
    """
    if len(coords) < 2:
        return []
    spacing = max(5.0, float(spacing_m))
    samples: list[tuple[float, float, float]] = []
    cumulative = 0.0
    next_at = 0.0
    for first, second in zip(coords, coords[1:], strict=False):
        seg = haversine_m(first[1], first[0], second[1], second[0])
        if seg <= 0:
            continue
        while next_at <= cumulative + seg:
            t = (next_at - cumulative) / seg if seg else 0.0
            lat = first[1] + (second[1] - first[1]) * t
            lng = first[0] + (second[0] - first[0]) * t
            samples.append((lat, lng, next_at))
            next_at += spacing
        cumulative += seg
    last = coords[-1]
    if samples and abs(samples[-1][2] - cumulative) < spacing * 0.25:
        samples[-1] = (float(last[1]), float(last[0]), cumulative)
    else:
        samples.append((float(last[1]), float(last[0]), cumulative))
    return samples


def cumulative_distances(coords: list[list[float]] | list[tuple[float, float]]) -> list[float]:
    distances = [0.0]
    for first, second in zip(coords, coords[1:], strict=False):
        distances.append(distances[-1] + haversine_m(first[1], first[0], second[1], second[0]))
    return distances


def bbox_of_route(data: dict[str, Any], padding_deg: float = 0.002) -> tuple[float, float, float, float]:
    geom = geojson_to_shape(data)
    minx, miny, maxx, maxy = geom.bounds
    return (minx - padding_deg, miny - padding_deg, maxx + padding_deg, maxy + padding_deg)


def geojson_bbox(geometry: dict[str, Any]) -> tuple[float, float, float, float] | None:
    try:
        geom = geojson_to_shape(geometry)
    except Exception:
        return None
    return geom.bounds


def point_in_bbox(lat: float, lng: float, bbox: tuple[float, float, float, float]) -> bool:
    minx, miny, maxx, maxy = bbox
    return minx <= lng <= maxx and miny <= lat <= maxy


def snap_coordinate(lat: float, lng: float, precision_m: int) -> tuple[float, float]:
    """Snap a point to a grid of roughly precision_m for privacy-preserving display."""
    if precision_m <= 0:
        return lat, lng
    lat_step = precision_m / 111_320.0
    lng_step = precision_m / (111_320.0 * max(0.2, math.cos(math.radians(lat))))
    return round(lat / lat_step) * lat_step, round(lng / lng_step) * lng_step


def linestring_from_points(points: list[tuple[float, float]]) -> LineString:
    return LineString([(lng, lat) for lat, lng in points])


def route_geom_from_stops(stops: list[Any]) -> list[list[float]]:
    coords = []
    for stop in stops:
        shape_obj = to_shape_safe(getattr(stop, "location", None))
        if shape_obj is not None:
            coords.append([shape_obj.x, shape_obj.y])
    return coords


def point_within_m(route_stop: Any, lat: float, lng: float) -> float:
    shape_obj = to_shape_safe(route_stop.location)
    if shape_obj is None:
        return float("inf")
    return haversine_m(shape_obj.y, shape_obj.x, lat, lng)
