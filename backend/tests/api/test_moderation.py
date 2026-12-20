"""Path report lifecycle, moderation transitions, appeals and audit."""

from __future__ import annotations

from datetime import UTC, datetime

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import UserRole
from tests.factories import create_user, make_report_setup
from tests.helpers import login


async def test_report_verify_resolve_and_public_approximation(
    client: AsyncClient, db: AsyncSession
) -> None:
    reporter = await create_user(db, "reporter@example.com")
    await create_user(db, "moderator@example.com", role=UserRole.moderator)
    await create_user(db, "admin@example.com", role=UserRole.admin)
    reporter_headers = await login(client, "reporter@example.com")
    moderator_headers = await login(client, "moderator@example.com")
    admin_headers = await login(client, "admin@example.com")
    setup = await make_report_setup(db, reporter)

    created = await client.post(
        "/api/v1/reports",
        json={
            "category_slug": "blocked_path",
            "target_type": "route",
            "target_id": str(setup["route"].id),
            "description": "A construction hoarding blocks the full width of the path.",
            "lat": 1.2842345,
            "lng": 103.8281234,
            "observed_at": datetime.now(UTC).isoformat(),
            "is_public": True,
        },
        headers=reporter_headers,
    )
    assert created.status_code == 201, created.text
    report_id = created.json()["id"]
    assert created.json()["status"] == "submitted"
    assert created.json()["location"] is not None  # owner sees exact
    public_location_before = created.json()["public_location"]
    assert public_location_before is not None

    non_moderator = await client.post(
        f"/api/v1/reports/{report_id}/verify", headers=reporter_headers
    )
    assert non_moderator.status_code == 403

    queue = await client.get("/api/v1/moderation/queue", headers=moderator_headers)
    assert queue.status_code == 200
    assert any(item["kind"] == "report" and item["id"] == report_id for item in queue.json()["items"])

    verified = await client.post(f"/api/v1/reports/{report_id}/verify", headers=moderator_headers)
    assert verified.status_code == 200, verified.text
    assert verified.json()["status"] == "verified"

    public_list = await client.get("/api/v1/reports", params={"public_only": True})
    assert public_list.status_code == 200
    public_item = next(item for item in public_list.json()["items"] if item["id"] == report_id)
    assert "reporter_id" not in public_item
    assert "location" not in public_item
    assert public_item["public_location"] == public_location_before
    assert public_item["privacy_note"].startswith("Only an approximate public location")

    missing_note = await client.post(
        f"/api/v1/reports/{report_id}/resolve",
        json={"resolution_note": "", "is_public": True},
        headers=moderator_headers,
    )
    assert missing_note.status_code == 422

    resolved = await client.post(
        f"/api/v1/reports/{report_id}/resolve",
        json={"resolution_note": "Hoarding removed; path rechecked.", "is_public": True},
        headers=moderator_headers,
    )
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["status"] == "resolved"
    assert resolved.json()["resolution_note"].startswith("Hoarding removed")

    appeal = await client.post(
        f"/api/v1/reports/{report_id}/appeal",
        json={"reason": "I believe the report should remain visible with a different note."},
        headers=reporter_headers,
    )
    assert appeal.status_code == 200, appeal.text
    assert appeal.json()["status"] == "appealed"

    audit = await client.get("/api/v1/admin/audit", headers=admin_headers)
    assert audit.status_code == 200
    actions = {item["action"] for item in audit.json()["items"]}
    assert "report.create" in actions
    assert "report.update" in actions or "report.appeal" in actions

    overview = await client.get("/api/v1/admin/overview", headers=admin_headers)
    assert overview.status_code == 200
    assert overview.json()["moderation"]["pending_reports"] >= 1


async def test_report_history_and_status_guard(client: AsyncClient, db: AsyncSession) -> None:
    reporter = await create_user(db, "history-reporter@example.com")
    await create_user(db, "history-moderator@example.com", role=UserRole.moderator)
    reporter_headers = await login(client, "history-reporter@example.com")
    moderator_headers = await login(client, "history-moderator@example.com")
    setup = await make_report_setup(db, reporter)

    created = await client.post(
        "/api/v1/reports",
        json={
            "category_slug": "blocked_path",
            "target_type": "route",
            "target_id": str(setup["route"].id),
            "description": "The path has a temporary closure notice.",
            "is_public": False,
        },
        headers=reporter_headers,
    )
    report_id = created.json()["id"]
    detail = await client.get(f"/api/v1/reports/{report_id}", headers=reporter_headers)
    assert detail.status_code == 200
    assert detail.json()["history"][0]["to_status"] == "submitted"

    invalid = await client.patch(
        f"/api/v1/reports/{report_id}",
        json={"status": "resolved"},
        headers=moderator_headers,
    )
    assert invalid.status_code == 409
    assert invalid.json()["error"]["code"] == "invalid_report_transition"
