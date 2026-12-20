"""Request correlation, access logging, security headers and metrics."""

from __future__ import annotations

import time
import uuid

from prometheus_client import Counter, Histogram
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import settings
from app.core.logging import get_logger, request_id_ctx, user_id_ctx

logger = get_logger("ridescapes.access")

REQUEST_COUNT = Counter(
    "ridescapes_http_requests_total",
    "HTTP requests",
    ["method", "route", "status"],
)
REQUEST_LATENCY = Histogram(
    "ridescapes_http_request_duration_seconds",
    "HTTP request latency",
    ["method", "route"],
)


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        incoming = request.headers.get(settings.request_id_header)
        request_id = incoming if incoming and len(incoming) <= 64 else str(uuid.uuid4())
        token = request_id_ctx.set(request_id)
        start = time.perf_counter()
        route = "unmatched"
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            route = request.scope.get("route").path if request.scope.get("route") else "unmatched"
            response.headers[settings.request_id_header] = request_id
            return response
        except Exception:
            route = request.scope.get("route").path if request.scope.get("route") else "unmatched"
            raise
        finally:
            duration = time.perf_counter() - start
            REQUEST_COUNT.labels(method=request.method, route=route, status=str(status)).inc()
            REQUEST_LATENCY.labels(method=request.method, route=route).observe(duration)
            # Deliberately log path without query string: query strings may contain locations.
            logger.info(
                "http_request",
                method=request.method,
                path=request.url.path,
                route=route,
                status=status,
                duration_ms=round(duration * 1000, 2),
            )
            request_id_ctx.reset(token)
            user_id_ctx.set(None)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Permissions-Policy", "geolocation=(self), camera=(self), microphone=()"
        )
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
            response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        if settings.is_production:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response
