"""Social ride joining, approval, participant privacy and consent-gated sharing."""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ConsentType, UserRole
from tests.factories import create_user, grant_consent, make_social_setup
from tests.helpers import login


async def test_hosting_requires_ride_leader_role(client: AsyncClient, db: AsyncSession) -> None:
    await create_user(db, "plain@example.com")
    headers = await login(client, "plain@example.com")
    response = await client.post(
        "/api/v1/social/rides",
        json={
            "title": "Not allowed ride",
            "description": "A long enough description for the request.",
            "meet_area_label": "Test area",
            "meet_area_lat": 1.3,
            "meet_area_lng": 103.9,
            "start_time": "2026-12-20T08:00:00+08:00",
            "end_time": "2026-12-20T10:00:00+08:00",
            "expectations": "We ride together and regroup.",
        },
        headers=headers,
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ride_leader_required"


async def test_join_approval_and_exact_meeting_point(client: AsyncClient, db: AsyncSession) -> None:
    setup = await make_social_setup(db)
    ride_id = setup["ride"].id
    rider_headers = await login(client, "rider@example.com")
    leader_headers = await login(client, "leader@example.com")

    public = await client.get(f"/api/v1/social/rides/{ride_id}")
    assert public.status_code == 200
    assert public.json()["exact_meeting_point"] is None
    assert public.json()["meet_area"] is not None
    assert public.json()["my_status"] is None

    joined = await client.post(
        f"/api/v1/social/rides/{ride_id}/join",
        json={"message": "I am new to group rides and will bring a spare tube."},
        headers=rider_headers,
    )
    assert joined.status_code == 201, joined.text
    assert joined.json()["status"] == "requested"

    pending_view = await client.get(f"/api/v1/social/rides/{ride_id}", headers=rider_headers)
    assert pending_view.json()["my_status"] == "requested"
    assert pending_view.json()["exact_meeting_point"] is None
    assert pending_view.json()["chat_unlocked"] is False

    leader_view = await client.get(f"/api/v1/social/rides/{ride_id}", headers=leader_headers)
    requests = [item for item in leader_view.json()["participants"] if item["status"] == "requested"]
    assert len(requests) == 1
    assert requests[0]["user_id"] == str(setup["rider"].id)

    decision = await client.post(
        f"/api/v1/social/rides/{ride_id}/participants/{setup['rider'].id}/decision",
        json={"approved": True, "note": "Welcome."},
        headers=leader_headers,
    )
    assert decision.status_code == 200, decision.text
    assert decision.json()["status"] == "approved"

    approved_view = await client.get(f"/api/v1/social/rides/{ride_id}", headers=rider_headers)
    assert approved_view.json()["my_status"] == "approved"
    assert approved_view.json()["exact_meeting_point"] is not None
    assert approved_view.json()["chat_unlocked"] is True
    assert approved_view.json()["participant_count"] == 2


async def test_pending_requests_are_private_to_host_and_leader(
    client: AsyncClient, db: AsyncSession
) -> None:
    setup = await make_social_setup(db)
    ride_id = setup["ride"].id
    await create_user(db, "request-a@example.com", display_name="Request A")
    await create_user(db, "request-b@example.com", display_name="Request B")
    await create_user(db, "moderator@example.com", role=UserRole.moderator)
    a_headers = await login(client, "request-a@example.com")
    b_headers = await login(client, "request-b@example.com")
    leader_headers = await login(client, "leader@example.com")

    for headers in (a_headers, b_headers):
        response = await client.post(f"/api/v1/social/rides/{ride_id}/join", json={}, headers=headers)
        assert response.status_code == 201

    await client.post(
        f"/api/v1/social/rides/{ride_id}/participants/"
        f"{(await client.get('/api/v1/me', headers=a_headers)).json()['id']}/decision",
        json={"approved": True},
        headers=leader_headers,
    )

    a_participants = await client.get(
        f"/api/v1/social/rides/{ride_id}/participants", headers=a_headers
    )
    assert a_participants.status_code == 200
    statuses = {item["status"] for item in a_participants.json()["items"]}
    assert statuses == {"approved"}
    names = {item["display_name"] for item in a_participants.json()["items"]}
    assert "Request B" not in names
    assert "Request A" in names

    leader_participants = await client.get(
        f"/api/v1/social/rides/{ride_id}/participants", headers=leader_headers
    )
    leader_statuses = {item["status"] for item in leader_participants.json()["items"]}
    assert "requested" in leader_statuses


async def test_private_message_requires_membership(client: AsyncClient, db: AsyncSession) -> None:
    setup = await make_social_setup(db)
    ride_id = setup["ride"].id
    rider_headers = await login(client, "rider@example.com")
    leader_headers = await login(client, "leader@example.com")

    before = await client.get(f"/api/v1/social/rides/{ride_id}/messages", headers=rider_headers)
    assert before.status_code == 403

    await client.post(f"/api/v1/social/rides/{ride_id}/join", json={}, headers=rider_headers)
    await client.post(
        f"/api/v1/social/rides/{ride_id}/participants/{setup['rider'].id}/decision",
        json={"approved": True},
        headers=leader_headers,
    )
    message = await client.post(
        f"/api/v1/social/rides/{ride_id}/messages",
        json={"body": "See you at the start. I will bring a spare tube."},
        headers=rider_headers,
    )
    assert message.status_code == 201, message.text
    history = await client.get(f"/api/v1/social/rides/{ride_id}/messages", headers=leader_headers)
    assert history.status_code == 200
    assert history.json()["items"][0]["body"].startswith("See you at the start")


async def test_location_sharing_requires_consent_and_can_be_hidden(
    client: AsyncClient, db: AsyncSession
) -> None:
    setup = await make_social_setup(db)
    ride_id = setup["ride"].id
    rider = setup["rider"]
    rider_headers = await login(client, "rider@example.com")
    leader_headers = await login(client, "leader@example.com")
    await client.post(f"/api/v1/social/rides/{ride_id}/join", json={}, headers=rider_headers)
    await client.post(
        f"/api/v1/social/rides/{ride_id}/participants/{rider.id}/decision",
        json={"approved": True},
        headers=leader_headers,
    )

    share_payload = {"lat": 1.3002, "lng": 103.9006, "hours": 2}
    no_consent = await client.post(
        f"/api/v1/social/rides/{ride_id}/location-share",
        json=share_payload,
        headers=rider_headers,
    )
    assert no_consent.status_code == 403
    assert no_consent.json()["error"]["code"] == "consent_required"

    await grant_consent(db, rider, ConsentType.social_location_sharing)
    approximate = await client.post(
        f"/api/v1/social/rides/{ride_id}/location-share",
        json=share_payload,
        headers=rider_headers,
    )
    assert approximate.status_code == 200, approximate.text
    assert approximate.json()["precision"] == "approximate"

    precise_without_consent = await client.post(
        f"/api/v1/social/rides/{ride_id}/location-share",
        json={**share_payload, "share_precise": True},
        headers=rider_headers,
    )
    assert precise_without_consent.status_code == 403
    assert precise_without_consent.json()["error"]["code"] == "consent_required"

    await grant_consent(db, rider, ConsentType.location_precise)
    precise = await client.post(
        f"/api/v1/social/rides/{ride_id}/location-share",
        json={**share_payload, "share_precise": True},
        headers=rider_headers,
    )
    assert precise.status_code == 200, precise.text
    assert precise.json()["precision"] == "precise"

    participants = await client.get(
        f"/api/v1/social/rides/{ride_id}/participants", headers=leader_headers
    )
    own = next(item for item in participants.json()["items"] if item["user_id"] == str(rider.id))
    assert own["location_precision"] == "precise_shared_with_consent"
    assert own["location"] is not None

    hidden = await client.delete(
        f"/api/v1/social/rides/{ride_id}/location-share", headers=rider_headers
    )
    assert hidden.status_code == 200
    assert hidden.json()["sharing_enabled"] is False

    participants_after = await client.get(
        f"/api/v1/social/rides/{ride_id}/participants", headers=leader_headers
    )
    own_after = next(
        item for item in participants_after.json()["items"] if item["user_id"] == str(rider.id)
    )
    assert own_after["location"] is None


async def test_blocked_user_cannot_join(client: AsyncClient, db: AsyncSession) -> None:
    setup = await make_social_setup(db)
    ride_id = setup["ride"].id
    rider_headers = await login(client, "rider@example.com")
    leader_headers = await login(client, "leader@example.com")

    block = await client.post(
        "/api/v1/me/blocks",
        json={"user_id": str(setup["rider"].id), "reason": "Test block"},
        headers=leader_headers,
    )
    assert block.status_code == 201, block.text

    refused = await client.post(
        f"/api/v1/social/rides/{ride_id}/join", json={}, headers=rider_headers
    )
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "blocked"
