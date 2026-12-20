"""Password hashing, JWT sessions, CSRF tokens and signed media URLs."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import settings

_hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=4)
COMMON_PASSWORDS = {
    "password",
    "password1",
    "password123",
    "1234567890",
    "qwertyuiop",
    "letmein123",
    "iloveyou1",
    "adminadmin",
    "ridescapes",
}


class PasswordPolicyError(ValueError):
    pass


def validate_password_strength(password: str) -> None:
    """Reject trivially guessable passwords. Length is the main defence."""
    if len(password) < settings.password_min_length:
        raise PasswordPolicyError(f"Password must be at least {settings.password_min_length} characters")
    if len(password) > 256:
        raise PasswordPolicyError("Password is too long")
    lowered = password.lower()
    if lowered in COMMON_PASSWORDS or lowered.strip() in COMMON_PASSWORDS:
        raise PasswordPolicyError("Password is too common")
    classes = sum(
        [
            any(c.islower() for c in password),
            any(c.isupper() for c in password),
            any(c.isdigit() for c in password),
            any(not c.isalnum() for c in password),
        ]
    )
    if classes < 2:
        raise PasswordPolicyError("Password must combine at least two character types")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def password_needs_rehash(password_hash: str) -> bool:
    try:
        return _hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return True


def create_access_token(
    user_id: uuid.UUID,
    role: str,
    *,
    session_id: uuid.UUID | None = None,
    extra: dict | None = None,
) -> tuple[str, datetime]:
    now = datetime.now(UTC)
    expires = now + timedelta(minutes=settings.access_token_ttl_minutes)
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expires.timestamp()),
        "jti": str(uuid.uuid4()),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
    }
    if session_id:
        payload["sid"] = str(session_id)
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm), expires


def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.jwt_algorithm],
        audience=settings.jwt_audience,
        issuer=settings.jwt_issuer,
        options={"require": ["exp", "iat", "sub", "type"]},
    )


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def csrf_matches(cookie_value: str | None, header_value: str | None) -> bool:
    if not cookie_value or not header_value:
        return False
    return hmac.compare_digest(cookie_value, header_value)


def hash_ip(ip: str | None) -> str | None:
    if not ip:
        return None
    return hmac.new(settings.secret_key.encode(), ip.encode(), hashlib.sha256).hexdigest()[:32]


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def sign_media_url(media_id: str, expires_at: datetime, policy: str) -> str:
    payload = f"{media_id}:{int(expires_at.timestamp())}:{policy}"
    signature = hmac.new(settings.secret_key.encode(), payload.encode(), hashlib.sha256).digest()
    return _b64(signature)


def verify_media_signature(media_id: str, expires_at_ts: int, policy: str, signature: str) -> bool:
    if expires_at_ts < int(datetime.now(UTC).timestamp()):
        return False
    expected = sign_media_url(media_id, datetime.fromtimestamp(expires_at_ts, UTC), policy)
    return hmac.compare_digest(expected, signature)


def media_expiry() -> datetime:
    return datetime.now(UTC) + timedelta(seconds=settings.media_signed_url_ttl_seconds)


def signed_media_url(media_id: uuid.UUID, policy: str = "public") -> str:
    expires = media_expiry()
    sig = sign_media_url(str(media_id), expires, policy)
    return (
        f"{settings.api_v1_prefix}/media/{media_id}/content"
        f"?exp={int(expires.timestamp())}&policy={policy}&sig={sig}"
    )


def playback_token() -> str:
    return secrets.token_urlsafe(40)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
