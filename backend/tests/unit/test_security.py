import json
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.domain.errors import InvalidToken
from app.security import create_access_token, decode_access_token, hash_password, verify_password


SECRET = "test-secret"
FUTURE_EXPIRATION = datetime(2099, 1, 1, tzinfo=timezone.utc)


def _encode(payload, *, secret=SECRET, algorithm="HS256"):
    return jwt.encode(payload, secret, algorithm=algorithm)


def _tamper_payload(token):
    header, _, signature = token.split(".")
    tampered_payload = jwt.utils.base64url_encode(
        json.dumps({"sub": "999", "exp": FUTURE_EXPIRATION.timestamp()}).encode()
    )
    return f"{header}.{tampered_payload.decode()}.{signature}"


def _tamper_signature(token):
    header, payload, signature = token.split(".")
    replacement = "A" if signature[-1] != "A" else "B"
    return f"{header}.{payload}.{signature[:-1]}{replacement}"


def test_hash_password_returns_a_hash_not_the_plain_password():
    password = "correct horse battery staple"

    password_hash = hash_password(password)

    assert password_hash != password


def test_hash_password_salts_the_same_password_differently():
    password = "correct horse battery staple"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash


def test_verify_password_returns_true_for_the_correct_password():
    password = "correct horse battery staple"

    assert verify_password(password, hash_password(password)) is True


@pytest.mark.parametrize(
    "wrong_password",
    [
        "incorrect horse battery staple",
        "Correct horse battery staple",
        "correct horse battery staple ",
    ],
)
def test_verify_password_returns_false_for_a_wrong_password(wrong_password):
    assert verify_password(wrong_password, hash_password("correct horse battery staple")) is False


@pytest.mark.parametrize("password_hash", ["", "not-a-bcrypt-hash"])
def test_verify_password_returns_false_for_malformed_or_empty_hash(password_hash):
    assert verify_password("password", password_hash) is False


def test_hash_password_accepts_a_password_of_exactly_72_bytes():
    password_hash = hash_password("a" * 72)

    assert verify_password("a" * 72, password_hash) is True


def test_hash_password_rejects_a_password_of_73_bytes():
    with pytest.raises(ValueError):
        hash_password("a" * 73)


def test_hash_password_counts_multibyte_characters_by_bytes_at_the_boundary():
    password_hash = hash_password("é" * 36)

    assert verify_password("é" * 36, password_hash) is True


def test_hash_password_rejects_a_multibyte_password_over_72_bytes():
    with pytest.raises(ValueError):
        hash_password("é" * 37)


def test_create_access_token_decodes_to_the_original_user_id():
    token = create_access_token(user_id=42, secret=SECRET, expires_minutes=60)

    assert decode_access_token(token, SECRET) == 42


VALID_TOKEN = _encode({"sub": "42", "exp": FUTURE_EXPIRATION})


@pytest.mark.parametrize(
    "token",
    [
        pytest.param(create_access_token(42, "wrong-secret", 60), id="wrong-secret"),
        pytest.param(create_access_token(42, SECRET, -1), id="expired"),
        pytest.param(_tamper_payload(VALID_TOKEN), id="tampered-payload"),
        pytest.param(_tamper_signature(VALID_TOKEN), id="tampered-signature"),
        pytest.param("not-a-jwt", id="garbage"),
        pytest.param("", id="empty"),
        pytest.param(_encode({"exp": FUTURE_EXPIRATION}), id="missing-sub"),
        pytest.param(_encode({"sub": "not-an-integer", "exp": FUTURE_EXPIRATION}), id="non-integer-sub"),
        pytest.param(_encode({"sub": "42", "exp": FUTURE_EXPIRATION}, secret="", algorithm="none"), id="unsigned"),
    ],
)
def test_decode_access_token_rejects_invalid_tokens(token):
    with pytest.raises(InvalidToken):
        decode_access_token(token, SECRET)


def test_decode_access_token_rejects_a_token_signed_with_hs512():
    token = _encode({"sub": "42", "exp": FUTURE_EXPIRATION}, algorithm="HS512")

    with pytest.raises(InvalidToken):
        decode_access_token(token, SECRET)
