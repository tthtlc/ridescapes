"""Nature observation privacy, consent and moderation publication."""

from __future__ import annotations

from datetime import UTC, datetime

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ConsentType, UserRole
from tests.factories import create_user, grant_consent, make_nature_setup
from tests.helpers import login


def observation_payload(category: str, *, publish: bool = True) -> dict:
    return {
        "category_slug": category,
        "note": "Several dragonflies were patrolling the pond edge.",
        "observed_at": datetime.now(UTC).isoformat(),
        "lat": 1.3600123,
        "lng": 103.8400456,
        "publish_requested": publish,
        "data_use_acknowledged": publish,
        "public_area_label": "Test park",
    }


async def test_private_observation_is_not_public(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "observer@example.com")
    headers = await login(client, "observer@example.com")
    setup = await make_nature_setup(db)
    response = await client.post(
        "/api/v1/nature/observations",
        json=observation_payload(setup["category"].slug, publish=False),
        headers=headers,
    )
    assert response.status_code == 201, response.text
    assert response.json()["is_public"] is False
    assert response.json()["review_status"] == "not_reviewed"

    public_feed = await client.get("/api/v1/nature/observations")
    assert public_feed.status_code == 200
    assert public_feed.json()["items"] == []


async def test_public_observation_requires_consent(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "no-consent@example.com")
    headers = await login(client, "no-consent@example.com")
    setup = await make_nature_setup(db)
    response = await client.post(
        "/api/v1/nature/observations",
        json=observation_payload(setup["category"].slug, publish=True),
        headers=headers,
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "consent_required"


async def test_restricted_category_stays_private(
    client: AsyncClient, db: AsyncSession
) -> None:
    user = await create_user(db, "restricted@example.com")
    await grant_consent(db, user, ConsentType.observation_publication)
    headers = await login(client, "restricted@example.com")
    setup = await make_nature_setup(db)
    response = await client.post(
        "/api/v1/nature/observations",
        json=observation_payload(setup["restricted_category"].slug, publish=True),
        headers=headers,
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "restricted_category_private_only"


async def test_approved_observation_uses_approximate_public_location(
    client: AsyncClient, db: AsyncSession
) -> None:
    observer = await create_user(db, "approved-observer@example.com")
    await grant_consent(db, observer, ConsentType.observation_publication)
    await create_user(db, "moderator@example.com", role=UserRole.moderator)
    observer_headers = await login(client, "approved-observer@example.com")
    moderator_headers = await login(client, "moderator@example.com")
    setup = await make_nature_setup(db)

    created = await client.post(
        "/api/v1/nature/observations",
        json=observation_payload(setup["category"].slug, publish=True),
        headers=observer_headers,
    )
    assert created.status_code == 201, created.text
    observation_id = created.json()["id"]
    exact_location = created.json()["location"]
    assert created.json()["review_status"] == "pending_review"
    assert created.json()["location_policy"].startswith("Exact coordinates")

    queue = await client.get("/api/v1/moderation/queue", headers=moderator_headers)
    assert queue.status_code == 200
    assert any(item["kind"] == "nature_observation" for item in queue.json()["items"])

    action = await client.post(
        "/api/v1/moderation/actions",
        json={
            "target_type": "nature_observation",
            "target_id": observation_id,
            "action": "approve",
            "reason": "Conservation-safe public note with approximate location.",
        },
        headers=moderator_headers,
    )
    assert action.status_code == 201, action.text

    public_feed = await client.get("/api/v1/nature/observations")
    assert public_feed.status_code == 200
    public_item = public_feed.json()["items"][0]
    assert public_item["verified_by_reviewer"] is True
    assert public_item["location_policy"].startswith("Public approximate location only")
    assert public_item["location"] != exact_location
    assert public_item["approximate_location"] == public_item["location"]
    assert public_item["public_precision_m"] == 100

    owner_detail = await client.get(
        f"/api/v1/nature/observations/{observation_id}", headers=observer_headers
    )
    assert owner_detail.status_code == 200
    assert owner_detail.json()["location"] == exact_location


async def test_sensitive_category_uses_coarser_public_precision(
    client: AsyncClient, db: AsyncSession
) -> None:
    user = await create_user(db, "sensitive@example.com")
    await grant_consent(db, user, ConsentType.observation_publication)
    headers = await login(client, "sensitive@example.com")
    setup = await make_nature_setup(db)
    response = await client.post(
        "/api/v1/nature/observations",
        json=observation_payload(setup["sensitive_category"].slug, publish=True),
        headers=headers,
    )
    assert response.status_code == 201, response.text
    assert response.json()["public_precision_m"] == 500
    assert response.json()["sensitivity"] == "sensitive"
