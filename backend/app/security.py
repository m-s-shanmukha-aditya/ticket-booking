"""Password hashing and access-token helpers."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.domain.errors import InvalidToken


def hash_password(password: str) -> str:
    """Hash a password while enforcing bcrypt's 72-byte UTF-8 limit."""
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValueError("password must not exceed 72 UTF-8 bytes")

    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password and return False for any malformed bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))
    except (AttributeError, TypeError, ValueError, UnicodeError):
        return False


def create_access_token(
    user_id: int,
    secret: str,
    expires_minutes: int = 60,
) -> str:
    """Create an HS256 token containing only the string user id and expiry."""
    payload = {
        "sub": str(user_id),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=expires_minutes),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_access_token(token: str, secret: str) -> int:
    """Decode an HS256 token and reject any invalid or untrusted claims."""
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
        subject = payload["sub"]
        if not isinstance(subject, str):
            raise InvalidToken("access token subject must be a string")
        return int(subject)
    except (jwt.PyJWTError, TypeError, ValueError, OverflowError, UnicodeError) as exc:
        raise InvalidToken("invalid access token") from exc
