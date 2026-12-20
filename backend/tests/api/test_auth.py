"""Authentication, refresh rotation, browser CSRF and OIDC behaviour."""

from __future__ import annotations

from collections.abc import Iterator
from urllib.parse import parse_qs, urlparse

import pytest
import respx
from httpx import AsyncClient, Response

from app.core.config import OIDCProviderConfig, settings

REGISTER = {
    "email": "new.rider@example.com",
    "password": "RideSafe!2026",
    "display_name": "New Rider",
    "client_type": "mobile",
}

GOOGLE_PROVIDER = OIDCProviderConfig(
    client_id="test-client.apps.googleusercontent.com",
    client_secret="test-client-secret",
    authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
    token_url="https://oauth2.googleapis.com/token",
    userinfo_url="https://openidconnect.googleapis.com/v1/userinfo",
    scopes="openid email profile",
    redirect_uri="http://testserver/auth/callback/google",
    display_name="Google",
)


@pytest.fixture
def google_provider(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(settings, "oidc_providers", {"google": GOOGLE_PROVIDER})
    yield


def _oauth_responses(userinfo: dict) -> tuple[respx.Route, respx.Route]:
    token_route = respx.post("https://oauth2.googleapis.com/token").mock(
        return_value=Response(200, json={"access_token": "provider-token", "token_type": "Bearer"})
    )
    userinfo_route = respx.get("https://openidconnect.googleapis.com/v1/userinfo").mock(
        return_value=Response(200, json=userinfo)
    )
    return token_route, userinfo_route


async def test_register_login_and_me(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/register", json=REGISTER)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["email"] == REGISTER["email"]
    assert body["user"]["role"] == "rider"

    me = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == REGISTER["email"]

    duplicate = await client.post("/api/v1/auth/register", json=REGISTER)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "email_in_use"


async def test_register_rejects_weak_password(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={**REGISTER, "email": "weak@example.com", "password": "short"},
    )
    assert response.status_code == 422


async def test_login_rejects_wrong_password(client: AsyncClient) -> None:
    await client.post("/api/v1/auth/register", json=REGISTER)
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": REGISTER["email"], "password": "WrongPassword!1", "client_type": "mobile"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


async def test_refresh_rotation_and_reuse_detection(client: AsyncClient) -> None:
    registered = await client.post("/api/v1/auth/register", json=REGISTER)
    first_refresh = registered.json()["refresh_token"]

    rotated = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first_refresh, "client_type": "mobile"},
    )
    assert rotated.status_code == 200, rotated.text
    second_refresh = rotated.json()["refresh_token"]
    assert second_refresh != first_refresh

    reused = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first_refresh, "client_type": "mobile"},
    )
    assert reused.status_code == 401
    assert reused.json()["error"]["code"] == "refresh_token_reused"

    # Reuse revokes the whole family, including the most recent token.
    after_reuse = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": second_refresh, "client_type": "mobile"},
    )
    assert after_reuse.status_code == 401


async def test_logout_revokes_refresh_token(client: AsyncClient) -> None:
    registered = await client.post("/api/v1/auth/register", json=REGISTER)
    refresh_token = registered.json()["refresh_token"]
    logout = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refresh_token, "client_type": "mobile"},
    )
    assert logout.status_code == 204
    refused = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token, "client_type": "mobile"},
    )
    assert refused.status_code == 401


async def test_browser_refresh_requires_csrf_token(client: AsyncClient) -> None:
    registered = await client.post("/api/v1/auth/register", json={**REGISTER, "client_type": "web"})
    assert registered.status_code == 201
    csrf = registered.json()["csrf_token"]
    assert registered.json()["refresh_token"] is None
    assert client.cookies.get("rs_refresh")

    refused = await client.post("/api/v1/auth/refresh", json={"client_type": "web"})
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "csrf_failed"

    rotated = await client.post(
        "/api/v1/auth/refresh",
        json={"client_type": "web"},
        headers={"X-CSRF-Token": csrf},
    )
    assert rotated.status_code == 200, rotated.text
    assert rotated.json()["access_token"]


async def test_oidc_providers_are_hidden_until_configured(client: AsyncClient) -> None:
    response = await client.get("/api/v1/auth/oidc/providers")
    assert response.status_code == 200
    assert response.json()["providers"] == []

    unknown = await client.get("/api/v1/auth/oidc/google/authorize")
    assert unknown.status_code == 404
    assert unknown.json()["error"]["code"] == "oidc_provider_unknown"


async def test_oidc_authorize_builds_google_redirect_with_pkce(
    client: AsyncClient, google_provider: None
) -> None:
    providers = await client.get("/api/v1/auth/oidc/providers")
    assert providers.status_code == 200
    listed = providers.json()["providers"]
    assert [provider["id"] for provider in listed] == ["google"]
    assert listed[0]["display_name"] == "Google"

    response = await client.get("/api/v1/auth/oidc/google/authorize")
    assert response.status_code == 200
    body = response.json()
    parsed = urlparse(body["authorization_url"])
    params = parse_qs(parsed.query)
    assert parsed.netloc == "accounts.google.com"
    assert params["client_id"] == [GOOGLE_PROVIDER.client_id]
    assert params["redirect_uri"] == [GOOGLE_PROVIDER.redirect_uri]
    assert params["scope"] == ["openid email profile"]
    assert params["state"] == [body["state"]]
    assert params["code_challenge_method"] == ["S256"]
    assert params["code_challenge"][0]


@respx.mock
async def test_oidc_callback_provisions_and_reuses_google_account(
    client: AsyncClient, google_provider: None
) -> None:
    userinfo = {
        "sub": "google-subject-1",
        "email": "Google.Rider@Example.com",
        "email_verified": True,
        "name": "Google Rider",
    }
    token_route, _ = _oauth_responses(userinfo)

    first_state = (await client.get("/api/v1/auth/oidc/google/authorize")).json()["state"]
    first = await client.post(
        "/api/v1/auth/oidc/google/callback",
        json={"code": "auth-code-1", "state": first_state, "client_type": "web"},
    )
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["user"]["email"] == "google.rider@example.com"
    assert body["user"]["display_name"] == "Google Rider"
    assert body["refresh_token"] is None
    assert client.cookies.get("rs_refresh")
    # PKCE verifier generated at authorize time is sent during exchange.
    assert b"code_verifier=" in token_route.calls.last.request.content

    # The authorization code/state pair is single use.
    replay = await client.post(
        "/api/v1/auth/oidc/google/callback",
        json={"code": "auth-code-1", "state": first_state, "client_type": "web"},
    )
    assert replay.status_code == 400
    assert replay.json()["error"]["code"] == "oidc_state_invalid"

    # A later sign-in with the same provider subject reuses the account.
    second_state = (await client.get("/api/v1/auth/oidc/google/authorize")).json()["state"]
    second = await client.post(
        "/api/v1/auth/oidc/google/callback",
        json={"code": "auth-code-2", "state": second_state, "client_type": "web"},
    )
    assert second.status_code == 200, second.text
    assert second.json()["user"]["id"] == body["user"]["id"]


@respx.mock
async def test_oidc_refuses_to_link_unverified_email(
    client: AsyncClient, google_provider: None
) -> None:
    registered = await client.post("/api/v1/auth/register", json=REGISTER)
    assert registered.status_code == 201

    _oauth_responses(
        {
            "sub": "google-subject-existing",
            "email": REGISTER["email"],
            "email_verified": False,
            "name": "Impostor",
        }
    )
    state = (await client.get("/api/v1/auth/oidc/google/authorize")).json()["state"]
    response = await client.post(
        "/api/v1/auth/oidc/google/callback",
        json={"code": "auth-code", "state": state, "client_type": "web"},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "oidc_email_unverified"
