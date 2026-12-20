"""Geometry helpers used by routing, privacy snapping and elevation sampling."""

from __future__ import annotations

from app.services.geo import (
    geojson_bbox,
    haversine_m,
    line_length_m,
    sample_along_line,
    snap_coordinate,
)


def test_haversine_one_hundredth_degree_latitude_is_about_1_1_km() -> None:
    assert 1_105 < haversine_m(1.30, 103.80, 1.31, 103.80) < 1_120


def test_line_length_matches_haversine_chain() -> None:
    coords = [[103.80, 1.30], [103.81, 1.30]]
    length = line_length_m(coords)
    expected = haversine_m(1.30, 103.80, 1.30, 103.81)
    assert abs(length - expected) < 1


def test_snap_coordinate_uses_requested_precision() -> None:
    lat, lng = snap_coordinate(1.2854321, 103.8276543, 100)
    assert lat != 1.2854321
    assert lng != 103.8276543
    coarser = snap_coordinate(1.2854321, 103.8276543, 500)
    assert coarser != (lat, lng)


def test_sampling_returns_monotonic_distances() -> None:
    coords = [[103.80, 1.30], [103.805, 1.30], [103.81, 1.30]]
    samples = sample_along_line(coords, spacing_m=50)
    assert len(samples) >= 3
    distances = [sample[2] for sample in samples]
    assert distances == sorted(distances)
    assert samples[0][2] == 0


def test_geojson_bbox_and_validation() -> None:
    bbox = geojson_bbox(
        {"type": "LineString", "coordinates": [[103.8, 1.3], [103.9, 1.4]]}
    )
    assert bbox == (103.8, 1.3, 103.9, 1.4)
