"""Authentication: password hashing (scrypt), JWT access tokens, current-user and admin dependencies.

* Passwords are stored only as salted scrypt hashes and compared in constant time.
* Access tokens are HS256 JWTs with ``exp``, ``iat``, ``sub`` (user id) and ``ver`` (user's token_version).
  Changing ``token_version`` revokes all earlier tokens. The user is re-loaded on every request, so a deleted
  user or an old token version is rejected immediately.
* Responses never reveal whether an e-mail exists (login) and never include secrets.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import os
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import jwt
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import get_db_session

logger = logging.getLogger("interviewmind.auth")

ALGORITHM = "HS256"
_SCRYPT_N, _SCRYPT_R, _SCRYPT_P = 2 ** 14, 8, 1
_SECRET_FILE = Path(__file__).resolve().parents[2] / "data" / ".auth_secret"
_secret_cache: Optional[str] = None


# --------------------------------------------------------------------------- passwords
def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P, dklen=32)
    b64 = lambda b: base64.b64encode(b).decode("ascii")  # noqa: E731
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${b64(salt)}${b64(digest)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, r, p, salt_b64, hash_b64 = stored.split("$")
        if scheme != "scrypt":
            return False
        expected = base64.b64decode(hash_b64)
        digest = hashlib.scrypt(password.encode("utf-8"), salt=base64.b64decode(salt_b64), n=int(n), r=int(r),
                                p=int(p), dklen=len(expected))
        return hmac.compare_digest(digest, expected)
    except Exception:
        return False


_DUMMY_HASH = hash_password("timing-equaliser-not-a-real-password")


def verify_dummy(password: str) -> None:
    """Spend the same time as a real check when the account does not exist (no user enumeration by timing)."""
    verify_password(password, _DUMMY_HASH)


# --------------------------------------------------------------------------- tokens
def _secret() -> str:
    global _secret_cache
    if _secret_cache:
        return _secret_cache
    configured = (settings.AUTH_JWT_SECRET or "").strip()
    if configured:
        if len(configured) < 32:
            raise RuntimeError("AUTH_JWT_SECRET must be at least 32 characters.")
        _secret_cache = configured
        return configured
    try:
        if _SECRET_FILE.exists():
            value = _SECRET_FILE.read_text(encoding="utf-8").strip()
            if len(value) >= 32:
                _secret_cache = value
                return value
        _SECRET_FILE.parent.mkdir(parents=True, exist_ok=True)
        value = secrets.token_urlsafe(48)
        _SECRET_FILE.write_text(value, encoding="utf-8")
        try:
            os.chmod(_SECRET_FILE, 0o600)
        except OSError:  # pragma: no cover - Windows
            pass
        logger.warning("AUTH_JWT_SECRET is not set: generated a local secret in data/.auth_secret. "
                       "Set AUTH_JWT_SECRET for deployments.")
        _secret_cache = value
        return value
    except OSError:
        logger.error("Cannot persist an auth secret; using an ephemeral one (tokens reset on restart).")
        _secret_cache = secrets.token_urlsafe(48)
        return _secret_cache


def create_access_token(user_id: uuid.UUID, token_version: int, *, ttl_minutes: Optional[int] = None) -> tuple[str, int]:
    ttl = ttl_minutes if ttl_minutes is not None else settings.AUTH_TOKEN_TTL_MINUTES
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "ver": token_version, "iat": now, "exp": now + timedelta(minutes=ttl)}
    return jwt.encode(payload, _secret(), algorithm=ALGORITHM), ttl * 60


def decode_token(token: str) -> dict:
    return jwt.decode(token, _secret(), algorithms=[ALGORITHM], options={"require": ["exp", "sub", "iat"]})


# --------------------------------------------------------------------------- dependencies
@dataclass(frozen=True)
class AuthUser:
    id: Optional[uuid.UUID]
    email: str
    display_name: str
    role: str

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_guest(self) -> bool:
        return self.role == "guest"


GUEST = AuthUser(id=None, email="", display_name="Guest", role="guest")


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail,
                         headers={"WWW-Authenticate": "Bearer"})


async def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: AsyncSession = Depends(get_db_session),
) -> AuthUser:
    from app.models.user import User

    if not authorization or not authorization.lower().startswith("bearer "):
        if not settings.AUTH_REQUIRED:
            return GUEST
        raise _unauthorized("Authentication required.")
    token = authorization[7:].strip()
    try:
        claims = decode_token(token)
        user_id = uuid.UUID(claims["sub"])
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Your session has expired. Please sign in again.")
    except (jwt.PyJWTError, ValueError, KeyError):
        raise _unauthorized("Invalid authentication token.")
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if user is None or int(claims.get("ver", -1)) != user.token_version:
        raise _unauthorized("Invalid authentication token.")
    return AuthUser(id=user.id, email=user.email, display_name=user.display_name, role=user.role)


async def get_admin_user(user: AuthUser = Depends(get_current_user)) -> AuthUser:
    if not user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access required.")
    return user


def admin_emails() -> set[str]:
    return {e.strip().lower() for e in (settings.AUTH_ADMIN_EMAILS or "").split(",") if e.strip()}
