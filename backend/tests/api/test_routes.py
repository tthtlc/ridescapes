"""Route creation, evidence cards and export without safety claims."""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import UserRole
from tests.factories import create_user
from tests.helpers import login


def route_payload(*, summary: str = "A test route with dated evidence and labelled sections.") -> dict:
    coords = [[103.8270, 1.2840], [103.8290, 1.2845], [103.8310, 1.2850]]
    return {
        "title": "Editor test route",
        "kind": "general",
        "themes": ["test"],
        "summary": summary,
        "description": "Test description. It makes no safety claim.",
        "geometry": {"type": "LineString", "coordinates": coords},
        "is_loop": False,
        "status": "published",
        "stops": [
            {
                "sequence": 1,
                "stop_kind": "start",
                "title": "Test start",
                "location": {"type": "Point", "coordinates": coords[0]},
                "safe_stop": True,
                "stopping_guidance": "Park off the path before checking the phone.",
            }
        ],
        "sections": [
            {
                "sequence": 1,
                "name": "Mapped test section",
                "section_kind": "mapped_cycling_path",
                "geometry": {"type": "LineString", "coordinates": coords[:2]},
                "source_category": "official_mapped",
                "evidence_status": "verified",
            },
            {
                "sequence": 2,
                "name": "Unverified test connector",
                "section_kind": "unverified_connector",
                "geometry": {"type": "LineString", "coordinates": coords[1:]},
                "source_category": "product_estimate",
                "evidence_status": "unverified",
            },
        ],
        "evidence": [
            {
                "evidence_category": "manual_curation",
                "evidence_status": "verified",
                "title": "Dated test source",
                "description": "A dated editorial check.",
                "source_url": "https://example.invalid/source",
                "confidence": "medium",
                "limitations": "Test evidence only.",
            }
        ],
        "source_note": "Test source note.",
    }


async def test_editor_route_card_counts_unverified_connectors(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "editor@example.com", role=UserRole.content_editor)
    headers = await login(client, "editor@example.com")
    created = await client.post("/api/v1/routes", json=route_payload(), headers=headers)
    assert created.status_code == 201, created.text
    route = created.json()
    assert route["status"] == "published"
    card = route["route_card"]
    assert card["review_before_departure"] is True
    assert card["unverified_connector_count"] == 1
    assert card["mapped_cycling_path_coverage_pct"] is not None
    assert card["lighting"]["available"] is False
    assert card["lighting"]["terminology"] == "mapped-lamp proximity coverage"
    assert card["elevation"]["available"] is False
    assert any("not evidence of safety" in check or "Do not use" in check for check in card["checks"])

    gpx = await client.get(f"/api/v1/routes/{route['id']}/gpx")
    assert gpx.status_code == 200
    assert gpx.headers["content-type"].startswith("application/gpx+xml")
    assert gpx.headers["x-route-version-id"] == route["route_version_id"]
    assert b"<gpx" in gpx.content[:200]

    elevation = await client.get(f"/api/v1/routes/{route['id']}/elevation")
    assert elevation.status_code == 200
    assert elevation.json()["available"] is False
    assert "No DEM provider" in elevation.json()["reason"]


async def test_route_creation_rejects_unsubstantiated_safety_copy(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "editor2@example.com", role=UserRole.content_editor)
    headers = await login(client, "editor2@example.com")
    response = await client.post(
        "/api/v1/routes",
        json=route_payload(summary="A safe route for the whole family."),
        headers=headers,
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "unsupported_safety_claim"
    assert "summary" == response.json()["error"]["details"]["field"]


async def test_route_creation_requires_editor_role(client: AsyncClient, db: AsyncSession) -> None:
    await create_user(db, "rider-editor@example.com")
    headers = await login(client, "rider-editor@example.com")
    response = await client.post("/api/v1/routes", json=route_payload(), headers=headers)
    assert response.status_code == 403


async def test_published_routes_require_evidence(client: AsyncClient, db: AsyncSession) -> None:
    await create_user(db, "editor3@example.com", role=UserRole.content_editor)
    headers = await login(client, "editor3@example.com")
    payload = route_payload()
    payload["evidence"] = []
    response = await client.post("/api/v1/routes", json=payload, headers=headers)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "evidence_required"
