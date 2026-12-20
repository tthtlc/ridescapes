"""Signed-in riders can review ephemeral route-preview sections."""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.route import PreviewReview
from tests.factories import create_user
from tests.helpers import login


def review_payload(*, verdict: str = "issue", note: str | None = "Barrier across the path.") -> dict:
    return {
        "route_start": {"lat": 1.30, "lng": 103.80},
        "route_end": {"lat": 1.34, "lng": 103.84},
        "section_name": "Connector requiring review",
        "section_kind": "unverified_connector",
        "source_category": "product_estimate",
        "source_segment_ids": [],
        "geometry": {
            "type": "LineString",
            "coordinates": [[103.80, 1.30], [103.84, 1.34]],
        },
        "verdict": verdict,
        "issue_category": "obstruction" if verdict == "issue" else None,
        "note": note,
    }


async def test_preview_review_requires_sign_in(client: AsyncClient) -> None:
    response = await client.post("/api/v1/routes/preview/reviews", json=review_payload())
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"


async def test_signed_in_rider_can_review_a_preview_section(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "reviewer@example.com")
    headers = await login(client, "reviewer@example.com")
    response = await client.post(
        "/api/v1/routes/preview/reviews", json=review_payload(), headers=headers
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["verdict"] == "issue"
    assert "does not verify" in body["message"]

    stored = (await db.execute(select(PreviewReview))).scalars().one()
    assert stored.verdict == "issue"
    assert stored.issue_category == "obstruction"
    assert stored.note == "Barrier across the path."
    assert stored.geometry is not None
    assert stored.geometry_hash is not None


async def test_issue_review_requires_a_description(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "reviewer2@example.com")
    headers = await login(client, "reviewer2@example.com")
    response = await client.post(
        "/api/v1/routes/preview/reviews",
        json=review_payload(note=None),
        headers=headers,
    )
    assert response.status_code == 422
