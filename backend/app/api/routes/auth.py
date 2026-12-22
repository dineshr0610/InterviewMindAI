"""Account endpoints: register, login, current user. Passwords are never returned or logged."""

from __future__ import annotations

import logging
import re

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import (AuthUser, admin_emails, create_access_token, get_current_user, hash_password,
                           verify_dummy, verify_password)
from app.core.config import settings
from app.core.dependencies import get_db_session
from app.core.ratelimit import rate_limit
from app.models.user import User
from app.utils.response import success_response

logger = logging.getLogger("interviewmind.routes.auth")
router = APIRouter(prefix="/api/auth", tags=["Authentication"])

_EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[^@\s]{2,}$")


class RegisterRequest(BaseModel):
    email: str = Field(..., max_length=320)
    password: str = Field(..., min_length=1, max_length=128)
    display_name: str = Field(..., min_length=2, max_length=255)

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip().lower()
        if not _EMAIL.match(v):
            raise ValueError("Enter a valid e-mail address.")
        return v

    @field_validator("display_name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("Enter your name.")
        return v


class LoginRequest(BaseModel):
    email: str = Field(..., max_length=320)
    password: str = Field(..., min_length=1, max_length=128)


def _user_payload(user) -> dict:
    return {"id": str(user.id), "email": user.email, "display_name": user.display_name, "role": user.role}


def _token_payload(user: User) -> dict:
    token, ttl = create_access_token(user.id, user.token_version)
    return {"access_token": token, "token_type": "bearer", "expires_in": ttl, "user": _user_payload(user)}


@router.post("/register", status_code=status.HTTP_201_CREATED, summary="Create an account",
             dependencies=[Depends(rate_limit("register", 5, 600))])
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db_session, scope="function")) -> dict:
    if not settings.AUTH_ALLOW_REGISTRATION:
        raise HTTPException(status_code=403, detail="Registration is disabled on this server.")
    if len(body.password) < settings.AUTH_MIN_PASSWORD_LENGTH:
        raise HTTPException(status_code=422, detail=f"Password must be at least {settings.AUTH_MIN_PASSWORD_LENGTH} characters.")
    if not (any(c.isalpha() for c in body.password) and any(c.isdigit() for c in body.password)):
        raise HTTPException(status_code=422, detail="Password must contain letters and digits.")
    exists = (await db.execute(select(User.id).where(User.email == body.email))).first()
    if exists:
        raise HTTPException(status_code=409, detail="An account with this e-mail already exists.")
    user = User(email=body.email, display_name=body.display_name, password_hash=hash_password(body.password),
                role="admin" if body.email in admin_emails() else "candidate")
    db.add(user)
    try:
        await db.flush()
    except IntegrityError:
        raise HTTPException(status_code=409, detail="An account with this e-mail already exists.")
    logger.info("Account created: id=%s role=%s", user.id, user.role)
    return success_response(_token_payload(user), status_code=status.HTTP_201_CREATED)


@router.post("/login", summary="Sign in", dependencies=[Depends(rate_limit("login", 10, 300))])
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db_session, scope="function")) -> dict:
    email = body.email.strip().lower()
    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None:
        verify_dummy(body.password)
        ok = False
    else:
        ok = verify_password(body.password, user.password_hash)
    if not ok:
        raise HTTPException(status_code=401, detail="Incorrect e-mail or password.")
    return success_response(_token_payload(user))


@router.get("/me", summary="The signed-in user")
async def me(user: AuthUser = Depends(get_current_user)) -> dict:
    return success_response(_user_payload(user))


@router.post("/logout-all", summary="Invalidate every token issued to this account")
async def logout_all(user: AuthUser = Depends(get_current_user),
                     db: AsyncSession = Depends(get_db_session, scope="function")) -> dict:
    row = (await db.execute(select(User).where(User.id == user.id))).scalar_one()
    row.token_version += 1
    return success_response({"revoked": True})
