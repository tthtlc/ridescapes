"""Best-effort last-seen activity for authenticated users.

A user is considered "online" for the admin views when an authenticated API
request touched their account within ``ONLINE_WINDOW_MINUTES``. This is not a
websocket presence claim: idle tabs do not count.

The write is throttled per process and isolated in a savepoint so a failed
activity update can never abort the request transaction.
"""

from __future__ import annotations

import time
import uuid
from datetime import UTC, datetime

from sqlalchemy import update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import set_committed_value

from app.core.logging import get_logger
from app.models.user import User

logger = get_logger(__name__)

ONLINE_WINDOW_MINUTES = 5
TOUCH_INTERVAL_SECONDS = 45
_MAX_TRACKED_USERS = 10_000

_last_touch: dict[uuid.UUID, float] = {}


async def touch_last_seen(db: AsyncSession, user: User) -> None:
    """Record an authenticated request for ``user``, at most once per interval."""
    now = time.monotonic()
    previous = _last_touch.get(user.id)
    if previous is not None and now - previous < TOUCH_INTERVAL_SECONDS:
        return

    if len(_last_touch) >= _MAX_TRACKED_USERS:
        _last_touch.clear()
    _last_touch[user.id] = now

    seen_at = datetime.now(UTC)
    try:
        async with db.begin_nested():
            await db.execute(
                update(User)
                .where(User.id == user.id)
                .values(last_seen_at=seen_at, updated_at=User.updated_at)
                .execution_options(synchronize_session=False)
            )
    except SQLAlchemyError as exc:
        _last_touch.pop(user.id, None)
        logger.warning("last_seen_update_failed", user_id=str(user.id), error=str(exc))
        return

    # Keep this request's identity-mapped user consistent without marking it dirty.
    set_committed_value(user, "last_seen_at", seen_at)
