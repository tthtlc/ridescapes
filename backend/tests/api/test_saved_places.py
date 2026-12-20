"""Private saved places: ownership, provenance, validation and the per-user limit."""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1 import saved_places as saved_places_api
from app.models.user import SavedPlace
from tests.factories import create_user
from tests.helpers import login

PLACE = {
    "name": "East Coast Park stop",
    "note": "Bench with shade before the bridge.",
    "lat": 1.30074,
    "lng": 103.91253,
    "source_layer": "nature_stops",
    "source_feature_id": "nature-stop-1",
    "source_url": "/nature/demo-nature",
    "evidence_category": "manual_curation",
    "evidence_status": "verified",
}


async def test_requires_authentication(client: AsyncClient) -> None:
    assert (await client.get("/api/v1/me/saved-places")).status_code == 401
    assert (await client.post("/api/v1/me/saved-places", json=PLACE)).status_code == 401


async def test_create_list_update_delete_roundtrip(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "saver@example.com")
    headers = await login(client, "saver@example.com")

    created = await client.post("/api/v1/me/saved-places", json=PLACE, headers=headers)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["name"] == PLACE["name"]
    assert body["lat"] == PLACE["lat"]
    assert body["lng"] == PLACE["lng"]
    assert body["source_layer"] == "nature_stops"
    assert body["source_feature_id"] == "nature-stop-1"
    assert body["source_url"] == "/nature/demo-nature"
    assert body["evidence_category"] == "manual_curation"
    assert body["evidence_status"] == "verified"
    assert body["created_at"]
    place_id = body["id"]

    listed = await client.get("/api/v1/me/saved-places", headers=headers)
    assert listed.status_code == 200
    payload = listed.json()
    assert [item["id"] for item in payload["items"]] == [place_id]
    assert payload["limit"] == saved_places_api.MAX_SAVED_PLACES
    assert "private to your account" in payload["note"]

    updated = await client.patch(
        f"/api/v1/me/saved-places/{place_id}",
        json={"name": "  Bridge bench  ", "note": "Shade and water."},
        headers=headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Bridge bench"
    assert updated.json()["note"] == "Shade and water."
    assert updated.json()["lat"] == PLACE["lat"]

    deleted = await client.delete(f"/api/v1/me/saved-places/{place_id}", headers=headers)
    assert deleted.status_code == 204
    after = await client.get("/api/v1/me/saved-places", headers=headers)
    assert after.json()["items"] == []


async def test_another_user_cannot_see_or_change_a_saved_place(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "owner@example.com")
    await create_user(db, "other@example.com")
    owner_headers = await login(client, "owner@example.com")
    other_headers = await login(client, "other@example.com")

    created = await client.post("/api/v1/me/saved-places", json=PLACE, headers=owner_headers)
    place_id = created.json()["id"]

    other_list = await client.get("/api/v1/me/saved-places", headers=other_headers)
    assert other_list.json()["items"] == []

    refused_update = await client.patch(
        f"/api/v1/me/saved-places/{place_id}",
        json={"name": "Mine now"},
        headers=other_headers,
    )
    assert refused_update.status_code == 404
    assert refused_update.json()["error"]["code"] == "saved_place_not_found"

    refused_delete = await client.delete(
        f"/api/v1/me/saved-places/{place_id}", headers=other_headers
    )
    assert refused_delete.status_code == 404

    still_there = await client.get("/api/v1/me/saved-places", headers=owner_headers)
    assert [item["id"] for item in still_there.json()["items"]] == [place_id]


async def test_validation_and_unknown_ids(client: AsyncClient, db: AsyncSession) -> None:
    await create_user(db, "validator@example.com")
    headers = await login(client, "validator@example.com")

    cases = [
        {**PLACE, "name": "   "},
        {**PLACE, "lat": 91},
        {**PLACE, "lng": -181},
        {**PLACE, "note": "x" * 501},
        {**PLACE, "name": "x" * 81},
        {**PLACE, "evidence_category": "not_a_category"},
    ]
    for payload in cases:
        response = await client.post("/api/v1/me/saved-places", json=payload, headers=headers)
        assert response.status_code == 422, payload

    missing = await client.patch(
        "/api/v1/me/saved-places/not-a-uuid", json={"name": "Nope"}, headers=headers
    )
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "saved_place_not_found"

    created = await client.post(
        "/api/v1/me/saved-places",
        json={"name": "  Dropped pin  ", "lat": 1.31, "lng": 103.91},
        headers=headers,
    )
    assert created.status_code == 201
    assert created.json()["name"] == "Dropped pin"
    assert created.json()["source_layer"] is None


async def test_saved_place_limit_is_enforced(
    client: AsyncClient, db: AsyncSession, monkeypatch
) -> None:
    monkeypatch.setattr(saved_places_api, "MAX_SAVED_PLACES", 2)
    await create_user(db, "collector@example.com")
    headers = await login(client, "collector@example.com")

    first = await client.post(
        "/api/v1/me/saved-places", json={**PLACE, "name": "One"}, headers=headers
    )
    second = await client.post(
        "/api/v1/me/saved-places", json={**PLACE, "name": "Two"}, headers=headers
    )
    assert first.status_code == 201
    assert second.status_code == 201
    assert second.json()["remaining"] == 0

    third = await client.post(
        "/api/v1/me/saved-places", json={**PLACE, "name": "Three"}, headers=headers
    )
    assert third.status_code == 409
    assert third.json()["error"]["code"] == "saved_place_limit"

    listed = await client.get("/api/v1/me/saved-places", headers=headers)
    assert len(listed.json()["items"]) == 2
    assert listed.json()["limit"] == 2
    assert listed.json()["remaining"] == 0


async def test_export_includes_saved_places_and_account_deletion_clears_them(
    client: AsyncClient, db: AsyncSession
) -> None:
    user = await create_user(db, "portable@example.com")
    headers = await login(client, "portable@example.com")
    created = await client.post("/api/v1/me/saved-places", json=PLACE, headers=headers)
    assert created.status_code == 201

    exported = await client.get("/api/v1/me/export", headers=headers)
    assert exported.status_code == 200
    saved = exported.json()["saved_places"]
    assert len(saved) == 1
    assert saved[0]["name"] == PLACE["name"]
    assert saved[0]["lat"] == PLACE["lat"]
    assert saved[0]["source_feature_id"] == "nature-stop-1"

    deleted = await client.post(
        "/api/v1/me/deletion-request",
        json={"confirmation": "DELETE", "reason": "Test account removal"},
        headers=headers,
    )
    assert deleted.status_code == 202, deleted.text
    remaining = (
        await db.execute(
            select(func.count()).select_from(SavedPlace).where(SavedPlace.user_id == user.id)
        )
    ).scalar_one()
    assert remaining == 0
