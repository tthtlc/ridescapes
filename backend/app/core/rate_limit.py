"""Abuse protection middleware with per-identity fixed-window counters."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.errors import error_body
from app.core.logging import get_logger
from app.core.redis import cache_incr
from app.core.security import decode_access_token

logger = get_logger(__name__)

EXEMPT_PATHS = {
    "/healthz",
    "/readyz",
    "/metrics",
    "/openapi.json",
    "/docs",
    "/redoc",
}


def _identity(request: Request) -> tuple[str, bool]:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        try:
            payload = decode_access_token(auth.split(" ", 1)[1])
            return f"user:{payload['sub']}", True
        except Exception:
            pass
    forwarded = request.headers.get("x-forwarded-for") if settings.trust_proxy_headers else None
    ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")
    return f"ip:{ip}", False


async def rate_limit_middleware(request: Request, call_next):
    if not settings.rate_limit_enabled or request.url.path in EXEMPT_PATHS:
        return await call_next(request)

    identity, authenticated = _identity(request)
    is_auth_path = request.url.path.startswith(f"{settings.api_v1_prefix}/auth/")
    if is_auth_path:
        limit = settings.rate_limit_auth_per_minute
        scope = "auth"
    elif authenticated:
        limit = settings.rate_limit_authenticated_per_minute
        scope = "user"
    else:
        limit = settings.rate_limit_anonymous_per_minute
        scope = "anon"

    minute = int(datetime.now(UTC).timestamp() // 60)
    key = f"rl:{scope}:{minute}:{identity}"
    try:
        count = await cache_incr(key, 70)
    except Exception:  # fail open: availability over strictness for a cache outage
        logger.warning("rate_limit_unavailable")
        return await call_next(request)

    remaining = max(0, limit - count)
    if count > limit:
        retry_after = 60 - int(datetime.now(UTC).timestamp() % 60)
        logger.info("rate_limited", scope=scope, limit=limit)
        response = JSONResponse(
            status_code=429,
            content=error_body("rate_limited", "Too many requests. Please try again shortly."),
            headers={"Retry-After": str(max(1, retry_after))},
        )
    else:
        response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(limit)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    return response
