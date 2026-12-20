"""Settings parsing for optional integrations."""

from __future__ import annotations

import json

from app.core.config import Settings


def _settings() -> Settings:
    # Ignore any deployment .env file; environment variables are set explicitly.
    return Settings(_env_file=None)


def test_empty_oidc_providers_env_is_treated_as_none(monkeypatch) -> None:
    # Docker Compose passes the variable as an empty string when it is unset;
    # this must not abort startup with a JSON decode error.
    monkeypatch.setenv("RS_OIDC_PROVIDERS", "")
    assert _settings().enabled_oidc_providers == {}


def test_oidc_providers_json_is_parsed(monkeypatch) -> None:
    monkeypatch.setenv(
        "RS_OIDC_PROVIDERS",
        json.dumps(
            {
                "acme": {
                    "client_id": "acme-client",
                    "client_secret": "acme-secret",
                    "authorize_url": "https://idp.example/authorize",
                    "token_url": "https://idp.example/token",
                    "userinfo_url": "https://idp.example/userinfo",
                    "redirect_uri": "https://app.example/auth/callback/acme",
                    "display_name": "Acme SSO",
                }
            }
        ),
    )
    providers = _settings().enabled_oidc_providers
    assert list(providers) == ["acme"]
    assert providers["acme"].display_name == "Acme SSO"


def test_google_settings_register_provider_and_derive_redirect(monkeypatch) -> None:
    monkeypatch.setenv("RS_GOOGLE_CLIENT_ID", "client.apps.googleusercontent.com")
    monkeypatch.setenv("RS_GOOGLE_CLIENT_SECRET", "secret")
    monkeypatch.setenv("RS_FRONTEND_BASE_URL", "https://ridescapes.fit/")
    monkeypatch.delenv("RS_GOOGLE_REDIRECT_URI", raising=False)

    google = _settings().enabled_oidc_providers["google"]
    assert google.redirect_uri == "https://ridescapes.fit/auth/callback/google"
    assert google.scopes == "openid email profile"


def test_incomplete_google_settings_do_not_enable_provider(monkeypatch) -> None:
    monkeypatch.setenv("RS_GOOGLE_CLIENT_ID", "client.apps.googleusercontent.com")
    monkeypatch.delenv("RS_GOOGLE_CLIENT_SECRET", raising=False)

    assert "google" not in _settings().enabled_oidc_providers
