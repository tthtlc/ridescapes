"""Elevation provider abstraction, honest DEM sampling and terrain metrics.

Key limitations modelled here:

* DEM values are surface elevation, not bridge decks, underpasses or elevated
  paths.
* Missing cells are represented as ``None`` and are never interpolated across.
* Ascent uses a small noise floor so SRTM noise in Singapore's gentle terrain
  is not exaggerated.
* No output is a safety or accessibility assessment.
"""

from __future__ import annotations

import asyncio
import hashlib
import io
import json
import statistics
import zlib
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
import numpy as np
from PIL import Image

from app.core.config import settings
from app.core.errors import AppError
from app.core.logging import get_logger
from app.core.redis import cache_get_json, cache_set_json
from app.models.route import ElevationProfile, Route

logger = get_logger(__name__)

BASE_LIMITATIONS = [
    "DEM elevation is a surface model. It does not represent bridge decks, underpasses, elevated paths or road flyovers.",
    "Estimates are approximate. Do not use DEM gradients as a substitute for on-site slope measurement when accessibility matters.",
    "Singapore's relief is small; minor changes may be DEM noise, buildings or interpolation artefacts. "
    "For 30 m SRTM, a conservative 10 m noise floor is used for cumulative ascent; real short climbs may be undercounted.",
    "Terrain data is not a safety, accessibility or traffic assessment.",
]


class ElevationUnavailable(RuntimeError):
    pass


@dataclass
class ProviderMeta:
    name: str
    dataset: str
    resolution_m: float | None
    sample_date: str | None
    confidence: str
    limitations: list[str]


class ElevationProvider(Protocol):
    meta: ProviderMeta

    async def sample_many(self, points: list[tuple[float, float]]) -> list[float | None]:
        """Return elevations in metres aligned with points, or None for no data."""


class OpenTopoDataProvider:
    """Public SRTM 30m sampling via OpenTopoData.

    This is suitable for demos and low-volume planning. A production deployment
    should use a licensed/local DEM for reliability and higher resolution.
    """

    def __init__(self) -> None:
        self.meta = ProviderMeta(
            name="opentopodata",
            dataset=settings.elevation_dataset,
            resolution_m=settings.elevation_resolution_m,
            sample_date=settings.elevation_sample_date,
            confidence="low",
            limitations=BASE_LIMITATIONS
            + [
                "Source is NASA SRTM sampled through the public OpenTopoData service; public rate limits apply.",
                "SRTM resolution is approximately 30 m by 30 m.",
            ],
        )
        self._batch_size = 100
        self._lock = asyncio.Lock()

    async def _sample_uncached(self, points: list[tuple[float, float]]) -> list[float | None]:
        results: list[float | None] = []
        for start in range(0, len(points), self._batch_size):
            batch = points[start : start + self._batch_size]
            locations = "|".join(f"{lat:.6f},{lng:.6f}" for lat, lng in batch)
            url = f"{settings.elevation_base_url}/{settings.elevation_dataset}"
            try:
                async with httpx.AsyncClient(timeout=settings.elevation_timeout_seconds) as client:
                    response = await client.get(
                        url,
                        params={"locations": locations},
                        headers={"User-Agent": "RideScapes/1.0 (terrain planning; low volume)"},
                    )
                    response.raise_for_status()
                    payload = response.json()
            except (httpx.HTTPError, ValueError) as exc:
                raise ElevationUnavailable("Elevation provider request failed") from exc
            if payload.get("status") != "OK":
                raise ElevationUnavailable(
                    f"Elevation provider returned status {payload.get('status')!r}"
                )
            batch_results = payload.get("results", [])
            if len(batch_results) != len(batch):
                raise ElevationUnavailable("Elevation provider returned an unexpected number of results")
            for item in batch_results:
                value = item.get("elevation")
                results.append(float(value) if value is not None else None)
            if start + self._batch_size < len(points):
                await asyncio.sleep(1.1)
        return results

    async def sample_many(self, points: list[tuple[float, float]]) -> list[float | None]:
        if not points:
            return []
        # Cache by provider, dataset and coordinate quantised to ~1 m.
        keys = [f"dem:{self.meta.dataset}:{lat:.5f}:{lng:.5f}" for lat, lng in points]
        cached: list[float | None] = []
        missing_indices: list[int] = []
        missing_points: list[tuple[float, float]] = []
        for idx, key in enumerate(keys):
            value = await cache_get_json(key)
            if isinstance(value, dict) and "elevation" in value:
                cached.append(value["elevation"])
            else:
                cached.append(None)
                missing_indices.append(idx)
                missing_points.append(points[idx])
        if missing_points:
            try:
                async with self._lock:
                    sampled = await self._sample_uncached(missing_points)
            except ElevationUnavailable:
                raise
            for idx, key, value in zip(missing_indices, [keys[i] for i in missing_indices], sampled, strict=False):
                cached[idx] = value
                await cache_set_json(key, {"elevation": value}, settings.elevation_cache_seconds)
        return cached


class LocalDEMProvider:
    """Local GeoTIFF DEM (requires the optional ``raster`` extra)."""

    def __init__(self, path: str) -> None:
        try:
            import rasterio  # noqa: PLC0415
            from rasterio.transform import rowcol
            from rasterio.windows import Window  # noqa: PLC0415
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise ElevationUnavailable("Local DEM provider requires the 'raster' extra (rasterio)") from exc
        self._rasterio = rasterio
        self._rowcol = rowcol
        self._window_cls = Window
        self._dataset = rasterio.open(path)
        self._path = path
        self._nodata = self._dataset.nodata
        transform = self._dataset.transform
        self._res_m = abs(transform.a) * 111_320
        self.meta = ProviderMeta(
            name="local",
            dataset=f"local:{path}",
            resolution_m=round(self._res_m, 1),
            sample_date=settings.elevation_sample_date,
            confidence="medium" if self._res_m <= 10 else "low",
            limitations=BASE_LIMITATIONS + [f"Local DEM file: {path}"],
        )

    def _bilinear(self, lat: float, lng: float) -> float | None:
        ds = self._dataset
        try:
            row, col = self._rowcol(ds.transform, lng, lat, op=float)
        except Exception:
            return None
        r0, c0 = int(np.floor(row)), int(np.floor(col))
        if r0 < 0 or c0 < 0 or r0 + 1 >= ds.height or c0 + 1 >= ds.width:
            return None
        window = ds.read(1, window=self._window_cls(c0, r0, 2, 2), boundless=False)
        if window.shape != (2, 2):
            return None
        if self._nodata is not None and np.any(window == self._nodata):
            return None
        fr, fc = row - r0, col - c0
        top = window[0, 0] * (1 - fc) + window[0, 1] * fc
        bottom = window[1, 0] * (1 - fc) + window[1, 1] * fc
        return float(top * (1 - fr) + bottom * fr)

    async def sample_many(self, points: list[tuple[float, float]]) -> list[float | None]:
        return [self._bilinear(lat, lng) for lat, lng in points]


class DisabledProvider:
    def __init__(self, reason: str) -> None:
        self.reason = reason
        self.meta = ProviderMeta(
            name="disabled",
            dataset="none",
            resolution_m=None,
            sample_date=None,
            confidence="unavailable",
            limitations=BASE_LIMITATIONS + [reason],
        )

    async def sample_many(self, points: list[tuple[float, float]]) -> list[float | None]:
        raise ElevationUnavailable(self.reason)


_provider: ElevationProvider | None = None


def get_provider() -> ElevationProvider:
    global _provider
    if _provider is not None:
        return _provider
    if settings.elevation_provider == "disabled":
        _provider = DisabledProvider("No DEM provider is configured for this deployment.")
    elif settings.elevation_provider == "local":
        if not settings.dem_path:
            _provider = DisabledProvider("RS_DEM_PATH is not configured.")
        else:
            try:
                _provider = LocalDEMProvider(settings.dem_path)
            except Exception as exc:
                logger.warning("local_dem_unavailable", error=str(exc))
                _provider = DisabledProvider("The configured local DEM could not be opened.")
    else:
        _provider = OpenTopoDataProvider()
    return _provider


def set_provider(provider: ElevationProvider | None) -> None:
    """Test hook."""
    global _provider
    _provider = provider


def _provider_info(provider: ElevationProvider, extra_limitations: list[str] | None = None) -> dict[str, Any]:
    limitations = list(provider.meta.limitations)
    if extra_limitations:
        limitations.extend(extra_limitations)
    return {
        "source": provider.meta.name,
        "dataset": provider.meta.dataset,
        "resolution_m": provider.meta.resolution_m,
        "sample_date": provider.meta.sample_date,
        "confidence": provider.meta.confidence,
        "is_dem_surface_elevation": True,
        "limitations": limitations,
    }


async def point_elevation(lat: float, lng: float) -> dict[str, Any]:
    provider = get_provider()
    try:
        values = await provider.sample_many([(lat, lng)])
    except ElevationUnavailable as exc:
        return {
            "available": False,
            "status": "unavailable",
            "elevation_m": None,
            "reason": str(exc),
            "location": {"lat": lat, "lng": lng},
            **_provider_info(provider),
        }
    value = values[0] if values else None
    return {
        "available": value is not None,
        "status": "ok" if value is not None else "no_data",
        "elevation_m": value,
        "reason": None if value is not None else "No valid DEM cell at this location; no value is interpolated.",
        "location": {"lat": lat, "lng": lng},
        **_provider_info(provider),
    }


def _ascent_descent(values: list[float | None], noise_floor_m: float = 1.0) -> tuple[float, float]:
    """Noise-aware cumulative ascent/descent over contiguous valid runs."""
    ascent = descent = 0.0
    reference: float | None = None
    for value in values:
        if value is None:
            reference = None
            continue
        if reference is None:
            reference = value
            continue
        delta = value - reference
        if delta >= noise_floor_m:
            ascent += delta
            reference = value
        elif delta <= -noise_floor_m:
            descent += -delta
            reference = value
    return ascent, descent


def _median_smooth(values: list[float | None], window: int = 3) -> list[float | None]:
    out: list[float | None] = []
    half = window // 2
    for idx, value in enumerate(values):
        if value is None:
            out.append(None)
            continue
        neighbours = [
            v for v in values[max(0, idx - half) : min(len(values), idx + half + 1)] if v is not None
        ]
        out.append(statistics.median(neighbours) if neighbours else value)
    return out


def _gradients(samples: list[dict[str, Any]], window_m: float = 100.0) -> list[float]:
    gradients: list[float] = []
    n = len(samples)
    for i in range(n):
        j = i + 1
        while j < n and samples[j]["distance_m"] - samples[i]["distance_m"] < window_m:
            j += 1
        if j >= n:
            break
        block = samples[i : j + 1]
        if any(item["elevation_m"] is None for item in block):
            continue
        distance = block[-1]["distance_m"] - block[0]["distance_m"]
        if distance < window_m * 0.8 or distance <= 0:
            continue
        delta = block[-1]["elevation_m"] - block[0]["elevation_m"]
        gradients.append(delta / distance * 100.0)
    return gradients


def _turnaround_points(samples: list[dict[str, Any]], smooth: list[float | None]) -> list[dict[str, Any]]:
    points: list[dict[str, Any]] = []
    for i in range(2, len(samples) - 2):
        if smooth[i] is None:
            continue
        neighbours = [smooth[i - 2], smooth[i - 1], smooth[i + 1], smooth[i + 2]]
        if any(v is None for v in neighbours):
            continue
        prominence = float(smooth[i]) - max(float(neighbours[0]), float(neighbours[1]), float(neighbours[2]), float(neighbours[3]))
        if prominence >= 2.5 and samples[i]["distance_m"] >= 150:
            points.append(
                {
                    "distance_m": round(samples[i]["distance_m"], 1),
                    # Use the smoothed value already validated above; raw samples
                    # from sample_along_line do not carry an elevation_m key.
                    "elevation_m": round(float(smooth[i]), 1),
                    "lat": samples[i]["lat"],
                    "lng": samples[i]["lng"],
                    "prominence_m": round(prominence, 1),
                    "kind": "dem_high_point",
                    "note": "A DEM high point, not a verified viewpoint or turnaround.",
                }
            )
    return points


def _decode_profile_blob(blob: bytes) -> dict[str, Any]:
    return zlib.decompress(blob)


def compute_profile_from_values(
    samples: list[dict[str, Any]],
    values: list[float | None],
    provider: ElevationProvider,
) -> dict[str, Any]:
    elevations = list(values)
    known = [v for v in elevations if v is not None]
    if not known:
        return {
            "available": False,
            "reason": "No valid DEM values were returned for this geometry.",
            "profile": {"distances_m": [], "elevations_m": []},
            "no_data": True,
            **_provider_info(provider),
        }
    resolution = provider.meta.resolution_m or 30.0
    smoothing_window = 5
    noise_floor = 2.0 if resolution <= 10 else 10.0
    gradient_window = 100.0 if resolution <= 10 else 200.0
    smoothed = _median_smooth(elevations, window=smoothing_window)
    ascent, descent = _ascent_descent(smoothed, noise_floor_m=noise_floor)
    gradients = _gradients(
        [
            {
                "distance_m": sample["distance_m"],
                "elevation_m": smooth,
            }
            for sample, smooth in zip(samples, smoothed, strict=False)
        ],
        window_m=gradient_window,
    )
    max_gradient = max(gradients, key=abs) if gradients else None
    sustained = [g for g in gradients if abs(g) >= 1.0]
    max_sustained = max(sustained, key=abs) if sustained else None
    abs_sustained = abs(max_sustained) if max_sustained is not None else None
    if abs_sustained is None:
        steepness = "unknown"
    elif abs_sustained < 2:
        steepness = "flat_to_gentle"
    elif abs_sustained < 4:
        steepness = "gentle"
    elif abs_sustained < 7:
        steepness = "moderate"
    else:
        steepness = "steep_for_singapore_context"
    no_data_count = sum(1 for value in elevations if value is None)
    profile = {
        "distances_m": [round(sample["distance_m"], 1) for sample in samples],
        "elevations_m": [round(value, 1) if value is not None else None for value in elevations],
        "smoothed_elevations_m": [round(value, 1) if value is not None else None for value in smoothed],
        "smoothing_window_samples": smoothing_window,
        "note": (
            "Raw DEM samples are shown alongside a median-smoothed line. Terrain metrics use the smoothed line "
            "and a conservative noise floor to avoid over-interpreting SRTM noise in Singapore's low-relief terrain."
        ),
    }
    return {
        "available": True,
        "status": "ok",
        "profile": profile,
        "ascent_m": round(ascent, 1),
        "descent_m": round(descent, 1),
        "max_gradient_pct": round(max_gradient, 2) if max_gradient is not None else None,
        "max_sustained_gradient_pct": round(max_sustained, 2) if max_sustained is not None else None,
        "steepness_class": steepness,
        "gradient_window_m": gradient_window,
        "noise_floor_m": noise_floor,
        "smoothing_window_samples": smoothing_window,
        "no_data_samples": no_data_count,
        "turnaround_points": _turnaround_points(samples, smoothed),
        "uncertainty": {
            "confidence": provider.meta.confidence,
            "resolution_m": provider.meta.resolution_m,
            "note": (
                f"Ascent uses a {noise_floor:g} m noise floor and {gradient_window:g} m gradient windows to avoid "
                "over-interpreting small DEM changes in Singapore. Treat all terrain metrics as approximate."
            ),
        },
        **_provider_info(provider),
    }


async def profile_for_coords(
    coords: list[list[float]], spacing_m: float = 50.0
) -> dict[str, Any]:
    from app.services.geo import sample_along_line

    spacing = max(10.0, min(float(spacing_m), 500.0))
    sampled = sample_along_line(coords, spacing)
    if not sampled:
        raise AppError(422, "invalid_geometry", "A profile needs a line with at least two points")
    provider = get_provider()
    points = [(lat, lng) for lat, lng, _ in sampled]
    try:
        values = await provider.sample_many(points)
    except ElevationUnavailable as exc:
        return {
            "available": False,
            "status": "unavailable",
            "reason": str(exc),
            "profile": {"distances_m": [], "elevations_m": []},
            **_provider_info(provider),
        }
    samples = [
        {"lat": lat, "lng": lng, "distance_m": dist} for lat, lng, dist in sampled
    ]
    return compute_profile_from_values(samples, values, provider)


def geometry_hash(coords: list[list[float]]) -> str:
    canonical = ";".join(f"{float(lng):.6f},{float(lat):.6f}" for lng, lat in coords)
    return hashlib.sha256(canonical.encode()).hexdigest()


async def profile_for_route(
    db, route: Route, *, spacing_m: float | None = None, persist: bool = True
) -> dict[str, Any]:
    from app.services.geo import to_geojson

    geometry = to_geojson(route.geometry) or {}
    coords = geometry.get("coordinates", [])
    spacing = float(spacing_m or settings.elevation_default_spacing_m)
    ghash = geometry_hash(coords)
    provider = get_provider()
    if persist:
        from sqlalchemy import select

        stmt = select(ElevationProfile).where(
            ElevationProfile.route_id == route.id,
            ElevationProfile.route_geometry_hash == ghash,
            ElevationProfile.dem_version == provider.meta.dataset,
            ElevationProfile.sample_spacing_m == spacing,
        )
        existing = (await db.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            decoded = json.loads(_decode_profile_blob(existing.profile_blob))
            return {
                "available": True,
                "status": "ok",
                "profile": {
                    "distances_m": decoded["distances_m"],
                    "elevations_m": decoded["elevations_m"],
                },
                "ascent_m": existing.ascent_m,
                "descent_m": existing.descent_m,
                "max_gradient_pct": existing.max_gradient_pct,
                "max_sustained_gradient_pct": existing.max_sustained_gradient_pct,
                "steepness_class": existing.steepness_class,
                "turnaround_points": existing.turnaround_points,
                "uncertainty": {"confidence": existing.confidence, "resolution_m": existing.resolution_m},
                "source": existing.provider,
                "dataset": existing.dem_version,
                "resolution_m": existing.resolution_m,
                "sample_date": existing.sample_date,
                "confidence": existing.confidence,
                "is_dem_surface_elevation": True,
                "limitations": existing.limitations,
                "cached": True,
            }
    result = await profile_for_coords(coords, spacing)
    if persist and result.get("available"):
        payload = zlib.compress(
            json.dumps(result["profile"], separators=(",", ":")).encode("utf-8")
        )
        record = ElevationProfile(
            route_id=route.id,
            route_geometry_hash=ghash,
            provider=result.get("source", "unknown"),
            dem_version=result.get("dataset", "unknown"),
            resolution_m=result.get("resolution_m"),
            sample_date=result.get("sample_date"),
            sample_spacing_m=spacing,
            point_count=len(result["profile"]["distances_m"]),
            profile_blob=payload,
            ascent_m=result.get("ascent_m"),
            descent_m=result.get("descent_m"),
            max_gradient_pct=result.get("max_gradient_pct"),
            max_sustained_gradient_pct=result.get("max_sustained_gradient_pct"),
            steepness_class=result.get("steepness_class"),
            turnaround_points=result.get("turnaround_points", []),
            confidence=result.get("confidence", "low"),
            limitations=result.get("limitations", []),
        )
        db.add(record)
        await db.flush()
    return result


def estimate_duration_minutes(
    distance_m: float,
    ascent_m: float | None,
    *,
    pace: str = "conversational",
    elevation_available: bool = True,
    breaks: bool = True,
) -> dict[str, Any]:
    """Return a deliberately wide, clearly-labelled planning range.

    Speed is capped at a considerate shared-path pace; the model never assumes
    racing speeds. This is a product estimate, not navigation guidance.
    """
    base_speed_kmh = {"relaxed": 11.5, "conversational": 13.5, "steady": 15.5}.get(pace, 13.5)
    distance_km = distance_m / 1000.0
    climbing_extra_low = (ascent_m or 0) / 10.0 if ascent_m is not None else 0.0
    climbing_extra_high = (ascent_m or 0) / 6.0 if ascent_m is not None else 0.0
    moving_low = distance_km / (base_speed_kmh * 1.15) * 60 + climbing_extra_low
    moving_high = distance_km / (base_speed_kmh * 0.85) * 60 + climbing_extra_high
    break_minutes = min(60, distance_km * 2.0) if breaks else 0.0
    low = moving_low + break_minutes * 0.5
    high = moving_high + break_minutes
    if not elevation_available:
        low *= 0.9
        high *= 1.3
    return {
        "duration_min_low": int(round(low)),
        "duration_min_high": int(round(max(high, low + 5))),
        "base_speed_kmh_range": [round(base_speed_kmh * 0.85, 1), round(base_speed_kmh * 1.15, 1)],
        "assumptions": [
            "Planning estimate for a considerate shared-path pace, not a target speed.",
            "Includes a broad break allowance and stop time is additional.",
            "Elevation penalty uses a simple climbing allowance; it is not a physics model.",
        ],
        "elevation_used": bool(elevation_available and ascent_m is not None),
        "uncertainty": "wide" if not elevation_available else "moderate",
        "is_product_estimate": True,
    }


# ---------------------------------------------------------------------------
# Contours (marching squares, no external contour library)
# ---------------------------------------------------------------------------


async def _sample_grid(
    bbox: tuple[float, float, float, float], step_deg: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray, ProviderMeta]:
    minx, miny, maxx, maxy = bbox
    lngs = np.arange(minx, maxx + step_deg * 0.5, step_deg)
    lats = np.arange(miny, maxy + step_deg * 0.5, step_deg)
    if len(lngs) < 2 or len(lats) < 2:
        raise AppError(422, "bbox_too_small", "The bounding box is too small for the requested resolution")
    if len(lngs) * len(lats) > 1600:
        raise AppError(
            422,
            "bbox_too_large",
            "The requested grid is too large. Reduce the bounding box or use a local DEM for larger areas.",
        )
    points: list[tuple[float, float]] = []
    for lat in lats:
        for lng in lngs:
            points.append((float(lat), float(lng)))
    provider = get_provider()
    try:
        values = await provider.sample_many(points)
    except ElevationUnavailable as exc:
        raise AppError(
            503,
            "elevation_unavailable",
            f"Elevation data is unavailable: {exc}. No contour or hillshade is fabricated.",
        ) from exc
    grid = np.array([np.nan if v is None else v for v in values], dtype=float).reshape(len(lats), len(lngs))
    return np.array(lngs), np.array(lats), grid, provider.meta


def _marching_squares_segments(
    lngs: np.ndarray, lats: np.ndarray, grid: np.ndarray, threshold: float
) -> list[list[list[float]]]:
    segments: list[list[list[float]]] = []
    rows, cols = grid.shape
    for r in range(rows - 1):
        for c in range(cols - 1):
            v00 = grid[r, c]
            v10 = grid[r, c + 1]
            v11 = grid[r + 1, c + 1]
            v01 = grid[r + 1, c]
            if np.isnan([v00, v10, v11, v01]).any():
                continue
            code = (
                (1 if v00 >= threshold else 0)
                | (2 if v10 >= threshold else 0)
                | (4 if v11 >= threshold else 0)
                | (8 if v01 >= threshold else 0)
            )
            if code in (0, 15):
                continue
            x0, x1 = lngs[c], lngs[c + 1]
            y0, y1 = lats[r], lats[r + 1]

            def interp(a: float, b: float, va: float, vb: float) -> float:
                if vb == va:
                    return (a + b) / 2
                t = (threshold - va) / (vb - va)
                return a + (b - a) * t

            # edges: 0 top (v00-v10), 1 right (v10-v11), 2 bottom (v01-v11), 3 left (v00-v01)
            edge_points = {
                0: [interp(x0, x1, v00, v10), y0],
                1: [x1, interp(y0, y1, v10, v11)],
                2: [interp(x0, x1, v01, v11), y1],
                3: [x0, interp(y0, y1, v00, v01)],
            }
            table = {
                1: [(3, 0)],
                2: [(0, 1)],
                3: [(3, 1)],
                4: [(1, 2)],
                5: [(3, 2), (0, 1)],
                6: [(0, 2)],
                7: [(3, 2)],
                8: [(2, 3)],
                9: [(2, 0)],
                10: [(0, 3), (1, 2)],
                11: [(2, 1)],
                12: [(1, 3)],
                13: [(0, 1)],
                14: [(0, 3)],
            }
            for e1, e2 in table.get(code, []):
                segments.append([edge_points[e1], edge_points[e2]])
    return segments


async def contours(
    bbox: tuple[float, float, float, float], interval_m: float = 2.0
) -> dict[str, Any]:
    if interval_m <= 0 or interval_m > 25:
        raise AppError(422, "invalid_interval", "Contour interval must be between 0.5 m and 25 m")
    span_x = (bbox[2] - bbox[0]) * 111_320
    span_y = (bbox[3] - bbox[1]) * 110_574
    target_step_m = max(60.0, min(250.0, max(span_x, span_y) / 30))
    step_deg = target_step_m / 111_320
    lngs, lats, grid, meta = await _sample_grid(bbox, step_deg)
    if np.isnan(grid).all():
        return {
            "available": False,
            "type": "FeatureCollection",
            "features": [],
            "reason": "No valid DEM cells in this bounding box. No contours are fabricated.",
            "limitations": meta.limitations,
        }
    valid = grid[~np.isnan(grid)]
    min_value = float(np.floor(valid.min() / interval_m) * interval_m)
    max_value = float(np.ceil(valid.max() / interval_m) * interval_m)
    levels = np.arange(min_value, max_value + interval_m * 0.5, interval_m)
    features = []
    for level in levels:
        segments = _marching_squares_segments(lngs, lats, grid, float(level))
        if not segments:
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "MultiLineString", "coordinates": segments},
                "properties": {
                    "elevation_m": round(float(level), 1),
                    "interval_m": interval_m,
                    "approximate": True,
                    "source": meta.name,
                    "resolution_m": meta.resolution_m,
                },
            }
        )
    return {
        "available": True,
        "type": "FeatureCollection",
        "features": features,
        "properties": {
            "bbox": list(bbox),
            "interval_m": interval_m,
            "grid_step_m_approx": round(step_deg * 111_320, 1),
            "cell_count": int(grid.size),
            "no_data_cells": int(np.isnan(grid).sum()),
            "source": meta.name,
            "dataset": meta.dataset,
            "resolution_m": meta.resolution_m,
            "sample_date": meta.sample_date,
            "confidence": meta.confidence,
            "note": "Contours are interpolated from DEM cells and are approximate. They are not survey data.",
            "limitations": meta.limitations,
        },
    }


async def hillshade_png(
    bbox: tuple[float, float, float, float], azimuth: float = 315.0, altitude: float = 45.0
) -> tuple[bytes, dict[str, Any]]:
    span_x = (bbox[2] - bbox[0]) * 111_320
    span_y = (bbox[3] - bbox[1]) * 110_574
    target_step_m = max(60.0, min(200.0, max(span_x, span_y) / 36))
    step_deg = target_step_m / 111_320
    lngs, lats, grid, meta = await _sample_grid(bbox, step_deg)
    if np.isnan(grid).all():
        raise AppError(503, "elevation_unavailable", "No valid DEM cells are available for hillshade")
    filled = np.where(np.isnan(grid), np.nanmedian(grid), grid)
    dy = target_step_m
    dx = target_step_m
    dz_dy, dz_dx = np.gradient(filled, dy, dx)
    slope = np.arctan(np.sqrt(dz_dx**2 + dz_dy**2))
    aspect = np.arctan2(-dz_dx, dz_dy)
    az = np.radians(azimuth)
    alt = np.radians(altitude)
    shaded = (
        np.cos(alt) * np.cos(slope) + np.sin(alt) * np.sin(slope) * np.cos(az - aspect)
    )
    shaded = np.clip(shaded, 0, 1)
    image_array = (shaded * 255).astype(np.uint8)
    image_array = np.flipud(image_array)
    alpha = np.where(np.isnan(grid), 0, 210).astype(np.uint8)
    alpha = np.flipud(alpha)
    rgba = np.dstack([image_array, image_array, image_array, alpha])
    image = Image.fromarray(rgba, mode="RGBA")
    buf = io.BytesIO()
    image.save(buf, format="PNG", optimize=True)
    metadata = {
        "bbox": list(bbox),
        "azimuth_deg": azimuth,
        "altitude_deg": altitude,
        "size_px": [image.width, image.height],
        "source": meta.name,
        "dataset": meta.dataset,
        "resolution_m": meta.resolution_m,
        "confidence": meta.confidence,
        "note": "Hillshade is a visual terrain aid only, not a safety or accessibility assessment.",
        "limitations": meta.limitations,
    }
    return buf.getvalue(), metadata
