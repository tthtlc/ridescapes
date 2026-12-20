"""Administrator people, presence and system views."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.enums import UserRole
from app.models.user import RefreshToken
from app.services import system_status
from tests.factories import create_user
from tests.helpers import login


async def test_admin_views_require_admin(client: AsyncClient, db: AsyncSession) -> None:
    await create_user(db, "plain-rider@example.com")
    rider_headers = await login(client, "plain-rider@example.com")

    assert (await client.get("/api/v1/admin/users")).status_code == 401
    assert (await client.get("/api/v1/admin/system")).status_code == 401
    assert (await client.get("/api/v1/admin/users", headers=rider_headers)).status_code == 403
    assert (await client.get("/api/v1/admin/system", headers=rider_headers)).status_code == 403


async def test_admin_nparks_import_requires_valid_dataset_kind(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "nparks-admin@example.com", role=UserRole.admin)
    headers = await login(client, "nparks-admin@example.com")

    missing = await client.post(
        "/api/v1/admin/imports",
        json={"adapter": "nparks_reference", "dry_run": True},
        headers=headers,
    )
    assert missing.status_code == 422
    assert missing.json()["error"]["code"] == "dataset_kind_required"

    unknown = await client.post(
        "/api/v1/admin/imports",
        json={
            "adapter": "nparks_reference",
            "dataset_kind": "not_a_dataset",
            "dry_run": True,
        },
        headers=headers,
    )
    assert unknown.status_code == 422
    assert unknown.json()["error"]["code"] == "dataset_kind_required"

    valid = await client.post(
        "/api/v1/admin/imports",
        json={
            "adapter": "nparks_reference",
            "dataset_kind": "nparks_tracks",
            "dry_run": True,
        },
        headers=headers,
    )
    assert valid.status_code == 202, valid.text
    payload = valid.json()
    assert payload["dry_run"] is True
    assert "nparks-reference --dataset nparks_tracks" in payload["cli"]


async def test_authenticated_request_records_last_seen(
    client: AsyncClient, db: AsyncSession
) -> None:
    user = await create_user(db, "presence@example.com")
    headers = await login(client, "presence@example.com")
    await db.refresh(user)
    updated_before = user.updated_at

    response = await client.get("/api/v1/me", headers=headers)
    assert response.status_code == 200, response.text
    await db.refresh(user)
    assert user.last_seen_at is not None
    assert user.updated_at == updated_before
    first_seen = user.last_seen_at

    # The per-process throttle should suppress an immediate second write.
    response = await client.get("/api/v1/me", headers=headers)
    assert response.status_code == 200, response.text
    await db.refresh(user)
    assert user.last_seen_at == first_seen


async def test_admin_users_presence_summary_and_filters(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(
        db, "admin-people@example.com", role=UserRole.admin, display_name="Ada Admin"
    )
    await create_user(db, "online-person@example.com", display_name="Online Person")
    await create_user(db, "idle-person@example.com", display_name="Idle Person")
    disabled = await create_user(db, "disabled-person@example.com")
    disabled.is_active = False
    await db.commit()

    admin_headers = await login(client, "admin-people@example.com")
    online_headers = await login(client, "online-person@example.com")
    await login(client, "idle-person@example.com")
    assert (await client.get("/api/v1/me", headers=online_headers)).status_code == 200

    response = await client.get("/api/v1/admin/users", headers=admin_headers)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["online_window_minutes"] == 5
    assert data["total"] == 4
    assert data["summary"] == {
        "total_users": 4,
        "active_users": 3,
        "online_now": 2,
        "signed_in": 3,
        "valid_sessions": 3,
    }

    items = {item["email"]: item for item in data["items"]}
    online_item = items["online-person@example.com"]
    assert online_item["online"] is True
    assert online_item["signed_in"] is True
    assert online_item["active_sessions"] == 1
    assert online_item["latest_client"]
    assert online_item["latest_session_at"]

    idle_item = items["idle-person@example.com"]
    assert idle_item["online"] is False
    assert idle_item["signed_in"] is True
    assert idle_item["last_seen_at"] is None

    disabled_item = items["disabled-person@example.com"]
    assert disabled_item["online"] is False
    assert disabled_item["signed_in"] is False

    online_filter = await client.get(
        "/api/v1/admin/users", params={"state": "online"}, headers=admin_headers
    )
    assert online_filter.status_code == 200, online_filter.text
    online_emails = {item["email"] for item in online_filter.json()["items"]}
    assert online_emails == {"admin-people@example.com", "online-person@example.com"}

    signed_in_filter = await client.get(
        "/api/v1/admin/users", params={"state": "signed_in"}, headers=admin_headers
    )
    signed_in_emails = {item["email"] for item in signed_in_filter.json()["items"]}
    assert signed_in_emails == {
        "admin-people@example.com",
        "online-person@example.com",
        "idle-person@example.com",
    }

    inactive_filter = await client.get(
        "/api/v1/admin/users", params={"state": "inactive"}, headers=admin_headers
    )
    assert [item["email"] for item in inactive_filter.json()["items"]] == [
        "disabled-person@example.com"
    ]

    search = await client.get(
        "/api/v1/admin/users", params={"q": "online-person"}, headers=admin_headers
    )
    assert [item["email"] for item in search.json()["items"]] == ["online-person@example.com"]

    by_role = await client.get(
        "/api/v1/admin/users", params={"role": "admin"}, headers=admin_headers
    )
    assert [item["email"] for item in by_role.json()["items"]] == ["admin-people@example.com"]

    page = await client.get(
        "/api/v1/admin/users", params={"limit": 1, "offset": 0}, headers=admin_headers
    )
    page_data = page.json()
    assert page_data["total"] == 4
    assert len(page_data["items"]) == 1

    invalid = await client.get(
        "/api/v1/admin/users", params={"state": "bogus"}, headers=admin_headers
    )
    assert invalid.status_code == 422


async def test_admin_users_excludes_revoked_and_expired_sessions(
    client: AsyncClient, db: AsyncSession
) -> None:
    await create_user(db, "session-admin@example.com", role=UserRole.admin)
    target = await create_user(db, "session-target@example.com")
    admin_headers = await login(client, "session-admin@example.com")
    await login(client, "session-target@example.com")

    tokens = (
        await db.execute(select(RefreshToken).where(RefreshToken.user_id == target.id))
    ).scalars().all()
    assert len(tokens) == 1
    tokens[0].revoked_at = datetime.now(UTC)
    await db.commit()

    response = await client.get(
        "/api/v1/admin/users",
        params={"q": "session-target@example.com"},
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    item = response.json()["items"][0]
    assert item["signed_in"] is False
    assert item["active_sessions"] == 0
    assert item["latest_client"] is None
    assert item["latest_session_at"] is None

    # A fresh login gets a new active token; an expired token must not count.
    await login(client, "session-target@example.com")
    tokens = (
        await db.execute(select(RefreshToken).where(RefreshToken.user_id == target.id))
    ).scalars().all()
    active = [token for token in tokens if token.revoked_at is None]
    assert len(active) == 1
    active[0].expires_at = datetime.now(UTC) - timedelta(minutes=1)
    await db.commit()

    response = await client.get(
        "/api/v1/admin/users",
        params={"q": "session-target@example.com"},
        headers=admin_headers,
    )
    item = response.json()["items"][0]
    assert item["signed_in"] is False
    assert item["active_sessions"] == 0


async def test_admin_system_metrics(client: AsyncClient, db: AsyncSession) -> None:
    await create_user(db, "system-admin@example.com", role=UserRole.admin)
    headers = await login(client, "system-admin@example.com")

    response = await client.get("/api/v1/admin/system", headers=headers)
    assert response.status_code == 200, response.text
    data = response.json()

    database = data["database"]
    assert database["status"] in {"ok", "degraded"}
    assert database["size_bytes"] and database["size_bytes"] > 0
    assert database["version"]
    assert database["connections"]["max"] is None or database["connections"]["max"] >= 1
    assert isinstance(database["top_tables"], list)

    storage = data["storage"]
    assert storage["backend"] == settings.media_storage
    if storage["available"]:
        assert storage["free_bytes"] is not None
        assert storage["total_bytes"] is not None
        assert storage["free_bytes"] <= storage["total_bytes"]
        assert storage["percent_used"] is not None
    else:
        assert storage["reason"]

    assert data["redis"]["status"] in {"ok", "unavailable"}
    assert data["services"]["api_version"]
    assert data["services"]["environment"] == settings.environment


async def test_admin_system_reports_missing_media_dir(
    client: AsyncClient, db: AsyncSession, monkeypatch, tmp_path
) -> None:
    await create_user(db, "system-missing-media@example.com", role=UserRole.admin)
    headers = await login(client, "system-missing-media@example.com")
    monkeypatch.setattr(settings, "media_storage", "local")
    monkeypatch.setattr(settings, "media_dir", str(tmp_path / "missing-media"))

    response = await client.get("/api/v1/admin/system", headers=headers)
    assert response.status_code == 200, response.text
    storage = response.json()["storage"]
    assert storage["available"] is False
    assert storage["total_bytes"] is None
    assert storage["free_bytes"] is None
    assert storage["reason"]


async def test_admin_system_reports_s3_storage(
    client: AsyncClient, db: AsyncSession, monkeypatch
) -> None:
    await create_user(db, "system-s3@example.com", role=UserRole.admin)
    headers = await login(client, "system-s3@example.com")
    monkeypatch.setattr(settings, "media_storage", "s3")

    response = await client.get("/api/v1/admin/system", headers=headers)
    assert response.status_code == 200, response.text
    storage = response.json()["storage"]
    assert storage["backend"] == "s3"
    assert storage["available"] is False
    assert storage["reason"]


async def test_admin_system_handles_unavailable_redis(
    client: AsyncClient, db: AsyncSession, monkeypatch
) -> None:
    await create_user(db, "system-redis@example.com", role=UserRole.admin)
    headers = await login(client, "system-redis@example.com")

    async def no_redis():
        return None

    monkeypatch.setattr(system_status, "get_redis", no_redis)
    response = await client.get("/api/v1/admin/system", headers=headers)
    assert response.status_code == 200, response.text
    redis = response.json()["redis"]
    assert redis["status"] == "unavailable"
    assert redis["backend"] == "in_process_fallback"
    assert redis["reason"]
