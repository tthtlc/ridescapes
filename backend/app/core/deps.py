"""Authentication and authorisation dependencies."""

from __future__ import annotations

import uuid

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.logging import user_id_ctx
from app.core.presence import touch_last_seen
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import User

bearer = HTTPBearer(auto_error=False, description="RideScapes access token")

ROLE_LABELS = {
    UserRole.rider: "rider",
    UserRole.ride_leader: "ride leader",
    UserRole.content_editor: "content editor",
    UserRole.moderator: "moderator",
    UserRole.admin: "administrator",
}


async def _user_from_token(token: str, db: AsyncSession) -> User:
    try:
        payload = decode_access_token(token)
    except Exception as exc:
        raise AppError(401, "invalid_token", "Your session has expired. Please sign in again.") from exc
    if payload.get("type") != "access":
        raise AppError(401, "invalid_token", "Invalid access token")
    try:
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, KeyError) as exc:
        raise AppError(401, "invalid_token", "Invalid access token") from exc
    user = await db.get(User, user_id)
    if user is None or user.deleted_at is not None:
        raise AppError(401, "invalid_token", "Account not found")
    if not user.is_active:
        raise AppError(403, "account_disabled", "This account is disabled")
    user_id_ctx.set(str(user.id))
    await touch_last_seen(db, user)
    return user


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(401, "not_authenticated", "Sign in is required")
    return await _user_from_token(credentials.credentials, db)


async def optional_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    token = credentials.credentials if credentials else None
    if not token:
        return None
    try:
        return await _user_from_token(token, db)
    except AppError:
        return None


def require_roles(*roles: UserRole):
    """Require one of the listed roles; administrators always pass."""

    async def _checker(user: User = Depends(get_current_user)) -> User:
        if user.role == UserRole.admin or user.role in roles:
            return user
        raise AppError(403, "forbidden", "You do not have permission to perform this action")

    return _checker


async def get_editor(user: User = Depends(get_current_user)) -> User:
    if user.role not in {UserRole.content_editor, UserRole.moderator, UserRole.admin}:
        raise AppError(403, "forbidden", "Content editor role required")
    return user


async def get_moderator(user: User = Depends(get_current_user)) -> User:
    if user.role not in {UserRole.moderator, UserRole.admin}:
        raise AppError(403, "forbidden", "Moderator role required")
    return user


async def get_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.admin:
        raise AppError(403, "forbidden", "Administrator role required")
    return user


async def get_leader_or_staff(user: User = Depends(get_current_user)) -> User:
    if user.role not in {UserRole.ride_leader, UserRole.moderator, UserRole.admin}:
        raise AppError(403, "forbidden", "Ride leader role required")
    return user


async def is_blocked(db: AsyncSession, user_a: uuid.UUID, user_b: uuid.UUID) -> bool:
    from app.models.user import UserBlock

    stmt = select(UserBlock.id).where(
        ((UserBlock.blocker_id == user_a) & (UserBlock.blocked_id == user_b))
        | ((UserBlock.blocker_id == user_b) & (UserBlock.blocked_id == user_a))
    )
    return (await db.execute(stmt.limit(1))).scalar_one_or_none() is not None


def client_ip(request: Request) -> str | None:
    from app.core.config import settings

    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None
