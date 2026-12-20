"""Session issuance, refresh-token rotation and cookies."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import Request, Response
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import (
    create_access_token,
    generate_csrf_token,
    generate_refresh_token,
    hash_refresh_token,
)
from app.models.user import RefreshToken, User


def _set_browser_cookies(response: Response, refresh_token: str, csrf_token: str) -> None:
    max_age = settings.refresh_token_ttl_days * 24 * 60 * 60
    response.set_cookie(
        settings.refresh_cookie_name,
        refresh_token,
        max_age=max_age,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
        domain=settings.cookie_domain,
    )
    response.set_cookie(
        settings.csrf_cookie_name,
        csrf_token,
        max_age=max_age,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
        domain=settings.cookie_domain,
    )


def clear_browser_cookies(response: Response) -> None:
    response.delete_cookie(settings.refresh_cookie_name, path="/", domain=settings.cookie_domain)
    response.delete_cookie(settings.csrf_cookie_name, path="/", domain=settings.cookie_domain)


async def issue_session(
    db: AsyncSession,
    user: User,
    *,
    request: Request,
    response: Response,
    client_type: str = "web",
    family_id: uuid.UUID | None = None,
) -> dict:
    access_token, expires_at = create_access_token(user.id, user.role.value)
    raw_refresh = generate_refresh_token()
    refresh_row = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(raw_refresh),
        family_id=family_id or uuid.uuid4(),
        expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_ttl_days),
        user_agent=(request.headers.get("user-agent") or "")[:400] or None,
    )
    db.add(refresh_row)
    await db.flush()
    csrf_token = generate_csrf_token()
    if client_type == "web":
        _set_browser_cookies(response, raw_refresh, csrf_token)
        body_refresh = None
    else:
        body_refresh = raw_refresh
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_at": expires_at.isoformat(),
        "refresh_token": body_refresh,
        "csrf_token": csrf_token if client_type == "web" else None,
        "session_id": str(refresh_row.id),
    }


async def rotate_refresh_token(
    db: AsyncSession,
    raw_token: str,
    *,
    request: Request,
    response: Response,
    client_type: str = "web",
) -> tuple[User, dict]:
    token_hash = hash_refresh_token(raw_token)
    row = (
        await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    ).scalar_one_or_none()
    if row is None:
        raise AppError(401, "invalid_refresh_token", "Session is invalid. Please sign in again.")
    if row.revoked_at is not None:
        # Reuse of a rotated token is suspicious: revoke the entire family.
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == row.family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )
        await db.commit()
        raise AppError(
            401,
            "refresh_token_reused",
            "This session was already rotated. For safety, all sessions in this family have been revoked.",
        )
    if row.expires_at < datetime.now(UTC):
        raise AppError(401, "refresh_token_expired", "Your session has expired. Please sign in again.")
    user = await db.get(User, row.user_id)
    if user is None or user.deleted_at is not None or not user.is_active:
        raise AppError(401, "invalid_refresh_token", "Account is not available")
    session = await issue_session(
        db,
        user,
        request=request,
        response=response,
        client_type=client_type,
        family_id=row.family_id,
    )
    row.revoked_at = datetime.now(UTC)
    row.replaced_by_id = uuid.UUID(session["session_id"])
    await db.flush()
    return user, session


async def revoke_refresh_token(db: AsyncSession, raw_token: str | None) -> None:
    if not raw_token:
        return
    row = (
        await db.execute(select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw_token)))
    ).scalar_one_or_none()
    if row is not None and row.revoked_at is None:
        row.revoked_at = datetime.now(UTC)
        await db.flush()


async def revoke_all_sessions(db: AsyncSession, user_id) -> int:
    result = await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    return result.rowcount or 0
