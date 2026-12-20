"""Route generation only traverses mapped geometry and labels uncertainty."""

from __future__ import annotations

import httpx
import respx
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from tests.factories import make_network, make_t_junction_network


async def test_planner_refuses_to_invent_a_route_without_a_dataset(
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/api/v1/routes/preview",
        json={
            "start": {"lat": 1.30, "lng": 103.80},
            "end": {"lat": 1.30, "lng": 103.805},
            "preferences": {"pace": "conversational"},
        },
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "cycling_network_unavailable"
    assert "will not invent a route" in response.json()["error"]["message"]


async def test_planner_builds_route_from_connected_mapped_segments(
    client: AsyncClient, db: AsyncSession
) -> None:
    network = await make_network(db)
    response = await client.post(
        "/api/v1/routes/preview",
        json={
            "start": {"lat": network["start"][0], "lng": network["start"][1]},
            "end": {"lat": network["end"][0], "lng": network["end"][1]},
            "preferences": {"pace": "conversational"},
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["alternatives"]
    alternative = body["alternatives"][0]
    assert alternative["mapped_cycling_path_coverage_pct"] == 100.0
    assert alternative["unverified_connector_count"] == 0
    assert alternative["crossing_count"] is None
    assert alternative["crossing_count_status"] == "not_available_in_source"
    assert alternative["duration_min_low"] > 0
    assert alternative["geometry"]["type"] == "LineString"
    assert alternative["evidence_summary"].startswith("100.0% of this route follows mapped cycling-path geometry")
    assert alternative["elevation"]["available"] is False
    assert body["data_versions"][0]["version_label"] == "test-2026-01-01"
    limitations = " ".join(body["limitations"]).lower()
    assert "establishes that a path is safe" in limitations or "not a safety" in limitations


async def test_planner_joins_mapped_paths_that_meet_at_a_t_junction(
    client: AsyncClient, db: AsyncSession
) -> None:
    """Source segments can end on another segment's interior, not at its ends.

    The planner must split that segment so the touching mapped geometry is
    traversable, without labelling the junction as a separate access link.
    """
    network = await make_t_junction_network(db)
    response = await client.post(
        "/api/v1/routes/preview",
        json={
            "start": {"lat": network["start"][0], "lng": network["start"][1]},
            "end": {"lat": network["end"][0], "lng": network["end"][1]},
            "preferences": {"pace": "conversational"},
        },
    )
    assert response.status_code == 200, response.text
    alternative = response.json()["alternatives"][0]
    assert alternative["mapped_cycling_path_coverage_pct"] == 100.0
    assert alternative["unverified_connector_count"] == 0
    coords = alternative["geometry"]["coordinates"]
    assert any(
        abs(lng - 103.8020) < 1e-6 and abs(lat - 1.3000) < 1e-6 for lng, lat in coords
    )


async def test_planner_reports_when_destination_is_off_network(
    client: AsyncClient, db: AsyncSession
) -> None:
    network = await make_network(db)
    response = await client.post(
        "/api/v1/routes/preview",
        json={
            "start": {"lat": network["start"][0], "lng": network["start"][1]},
            "end": {"lat": 1.34, "lng": 103.84},
            "preferences": {"pace": "conversational"},
        },
    )
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "no_route_found"
    assert "destination is more than 400 m" in error["message"]


@respx.mock
async def test_planner_uses_labelled_road_router_fallback_when_mapped_network_is_disconnected(
    client: AsyncClient, db: AsyncSession, monkeypatch
) -> None:
    network = await make_network(db)
    monkeypatch.setattr(settings, "fallback_router_enabled", True)
    monkeypatch.setattr(settings, "fallback_router_url", "https://router.test/brouter")
    brouter = respx.get("https://router.test/brouter").mock(
        return_value=httpx.Response(
            200,
            json={
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "geometry": {
                            "type": "LineString",
                            "coordinates": [[103.80, 1.30], [103.81, 1.305], [103.84, 1.34]],
                        },
                        "properties": {"track-length": "5200", "total-time": "1260"},
                    }
                ],
            },
        )
    )
    response = await client.post(
        "/api/v1/routes/preview",
        json={
            "start": {"lat": network["start"][0], "lng": network["start"][1]},
            "end": {"lat": 1.34, "lng": 103.84},
            "preferences": {"pace": "conversational"},
        },
    )
    assert response.status_code == 200, response.text
    assert brouter.called
    body = response.json()
    alternative = body["alternatives"][0]
    assert alternative["variant"] == "road_fallback"
    assert alternative["fallback_used"] is True
    assert alternative["router"] == "BRouter"
    assert alternative["mapped_cycling_path_coverage_pct"] == 0.0
    assert alternative["unverified_connector_count"] == 1
    assert "not an lta cycling-path route" in alternative["evidence_summary"].lower()
    assert body["methodology"].startswith("The mapped cycling-path graph could not connect")
    assert any("OpenStreetMap" in item["dataset"] for item in body["data_versions"])
    assert brouter.calls[0].request.url.params["profile"] == "trekking"


async def test_avoid_unverified_preference_is_reported(
    client: AsyncClient, db: AsyncSession
) -> None:
    network = await make_network(db)
    response = await client.post(
        "/api/v1/routes/preview",
        json={
            "start": {"lat": network["start"][0], "lng": network["start"][1]},
            "end": {"lat": network["end"][0], "lng": network["end"][1]},
            "preferences": {
                "pace": "relaxed",
                "accessibility_needs": ["avoid_unverified_connectors"],
            },
        },
    )
    assert response.status_code == 200, response.text
    statuses = {item["preference"]: item for item in response.json()["preference_status"]}
    assert statuses["avoid_unverified_connectors"]["applied"] is True
    assert "may still be unavoidable" in statuses["avoid_unverified_connectors"]["reason"]
