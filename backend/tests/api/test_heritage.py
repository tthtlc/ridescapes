"""Heritage stop content, sourced citations and stop-gated audio."""

from __future__ import annotations

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.factories import create_user, make_heritage_setup
from tests.helpers import login


async def test_stop_content_is_sourced_and_audio_stays_locked(
    client: AsyncClient, db: AsyncSession
) -> None:
    setup = await make_heritage_setup(db)
    stop_id = setup["stop"].id

    response = await client.get(f"/api/v1/heritage/stops/{stop_id}")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["sources"][0]["publisher"] == "Test publisher"
    assert body["factual_vs_interpretation"]["factual_content"]
    audio = body["media"]["audio"]
    assert audio and audio[0]["locked"] is True
    assert audio[0]["url"] is None
    assert body["audio_playback_rule"].startswith("Audio can only be requested")


async def test_audio_unlock_requires_stopped_confirmation_and_proximity(
    client: AsyncClient, db: AsyncSession
) -> None:
    setup = await make_heritage_setup(db)
    await create_user(db, "listener@example.com")
    headers = await login(client, "listener@example.com")
    stop_id = setup["stop"].id

    unauthenticated = await client.post(
        f"/api/v1/heritage/stops/{stop_id}/progress",
        json={"lat": 1.2840, "lng": 103.8270, "stopped": True, "stopped_seconds": 10},
    )
    assert unauthenticated.status_code == 401

    moving = await client.post(
        f"/api/v1/heritage/stops/{stop_id}/progress",
        json={"lat": 1.2840, "lng": 103.8270, "stopped": False, "stopped_seconds": 10},
        headers=headers,
    )
    assert moving.status_code == 409
    assert moving.json()["error"]["code"] == "not_stopped"

    short_stop = await client.post(
        f"/api/v1/heritage/stops/{stop_id}/progress",
        json={"lat": 1.2840, "lng": 103.8270, "stopped": True, "stopped_seconds": 1},
        headers=headers,
    )
    assert short_stop.status_code == 409

    far_away = await client.post(
        f"/api/v1/heritage/stops/{stop_id}/progress",
        json={"lat": 1.3000, "lng": 103.9000, "stopped": True, "stopped_seconds": 10},
        headers=headers,
    )
    assert far_away.status_code == 422
    assert far_away.json()["error"]["code"] == "not_at_stop"
    assert far_away.json()["error"]["details"]["radius_m"] == 75.0

    unlocked = await client.post(
        f"/api/v1/heritage/stops/{stop_id}/progress",
        json={"lat": 1.2840, "lng": 103.8270, "stopped": True, "stopped_seconds": 10},
        headers=headers,
    )
    assert unlocked.status_code == 200, unlocked.text
    token = unlocked.json()["playback_token"]
    assert unlocked.json()["status"] == "unlocked"
    assert "cannot verify that you are stationary" in unlocked.json()["message"]

    locked_media = await client.get(f"/api/v1/heritage/stops/{stop_id}/media", headers=headers)
    assert locked_media.status_code == 403
    assert locked_media.json()["error"]["code"] == "playback_locked"

    wrong_token = await client.get(
        f"/api/v1/heritage/stops/{stop_id}/media",
        params={"playback_token": "not-the-token"},
        headers=headers,
    )
    assert wrong_token.status_code == 403

    media = await client.get(
        f"/api/v1/heritage/stops/{stop_id}/media",
        params={"playback_token": token},
        headers=headers,
    )
    assert media.status_code == 200, media.text
    audio = media.json()["audio"]
    assert audio[0]["locked"] is False
    assert audio[0]["url"]


async def test_offline_package_excludes_locked_audio(
    client: AsyncClient, db: AsyncSession
) -> None:
    setup = await make_heritage_setup(db)
    response = await client.get(f"/api/v1/heritage/routes/{setup['route'].id}/offline-package")
    assert response.status_code == 200, response.text
    package = response.json()
    assert package["route"]["id"] == str(setup["route"].id)
    assert package["stops"][0]["audio_included"] is False
    assert "stop-gated playback" in package["stops"][0]["audio_note"]
    assert package["stops"][0]["sources"][0]["publisher"] == "Test publisher"
