"""Redis access with a graceful in-process fallback for development.

Redis is required for production rate limiting and shared caches. When it is
unavailable locally, the API remains usable but logs a warning and uses a
bounded in-memory cache.
"""

from __future__ import annotations

import json
import time
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)
_redis: Redis | None = None
_redis_checked = False
_memory: dict[str, tuple[float, str]] = {}
_MEMORY_MAX = 5000


async def get_redis() -> Redis | None:
    global _redis, _redis_checked
    if _redis_checked:
        return _redis
    _redis_checked = True
    try:
        client = Redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=1.0,
            socket_timeout=2.0,
        )
        await client.ping()
        _redis = client
    except (RedisError, OSError) as exc:
        logger.warning("redis_unavailable", error=str(exc))
        _redis = None
    return _redis


async def close_redis() -> None:
    global _redis, _redis_checked
    if _redis is not None:
        await _redis.aclose()
    _redis = None
    _redis_checked = False


def _memory_get(key: str) -> str | None:
    item = _memory.get(key)
    if not item:
        return None
    expires, value = item
    if expires < time.monotonic():
        _memory.pop(key, None)
        return None
    return value


def _memory_set(key: str, value: str, ttl: int) -> None:
    if len(_memory) > _MEMORY_MAX:
        now = time.monotonic()
        expired = [k for k, (exp, _) in _memory.items() if exp < now]
        for k in expired:
            _memory.pop(k, None)
        if len(_memory) > _MEMORY_MAX:
            _memory.clear()
    _memory[key] = (time.monotonic() + ttl, value)


async def cache_get_json(key: str) -> Any | None:
    redis = await get_redis()
    if redis is not None:
        try:
            raw = await redis.get(key)
            return json.loads(raw) if raw else None
        except (RedisError, json.JSONDecodeError):
            return None
    raw = _memory_get(key)
    return json.loads(raw) if raw else None


async def cache_set_json(key: str, value: Any, ttl_seconds: int) -> None:
    raw = json.dumps(value, default=str)
    redis = await get_redis()
    if redis is not None:
        try:
            await redis.set(key, raw, ex=ttl_seconds)
            return
        except RedisError:
            pass
    _memory_set(key, raw, ttl_seconds)


async def cache_delete(key: str) -> None:
    redis = await get_redis()
    if redis is not None:
        try:
            await redis.delete(key)
        except RedisError:
            pass
    _memory.pop(key, None)


async def cache_incr(key: str, ttl_seconds: int) -> int:
    """Increment a counter, returning the new count.

    Uses Redis' atomic INCR when available; the in-memory fallback is per
    process and exists only so local development does not fail outright.
    """
    redis = await get_redis()
    if redis is not None:
        try:
            count = await redis.incr(key)
            if count == 1:
                await redis.expire(key, ttl_seconds)
            return int(count)
        except RedisError:
            pass
    current = int(_memory_get(key) or "0") + 1
    _memory_set(key, str(current), ttl_seconds)
    return current
