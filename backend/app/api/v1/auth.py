"""Registration, password login, refresh rotation and OIDC sign-in."""

from __future__ import annotations

import base64
import hashlib
import secrets
from datetime import UTC, datetime
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import client_ip, get_current_user
from app.core.errors import AppError
from app.core.logging import get_logger
from app.core.redis import cache_delete, cache_get_json, cache_set_json
from app.core.security import (
    csrf_matches,
    hash_ip,
    hash_password,
    password_needs_rehash,
    validate_password_strength,
    verify_password,
)
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import OAuthIdentity, Profile, RiderPreference, User
from app.schemas.auth import (
    LoginRequest,
    OAuthCallbackRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPayload,
)
from app.services.audit import record_audit
from app.services.auth_tokens import (
    clear_browser_cookies,
    issue_session,
    revoke_refresh_token,
    rotate_refresh_token,
)

logger = get_logger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])

# Equalises password-verification work for unknown accounts.
_DUMMY_HASH = hash_password("RideScapes-dummy-password-not-used")


def _pkce_challenge(code_verifier: str) -> str:
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def user_summary(user: User) -> dict:
    return {
        "id": str(user.id),
        "display_name": user.display_name,
        "email": user.email,
        "role": user.role.value,
    }


async def ensure_profile_defaults(db: AsyncSession, user: User) -> None:
    profile = (
        await db.execute(select(Profile).where(Profile.user_id == user.id))
    ).scalar_one_or_none()
    if profile is None:
        db.add(Profile(user_id=user.id, public_profile=False, languages=["en"]))
    prefs = (
        await db.execute(select(RiderPreference).where(RiderPreference.user_id == user.id))
    ).scalar_one_or_none()
    if prefs is None:
        db.add(RiderPreference(user_id=user.id))
    await db.flush()


@router.post("/register", response_model=TokenPayload, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    email = payload.email.strip().lower()
    existing = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if existing is not None:
        raise AppError(409, "email_in_use", "An account with this email already exists")
    try:
        validate_password_strength(payload.password)
    except ValueError as exc:
        raise AppError(422, "weak_password", str(exc)) from exc
    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name.strip(),
        role=UserRole.rider,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    await ensure_profile_defaults(db, user)
    session = await issue_session(
        db, user, request=request, response=response, client_type=payload.client_type
    )
    await record_audit(
        db,
        actor_id=user.id,
        action="auth.register",
        entity_type="user",
        entity_id=user.id,
        after={"email": email, "client_type": payload.client_type},
        request_id=request.headers.get(settings.request_id_header),
        ip_hash=hash_ip(client_ip(request)),
    )
    await db.commit()
    logger.info("user_registered", user_id=str(user.id))
    return {**session, "user": user_summary(user)}


@router.post("/login", response_model=TokenPayload)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    email = payload.email.strip().lower()
    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    password_ok = verify_password(payload.password, user.password_hash if user else _DUMMY_HASH)
    if user is None or not password_ok or user.deleted_at is not None or not user.is_active:
        logger.info("login_failed", reason="invalid_credentials")
        raise AppError(401, "invalid_credentials", "Email or password is incorrect")
    if password_needs_rehash(user.password_hash or ""):
        user.password_hash = hash_password(payload.password)
    user.last_login_at = datetime.now(UTC)
    session = await issue_session(
        db, user, request=request, response=response, client_type=payload.client_type
    )
    await record_audit(
        db,
        actor_id=user.id,
        action="auth.login",
        entity_type="user",
        entity_id=user.id,
        request_id=request.headers.get(settings.request_id_header),
        ip_hash=hash_ip(client_ip(request)),
    )
    await db.commit()
    return {**session, "user": user_summary(user)}


@router.post("/refresh", response_model=TokenPayload)
async def refresh(
    payload: RefreshRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    raw = payload.refresh_token or request.cookies.get(settings.refresh_cookie_name)
    if not raw:
        raise AppError(401, "invalid_refresh_token", "No refresh token supplied")
    if not payload.refresh_token:
        # Cookie-based browsers must prove same-site intent with a CSRF token.
        if not csrf_matches(
            request.cookies.get(settings.csrf_cookie_name),
            request.headers.get("x-csrf-token"),
        ):
            raise AppError(403, "csrf_failed", "CSRF token missing or invalid")
    client_type = "mobile" if payload.refresh_token else "web"
    user, session = await rotate_refresh_token(
        db, raw, request=request, response=response, client_type=client_type
    )
    await db.commit()
    return {**session, "user": user_summary(user)}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: AsyncSession = Depends(get_db),
):
    raw = (payload.refresh_token if payload else None) or request.cookies.get(settings.refresh_cookie_name)
    if not (payload and payload.refresh_token) and request.cookies.get(settings.refresh_cookie_name):
        if not csrf_matches(
            request.cookies.get(settings.csrf_cookie_name),
            request.headers.get("x-csrf-token"),
        ):
            raise AppError(403, "csrf_failed", "CSRF token missing or invalid")
    await revoke_refresh_token(db, raw)
    clear_browser_cookies(response)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
async def logout_all(
    response: Response,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    from app.services.auth_tokens import revoke_all_sessions

    await revoke_all_sessions(db, user.id)
    clear_browser_cookies(response)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/oidc/providers")
async def list_oidc_providers():
    return {
        "providers": [
            {
                "id": key,
                "display_name": config.display_name or key.title(),
                "authorize_url": config.authorize_url,
            }
            for key, config in settings.enabled_oidc_providers.items()
        ],
        "note": "OIDC providers are configurable; no proprietary identity service is required.",
    }


@router.get("/oidc/{provider}/authorize")
async def oidc_authorize(provider: str):
    config = settings.enabled_oidc_providers.get(provider)
    if config is None:
        raise AppError(404, "oidc_provider_unknown", "OIDC provider is not configured")
    state = secrets.token_urlsafe(32)
    code_verifier = secrets.token_urlsafe(64)
    await cache_set_json(
        f"oidc:state:{state}",
        {"provider": provider, "code_verifier": code_verifier},
        600,
    )
    params = {
        "client_id": config.client_id,
        "response_type": "code",
        "redirect_uri": config.redirect_uri,
        "scope": config.scopes,
        "state": state,
        "code_challenge": _pkce_challenge(code_verifier),
        "code_challenge_method": "S256",
    }
    return {"authorization_url": f"{config.authorize_url}?{urlencode(params)}", "state": state}


@router.post("/oidc/{provider}/callback", response_model=TokenPayload)
async def oidc_callback(
    provider: str,
    payload: OAuthCallbackRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    config = settings.enabled_oidc_providers.get(provider)
    if config is None:
        raise AppError(404, "oidc_provider_unknown", "OIDC provider is not configured")
    state_data = await cache_get_json(f"oidc:state:{payload.state}")
    if not state_data or state_data.get("provider") != provider:
        raise AppError(400, "oidc_state_invalid", "Sign-in state is invalid or expired")
    await cache_delete(f"oidc:state:{payload.state}")
    token_fields = {
        "grant_type": "authorization_code",
        "code": payload.code,
        "redirect_uri": config.redirect_uri,
        "client_id": config.client_id,
        "client_secret": config.client_secret,
    }
    if state_data.get("code_verifier"):
        token_fields["code_verifier"] = state_data["code_verifier"]
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            token_response = await client.post(
                config.token_url,
                data=token_fields,
                headers={"Accept": "application/json"},
            )
            token_response.raise_for_status()
            tokens = token_response.json()
            userinfo_response = await client.get(
                config.userinfo_url,
                headers={"Authorization": f"Bearer {tokens['access_token']}"},
            )
            userinfo_response.raise_for_status()
            info = userinfo_response.json()
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        logger.warning("oidc_exchange_failed", error=str(exc), provider=provider)
        raise AppError(502, "oidc_exchange_failed", "The identity provider could not complete sign-in") from exc
    subject = str(info.get("sub") or "")
    email = (info.get("email") or "").strip().lower()
    if not subject or not email:
        raise AppError(502, "oidc_profile_incomplete", "The identity provider did not return an email")
    identity = (
        await db.execute(
            select(OAuthIdentity).where(
                OAuthIdentity.provider == provider, OAuthIdentity.subject == subject
            )
        )
    ).scalar_one_or_none()
    email_verified = bool(info.get("email_verified"))
    if identity is not None:
        user = await db.get(User, identity.user_id)
    else:
        user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
        if user is not None and not email_verified:
            # Attaching an identity to an existing password account is only safe
            # when the provider vouches for the address; otherwise anyone able to
            # claim that email at the provider could take over the account.
            logger.warning("oidc_link_unverified_email", provider=provider)
            raise AppError(
                409,
                "oidc_email_unverified",
                "This email address is not verified by the identity provider. Sign in with your password instead.",
            )
        if user is None:
            user = User(
                email=email,
                password_hash=None,
                display_name=(info.get("name") or email.split("@")[0])[:80],
                role=UserRole.rider,
                is_active=True,
                email_verified_at=datetime.now(UTC) if email_verified else None,
            )
            db.add(user)
            await db.flush()
            await ensure_profile_defaults(db, user)
        db.add(
            OAuthIdentity(
                user_id=user.id,
                provider=provider,
                subject=subject,
                email=email,
                email_verified=email_verified,
            )
        )
    if user is None or not user.is_active or user.deleted_at is not None:
        raise AppError(403, "account_disabled", "This account is not available")
    user.last_login_at = datetime.now(UTC)
    session = await issue_session(
        db, user, request=request, response=response, client_type=payload.client_type
    )
    await record_audit(
        db,
        actor_id=user.id,
        action="auth.oidc_login",
        entity_type="user",
        entity_id=user.id,
        after={"provider": provider},
        request_id=request.headers.get(settings.request_id_header),
        ip_hash=hash_ip(client_ip(request)),
    )
    await db.commit()
    return {**session, "user": user_summary(user)}
