"""Application configuration.

All settings can be overridden with ``RS_``-prefixed environment variables
(for example ``RS_DATABASE_URL``) or a .env file.  Defaults are safe for local
development only; production startup refuses known development secrets.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class OIDCProviderConfig(BaseModel):
    """Configuration for a standards-compliant OIDC authorisation-code provider."""

    client_id: str
    client_secret: str
    authorize_url: str
    token_url: str
    userinfo_url: str
    scopes: str = "openid email profile"
    redirect_uri: str
    display_name: str | None = None


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RS_",
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Identity
    app_name: str = "RideScapes API"
    environment: Literal["development", "test", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    public_base_url: str = "http://localhost:8000"
    frontend_base_url: str = "http://localhost:3000"
    secret_key: str = "change-me-development-only-secret-key"
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = "ridescapes"
    jwt_audience: str = "ridescapes-api"
    access_token_ttl_minutes: int = 30
    refresh_token_ttl_days: int = 30
    password_min_length: int = 10

    # Persistence
    database_url: str = "postgresql+asyncpg://ridescapes:ridescapes@localhost:5432/ridescapes"
    sync_database_url: str | None = None
    redis_url: str = "redis://localhost:6379/0"
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_echo: bool = False

    # Browser / CORS / CSRF
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    cookie_secure: bool = False
    cookie_domain: str | None = None
    refresh_cookie_name: str = "rs_refresh"
    csrf_cookie_name: str = "rs_csrf"
    access_cookie_name: str = "rs_access"

    # Rate limiting
    rate_limit_enabled: bool = True
    rate_limit_anonymous_per_minute: int = 120
    rate_limit_authenticated_per_minute: int = 300
    rate_limit_auth_per_minute: int = 10
    rate_limit_write_per_minute: int = 60

    # Media
    media_storage: Literal["local", "s3"] = "local"
    media_dir: str = "./media"
    media_max_image_mb: int = 15
    media_max_audio_mb: int = 40
    media_signed_url_ttl_seconds: int = 900
    s3_bucket: str = ""
    s3_region: str = "ap-southeast-1"
    s3_endpoint_url: str | None = None
    s3_access_key: str = ""
    s3_secret_key: str = ""
    media_skip_scan: bool = True
    clamav_host: str | None = None
    clamav_port: int = 3310

    # Map tiles: no proprietary API is required. Any XYZ raster source can be used.
    map_tile_url: str = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
    map_tile_attribution: str = (
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    )
    map_tile_subdomains: list[str] = Field(default_factory=lambda: ["a", "b", "c"])
    map_max_zoom: int = 19
    map_attribution_note: str = (
        "Basemap data © OpenStreetMap contributors (ODbL). Official path geometry is "
        "separately attributed and is not merged into OpenStreetMap data."
    )

    # Singapore data providers
    data_gov_sg_base_url: str = "https://api-open.data.gov.sg/v1/public/api"
    data_gov_sg_api_key: str | None = None
    onemap_base_url: str = "https://www.onemap.gov.sg/api"
    onemap_token: str | None = None
    onemap_enabled: bool = True
    weather_api_base_url: str = "https://api.data.gov.sg/v1/environment"
    weather_cache_seconds: int = 600
    weather_enabled: bool = True

    # General road-router fallback, used only when the mapped cycling network
    # cannot connect the requested points. The route is labelled as third-party
    # OpenStreetMap routing, never as official cycling-path data.
    fallback_router_enabled: bool = True
    fallback_router_url: str = "https://brouter.de/brouter"
    fallback_router_name: str = "BRouter"
    fallback_router_profile: str = "trekking"
    fallback_router_timeout_seconds: float = 20.0
    fallback_router_max_distance_km: float = 80.0
    fallback_router_attribution: str = (
        "Routing by BRouter (brouter.de); map data © OpenStreetMap contributors (ODbL)"
    )

    # Elevation / DEM
    elevation_provider: Literal["opentopodata", "local", "disabled"] = "opentopodata"
    elevation_base_url: str = "https://api.opentopodata.org/v1"
    elevation_dataset: str = "srtm30m"
    elevation_resolution_m: float = 30.0
    elevation_sample_date: str = "2000-02 (NASA SRTM mission)"
    elevation_cache_seconds: int = 60 * 60 * 24 * 30
    elevation_timeout_seconds: float = 20.0
    dem_path: str | None = None
    dem_version: str = "unset"
    elevation_default_spacing_m: float = 50.0

    # Auth / OIDC
    # Any standards-compliant provider can be configured as JSON (see .env.example).
    # NoDecode keeps the raw string here so an empty env var can be treated as
    # "no providers" instead of failing JSON decoding at settings load.
    oidc_providers: Annotated[dict[str, OIDCProviderConfig], NoDecode] = Field(
        default_factory=dict
    )
    # Google is also exposed as first-class settings so enabling it needs only a
    # client ID and secret from the Google Cloud console. When both are present
    # a "google" OIDC provider is registered automatically.
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str | None = Field(
        default=None,
        description="Defaults to <frontend_base_url>/auth/callback/google; must match Google exactly.",
    )

    # Observability
    log_level: str = "INFO"
    log_json: bool = True
    metrics_enabled: bool = True
    sentry_dsn: str | None = None
    sentry_traces_sample_rate: float = 0.0
    request_id_header: str = "X-Request-ID"

    # Product policy
    demo_mode: bool = True
    location_history_retention_days: int = 30
    default_page_size: int = 25
    max_page_size: int = 100
    heritage_unlock_radius_m: float = 75.0
    heritage_unlock_minutes: int = 45
    sensitive_observation_default_precision_m: int = 500
    observation_public_precision_m: int = 100
    max_ride_hours: int = 12
    cors_allow_credentials: bool = True
    trust_proxy_headers: bool = False

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = value.strip()
            if value.startswith("["):
                return json.loads(value)
            return [part.strip() for part in value.split(",") if part.strip()]
        return value

    @field_validator("oidc_providers", mode="before")
    @classmethod
    def _parse_oidc(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return {}
            return json.loads(value)
        return value

    @model_validator(mode="after")
    def _register_google_provider(self) -> Settings:
        if not self.google_client_id.strip() or not self.google_client_secret.strip():
            return self
        redirect_uri = self.google_redirect_uri or (
            f"{self.frontend_base_url.rstrip('/')}/auth/callback/google"
        )
        self.oidc_providers.setdefault(
            "google",
            OIDCProviderConfig(
                client_id=self.google_client_id.strip(),
                client_secret=self.google_client_secret.strip(),
                authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
                token_url="https://oauth2.googleapis.com/token",
                userinfo_url="https://openidconnect.googleapis.com/v1/userinfo",
                scopes="openid email profile",
                redirect_uri=redirect_uri,
                display_name="Google",
            ),
        )
        return self

    @field_validator("map_tile_subdomains", mode="before")
    @classmethod
    def _split_subdomains(cls, value: Any) -> Any:
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        return value

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def enabled_oidc_providers(self) -> dict[str, OIDCProviderConfig]:
        """Providers that have usable credentials.

        Incomplete entries (for example placeholder env vars) are ignored so a
        half-configured provider never renders a sign-in button that cannot work.
        """
        return {
            key: config
            for key, config in self.oidc_providers.items()
            if config.client_id.strip() and config.client_secret.strip() and config.redirect_uri.strip()
        }

    @property
    def database_url_sync(self) -> str:
        if self.sync_database_url:
            return self.sync_database_url
        return self.database_url.replace("+asyncpg", "+psycopg")

    @property
    def media_path(self) -> Path:
        return Path(self.media_dir).resolve()

    def validate_runtime(self) -> None:
        """Reject unsafe production configurations early and loudly."""
        if self.is_production:
            if self.secret_key.startswith("change-me"):
                raise RuntimeError("RS_SECRET_KEY must be set to a strong random value in production")
            if len(self.secret_key) < 32:
                raise RuntimeError("RS_SECRET_KEY must be at least 32 characters in production")
            if not self.cookie_secure:
                raise RuntimeError("RS_COOKIE_SECURE must be true in production")
            if self.media_skip_scan:
                raise RuntimeError("Media virus scanning cannot be skipped in production")
        if self.refresh_token_ttl_days < 1:
            raise RuntimeError("Refresh token lifetime must be at least one day")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
