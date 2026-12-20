"""Password, token and signed-media primitives."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.core.errors import AppError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    sign_media_url,
    validate_password_strength,
    verify_media_signature,
    verify_password,
)
from app.services.content_policy import assert_public_copy_allowed, find_unsupported_claims


def test_password_hash_roundtrip_and_rehash_detection() -> None:
    hashed = hash_password("RideSafe!2026")
    assert hashed.startswith("$argon2")
    assert verify_password("RideSafe!2026", hashed)
    assert not verify_password("wrong-password", hashed)
    assert not verify_password("RideSafe!2026", None)


def test_password_policy_rejects_short_and_common_passwords() -> None:
    with pytest.raises(ValueError):
        validate_password_strength("short")
    with pytest.raises(ValueError):
        validate_password_strength("password123")
    with pytest.raises(ValueError):
        validate_password_strength("alllowercase")
    validate_password_strength("RideSafe!2026")


def test_access_token_contains_identity_and_role() -> None:
    user_id = uuid.uuid4()
    token, expires = create_access_token(user_id, "rider")
    payload = decode_access_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["role"] == "rider"
    assert payload["type"] == "access"
    assert expires > datetime.now(UTC)


def test_media_signature_is_bound_to_policy_and_expiry() -> None:
    media_id = str(uuid.uuid4())
    expiry = datetime.now(UTC) + timedelta(minutes=5)
    signature = sign_media_url(media_id, expiry, "stop_unlocked")
    assert verify_media_signature(media_id, int(expiry.timestamp()), "stop_unlocked", signature)
    assert not verify_media_signature(media_id, int(expiry.timestamp()), "public", signature)
    assert not verify_media_signature(media_id, int((expiry - timedelta(hours=1)).timestamp()), "stop_unlocked", signature)


def test_public_copy_guard_flags_unsubstantiated_assurances() -> None:
    assert find_unsupported_claims("A safe route for everyone.")
    assert find_unsupported_claims("The path is fully accessible.")
    assert find_unsupported_claims("The route is well lit at night.")
    assert find_unsupported_claims("Lighting coverage is 100%.")
    with pytest.raises(AppError) as exc:
        assert_public_copy_allowed("This is a child-safe loop.", field="summary")
    assert exc.value.code == "unsupported_safety_claim"
    assert exc.value.status_code == 422


def test_public_copy_guard_accepts_evidence_based_lighting_wording() -> None:
    assert_public_copy_allowed(
        "The route has 18% mapped-lamp proximity coverage. This does not establish illumination.",
        field="description",
    )
