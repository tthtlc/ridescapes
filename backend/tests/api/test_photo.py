"""Private photo itineraries, arrival estimates and permission-gated publishing."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.factories import create_user, make_photo_setup, photo_itinerary_payload
from tests.helpers import login


async def test_itinerary_separates_riding_line_from_photo_point(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "photographer@example.com")
    headers = await login(client, "photographer@example.com")
    setup = await make_photo_setup(db)
    payload = photo_itinerary_payload(str(setup["route"].id))

    response = await client.post("/api/v1/photo/itineraries", json=payload, headers=headers)
    assert response.status_code == 201, response.text
    itinerary = response.json()
    assert itinerary["is_private"] is True
    assert itinerary["status"] == "private"
    assert len(itinerary["stops"]) == 3
    assert itinerary["workflow"]["stop_first_then_photograph"] is True
    assert itinerary["workflow"]["riding_line_separate_from_photo_point"] is True

    for stop in itinerary["stops"]:
        assert stop["viewpoint"]["ride_line_point"] != stop["viewpoint"]["location"]
        assert stop["riding_instruction"].startswith("Ride to the stopping point")
        assert "do not stop on the riding line" in stop["riding_instruction"]
        assert stop["photography_instruction"].startswith("Stop and photograph")
        assert stop["safety_prompt"].startswith("Stop first.")
        assert stop["arrival_at"]
        assert stop["sun_altitude_deg"] is not None

    summary = itinerary["arrival_estimates"]["summary"]
    assert summary["total_minutes"] > 0
    assert summary["speed_assumptions_kmh"] == [11.0, 13.5, 16.0]
    assert "planning estimates" in summary["note"]


async def test_itinerary_is_private_to_owner(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "owner@example.com")
    owner_headers = await login(client, "owner@example.com")
    setup = await make_photo_setup(db)
    created = await client.post(
        "/api/v1/photo/itineraries",
        json=photo_itinerary_payload(str(setup["route"].id)),
        headers=owner_headers,
    )
    assert created.status_code == 201
    itinerary_id = created.json()["id"]

    await create_user(db, "other@example.com")
    other_headers = await login(client, "other@example.com")
    refused = await client.get(f"/api/v1/photo/itineraries/{itinerary_id}", headers=other_headers)
    assert refused.status_code == 403

    owner = await client.get(f"/api/v1/photo/itineraries/{itinerary_id}", headers=owner_headers)
    assert owner.status_code == 200


async def test_future_weather_is_not_presented_as_a_forecast(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "weather@example.com")
    headers = await login(client, "weather@example.com")
    setup = await make_photo_setup(db)
    payload = photo_itinerary_payload(str(setup["route"].id), day=datetime.now(UTC).date() + timedelta(days=10))
    created = await client.post("/api/v1/photo/itineraries", json=payload, headers=headers)
    assert created.status_code == 201, created.text
    preview = await client.get(
        f"/api/v1/photo/itineraries/{created.json()['id']}/weather-preview", headers=headers
    )
    assert preview.status_code == 200
    assert preview.json()["available"] is False
    assert "not available for this itinerary date" in preview.json()["reason"]


async def test_publish_requires_permission_confirmation_and_creates_route(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "publisher@example.com")
    headers = await login(client, "publisher@example.com")
    setup = await make_photo_setup(db)
    created = await client.post(
        "/api/v1/photo/itineraries",
        json=photo_itinerary_payload(str(setup["route"].id)),
        headers=headers,
    )
    assert created.status_code == 201, created.text
    itinerary_id = created.json()["id"]

    refused = await client.post(
        f"/api/v1/photo/itineraries/{itinerary_id}/publish",
        json={"photo_permission_confirmed": False, "permission_notes": "No permissions checked"},
        headers=headers,
    )
    assert refused.status_code == 422

    published = await client.post(
        f"/api/v1/photo/itineraries/{itinerary_id}/publish",
        json={
            "photo_permission_confirmed": True,
            "permission_notes": "Public outdoor areas checked; no identifiable people; no drone used.",
            "title": "Published test photo loop",
        },
        headers=headers,
    )
    assert published.status_code == 200, published.text
    home = published.json()
    published_route = home["published_route"]
    assert published_route["kind"] == "photo"
    assert published_route["status"] == "published"
    assert len(published_route["stops"]) == 3
    assert home["itinerary"]["published_route_id"] == published_route["id"]
    evidence_titles = [item["title"] for item in published_route["evidence"]]
    assert "Photo permissions confirmed by publisher" in evidence_titles
    assert "Sun and arrival-time calculations" in evidence_titles

    second = await client.post(
        f"/api/v1/photo/itineraries/{itinerary_id}/publish",
        json={"photo_permission_confirmed": True, "permission_notes": "Again"},
        headers=headers,
    )
    assert second.status_code == 409
