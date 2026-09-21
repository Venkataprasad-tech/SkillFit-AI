from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pwdlib import PasswordHash

from app.core.config import settings


# ==========================================================
# PASSWORD HASHING
# ==========================================================

password_hash = PasswordHash.recommended()


def get_password_hash(password: str) -> str:
    """
    Hash a plain-text password using the recommended
    pwdlib password hashing algorithm.
    """
    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """
    Verify a plain-text password against its stored hash.
    """
    return password_hash.verify(
        plain_password,
        hashed_password,
    )


# ==========================================================
# JWT HELPERS
# ==========================================================

def _create_token(
    data: dict[str, Any],
    expires_delta: timedelta,
    token_type: str,
) -> str:
    """
    Create a signed JWT.
    """

    to_encode = data.copy()

    now = datetime.now(timezone.utc)

    expire = now + expires_delta

    to_encode.update(
        {
            "iat": now,
            "exp": expire,
            "type": token_type,
        }
    )

    return jwt.encode(
        to_encode,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_access_token(
    data: dict[str, Any],
) -> str:
    """
    Create an access token.
    """

    return _create_token(
        data=data,
        expires_delta=timedelta(
            minutes=settings.access_token_expire_minutes
        ),
        token_type="access",
    )


def create_refresh_token(
    data: dict[str, Any],
) -> str:
    """
    Create a refresh token.
    """

    return _create_token(
        data=data,
        expires_delta=timedelta(
            days=settings.refresh_token_expire_days
        ),
        token_type="refresh",
    )


# ==========================================================
# JWT DECODE
# ==========================================================

def decode_access_token(
    token: str,
) -> dict[str, Any]:
    """
    Decode and validate an access token.

    Raises jwt.InvalidTokenError when the token is invalid
    or expired.
    """

    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[
            settings.jwt_algorithm
        ],
    )

    if payload.get("type") != "access":
        raise jwt.InvalidTokenError(
            "Invalid token type."
        )

    return payload


def decode_refresh_token(
    token: str,
) -> dict[str, Any]:
    """
    Decode and validate a refresh token.

    Raises jwt.InvalidTokenError when the token is invalid
    or expired.
    """

    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[
            settings.jwt_algorithm
        ],
    )

    if payload.get("type") != "refresh":
        raise jwt.InvalidTokenError(
            "Invalid token type."
        )

    return payload