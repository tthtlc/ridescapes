"""Noise-aware DEM profiles, contours and hillshade."""

from __future__ import annotations

import pytest

from app.services.elevation import (
    ProviderMeta,
    _ascent_descent,
    _median_smooth,
    _turnaround_points,
    compute_profile_from_values,
    contours,
    hillshade_png,
    set_provider,
)


class StubProvider:
    meta = ProviderMeta(
        name="stub-dem",
        dataset="test-dem",
        resolution_m=30.0,
        sample_date="test",
        confidence="low",
        limitations=["Synthetic DEM fixture; not survey data."],
    )

    async def sample_many(self, points: list[tuple[float, float]]) -> list[float | None]:
        # A gentle east-west slope so contours have a predictable orientation.
        return [10.0 + (lng - 103.8) * 500 for _lat, lng in points]


@pytest.fixture(autouse=True)
def stub_provider():
    provider = StubProvider()
    set_provider(provider)
    yield provider
    set_provider(None)


def test_ascent_descent_ignores_sub_noise_fluctuation() -> None:
    ascent, descent = _ascent_descent([10, 25, 26, 10, 11], noise_floor_m=10)
    assert ascent == 15
    assert descent == 15


def test_median_smoothing_removes_single_spike() -> None:
    assert _median_smooth([10, 10, 100, 10, 10], window=5) == [10, 10, 10, 10, 10]


def test_srtm_profile_applies_conservative_noise_floor(stub_provider) -> None:
    samples = [{"lat": 1.30, "lng": 103.80 + i * 0.0005, "distance_m": i * 55.0} for i in range(20)]
    values = [10.0 + (i * 1.2) for i in range(20)]  # sustained ~2% rise
    result = compute_profile_from_values(samples, values, stub_provider)
    assert result["available"] is True
    assert result["noise_floor_m"] == 10.0
    # A sustained rise is counted only when it clears the 10 m noise floor.
    assert 10 <= result["ascent_m"] < 23
    assert result["steepness_class"] != "unknown"
    assert result["profile"]["smoothed_elevations_m"]
    assert result["uncertainty"]["confidence"] == "low"


def test_turnaround_points_use_smoothed_elevation() -> None:
    # Raw samples from sample_along_line do not carry an elevation_m key; the
    # DEM high point must use the smoothed value instead of raising KeyError.
    samples = [{"lat": 1.30, "lng": 103.80 + i * 0.0005, "distance_m": i * 55.0} for i in range(10)]
    smoothed = [10, 10, 10, 10, 20, 10, 10, 10, 10, 10]
    points = _turnaround_points(samples, smoothed)
    assert len(points) == 1
    assert points[0]["kind"] == "dem_high_point"
    assert points[0]["elevation_m"] == 20
    assert points[0]["distance_m"] >= 150


def test_profile_handles_missing_dem_samples(stub_provider) -> None:
    samples = [{"lat": 1.30, "lng": 103.80, "distance_m": 0}]
    result = compute_profile_from_values(samples, [None], stub_provider)
    assert result["available"] is False
    assert result["no_data"] is True
    assert "No valid DEM values" in result["reason"]


@pytest.mark.asyncio
async def test_contours_are_approximate_and_not_fabricated() -> None:
    result = await contours((103.800, 1.300, 103.804, 1.304), interval_m=1.0)
    assert result["available"] is True
    assert result["type"] == "FeatureCollection"
    assert result["features"]
    assert result["properties"]["note"].startswith("Contours are interpolated")
    for feature in result["features"]:
        assert feature["properties"]["approximate"] is True
        assert feature["geometry"]["type"] == "MultiLineString"


@pytest.mark.asyncio
async def test_hillshade_returns_attributed_png() -> None:
    png, metadata = await hillshade_png((103.800, 1.300, 103.804, 1.304))
    assert png.startswith(b"\x89PNG")
    assert metadata["source"] == "stub-dem"
    assert "not a safety" in metadata["note"]
