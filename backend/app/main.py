"""RideScapes FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime

import sentry_sdk
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import text

from app import __version__
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging, get_logger
from app.core.middleware import RequestContextMiddleware, SecurityHeadersMiddleware
from app.core.rate_limit import rate_limit_middleware
from app.core.redis import close_redis, get_redis
from app.db.session import engine

logger = get_logger(__name__)

DESCRIPTION = """
RideScapes is a shared Singapore cycling platform for heritage storytelling, nature
observation, photo rides and social ride matching.

**Data honesty:** official mapped geometry, verified connectors, user observations
and product estimates are returned as distinct evidence categories. RideScapes
does not label routes "safe", "fully accessible" or "well lit" without dated,
independently verified evidence. Mapped lamp proximity is not lighting coverage.

**Privacy:** public discovery uses approximate areas. Precise home/work locations,
live locations and sensitive wildlife locations are never published. Consent is
recorded separately from profile data.

**Safety:** navigation is designed for review before departure and minimal glanceable
use during a ride. The API does not provide turn-by-turn guidance intended for use
while moving. Audio stories unlock only after an explicit, server-recorded stop.
"""

TAGS_METADATA = [
    {"name": "Authentication", "description": "Registration, login, refresh rotation and OIDC."},
    {"name": "Profile and privacy", "description": "Profile, preferences, consents, exports and deletion."},
    {"name": "Cycling network", "description": "Official mapped cycling geometry, provenance and connectors."},
    {"name": "Map", "description": "Tile-provider abstraction, layer catalogue, viewport features and geocoding."},
    {"name": "Routes", "description": "Route previews, curated routes, exports and route cards."},
    {"name": "Elevation and terrain", "description": "DEM sampling, profiles, contours, hillshade and uncertainty."},
    {"name": "Heritage", "description": "Sourced stories, stop-gated audio and offline packages."},
    {"name": "Nature observation", "description": "Observation rides, prompts, conservation guidance and moderated logs."},
    {"name": "Photo rides", "description": "Viewpoints, private itineraries, sun conditions and publishing."},
    {"name": "Social rides", "description": "Hosted rides, approvals, private messaging, location sharing and matching."},
    {"name": "Reports and moderation", "description": "Path reports, moderation queue, actions and appeals."},
    {"name": "Administration", "description": "Roles, data sources, imports and audit logs."},
    {"name": "Media", "description": "EXIF-stripped uploads, scanning hooks and signed media URLs."},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    settings.validate_runtime()
    if settings.sentry_dsn:
        sentry_sdk.init(
            dsn=settings.sentry_dsn,
            traces_sample_rate=settings.sentry_traces_sample_rate,
            environment=settings.environment,
            send_default_pii=False,
        )
    logger.info(
        "application_startup",
        version=__version__,
        environment=settings.environment,
        demo_mode=settings.demo_mode,
    )
    yield
    await close_redis()
    await engine.dispose()
    logger.info("application_shutdown")


app = FastAPI(
    title="RideScapes API",
    version=__version__,
    description=DESCRIPTION,
    openapi_tags=TAGS_METADATA,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    contact={"name": "RideScapes platform", "url": "https://example.invalid/ridescapes"},
    license_info={"name": "Code: MIT; datasets retain their own licences"},
)

register_error_handlers(app)

# Middleware is applied in reverse registration order: CORS ends up outermost.
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestContextMiddleware)
app.middleware("http")(rate_limit_middleware)
app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=5)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "X-Playback-Token", "X-Request-ID"],
    expose_headers=[
        "X-Request-ID",
        "X-RateLimit-Limit",
        "X-RateLimit-Remaining",
        "X-Route-Version-Id",
        "X-Evidence-Summary",
        "X-Elevation-Source",
        "X-Elevation-Dataset",
        "X-Elevation-Resolution-M",
        "X-Elevation-Confidence",
        "X-Elevation-Bbox",
        "X-Elevation-Note",
        "Content-Disposition",
    ],
    max_age=600,
)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/healthz", tags=["Health"], include_in_schema=False)
async def healthz():
    return {"status": "ok", "version": __version__, "time": datetime.now(UTC).isoformat()}


@app.get("/readyz", tags=["Health"], include_in_schema=False)
async def readyz():
    checks: dict[str, str] = {}
    status = 200
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            version = (await conn.execute(text("SELECT PostGIS_Version()"))).scalar_one()
            checks["database"] = f"ok; {version}"
    except Exception as exc:
        checks["database"] = f"unavailable: {type(exc).__name__}"
        status = 503
    redis = await get_redis()
    if redis is None:
        checks["redis"] = "unavailable (rate limiting falls back to per-process memory)"
        if settings.is_production:
            status = 503
    else:
        try:
            await redis.ping()
            checks["redis"] = "ok"
        except Exception:
            checks["redis"] = "ping failed"
            if settings.is_production:
                status = 503
    body = {
        "status": "ok" if status == 200 else "degraded",
        "version": __version__,
        "checks": checks,
        "time": datetime.now(UTC).isoformat(),
    }
    return JSONResponse(content=body, status_code=status)


@app.get("/metrics", tags=["Health"], include_in_schema=False)
async def metrics():
    if not settings.metrics_enabled:
        return Response(status_code=404)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/v1/health", tags=["Health"])
async def api_health():
    checks: dict[str, str] = {}
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            checks["database"] = "ok"
    except Exception:
        checks["database"] = "unavailable"
    redis = await get_redis()
    checks["redis"] = "ok" if redis is not None else "unavailable"
    checks["media_storage"] = settings.media_storage
    checks["elevation_provider"] = settings.elevation_provider
    checks["weather_preview"] = "enabled" if settings.weather_enabled else "disabled"
    return {
        "status": "ok" if checks["database"] == "ok" else "degraded",
        "version": __version__,
        "environment": settings.environment,
        "checks": checks,
        "time": datetime.now(UTC).isoformat(),
    }


@app.get("/", include_in_schema=False)
async def root():
    return {
        "name": "RideScapes API",
        "version": __version__,
        "docs": "/docs",
        "openapi": "/openapi.json",
        "health": "/api/v1/health",
        "principles": [
            "Mapped geometry is not a safety claim.",
            "Mapped-lamp proximity is not lighting coverage.",
            "Public locations are approximate unless explicit consent says otherwise.",
            "No screen use while riding.",
        ],
    }
