from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import uuid4

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.adapters.db.models import User
from app.core.config import Settings
from app.core.dependencies import (
    SESSION_COOKIE,
    TOKEN_AUDIENCE,
    TOKEN_ISSUER,
    auth_signing_key,
    current_user,
    database_session,
    enforce_origin,
    request_settings,
    require_cookie_write_origin,
)
from app.modules.auth.schemas import (
    LoginRequest,
    LoginResponse,
    PreferencesUpdate,
    ProfileUpdate,
    UserResponse,
)
from app.modules.auth.security import hash_password, verify_and_update_password

router = APIRouter(prefix="/auth", tags=["auth"])
# `IMP9-T01`: un lote de OCR puede superar los 15 min; la sesión cubre una
# jornada de trabajo y la cookie y el `expires_in` usan la misma constante.
TOKEN_TTL_SECONDS = 8 * 60 * 60
_DUMMY_PASSWORD_HASH = hash_password("timing-only dummy password; never accepted")
ME_PREFERENCES_PATH = "/me" + "/preferences"


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(database_session)],
    settings: Annotated[Settings, Depends(request_settings)],
) -> LoginResponse:
    enforce_origin(request, settings)
    key = auth_signing_key(settings)
    user = session.scalar(select(User).where(User.username == payload.username))
    password_hash = user.password_hash if user is not None else _DUMMY_PASSWORD_HASH
    try:
        valid, updated_hash = verify_and_update_password(payload.password, password_hash)
    except Exception:
        valid, updated_hash = False, None
    if user is None or not user.is_active or not valid:
        raise HTTPException(status_code=401, detail={"code": "INVALID_CREDENTIALS"})
    if updated_hash:
        user.password_hash = updated_hash
        session.commit()
    now = datetime.now(UTC)
    expires_at = now + timedelta(seconds=TOKEN_TTL_SECONDS)
    signed_value = jwt.encode(
        {
            "sub": user.id,
            "jti": str(uuid4()),
            "iat": now,
            "exp": expires_at,
            "iss": TOKEN_ISSUER,
            "aud": TOKEN_AUDIENCE,
            "sv": user.session_version,
        },
        key,
        algorithm="HS256",
    )
    response.set_cookie(
        key=SESSION_COOKIE,
        value=signed_value,
        max_age=TOKEN_TTL_SECONDS,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
        path="/api/v1",
    )
    return LoginResponse(access_token=signed_value, expires_in=TOKEN_TTL_SECONDS)


@router.post("/logout", status_code=204)
def logout(
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(database_session)],
    settings: Annotated[Settings, Depends(request_settings)],
) -> Response:
    require_cookie_write_origin(request, settings)
    authorization = request.headers.get("authorization")
    if authorization is not None:
        scheme, separator, signed_value = authorization.partition(" ")
        signed_value = signed_value if scheme.lower() == "bearer" and separator else ""
    else:
        signed_value = request.cookies.get(SESSION_COOKIE, "")
    try:
        key = auth_signing_key(settings)
        claims = jwt.decode(
            signed_value,
            key,
            algorithms=["HS256"],
            audience=TOKEN_AUDIENCE,
            issuer=TOKEN_ISSUER,
            options={"require": ["sub", "exp", "sv"]},
        )
        subject = claims.get("sub")
        version = claims.get("sv")
        user = session.get(User, subject) if isinstance(subject, str) else None
        if user is not None and user.is_active and user.session_version == version:
            user.session_version += 1
            session.commit()
    except (HTTPException, jwt.InvalidTokenError):
        session.rollback()
    response.delete_cookie(
        key=SESSION_COOKIE,
        path="/api/v1",
        secure=request.url.scheme == "https",
        httponly=True,
        samesite="lax",
    )
    response.status_code = 204
    return response


@router.get("/me", response_model=UserResponse)
def get_me(user: Annotated[User, Depends(current_user)]) -> User:
    return user


@router.patch("/me", response_model=UserResponse, operation_id="update_me")
def update_me(
    payload: ProfileUpdate,
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    settings: Annotated[Settings, Depends(request_settings)],
) -> User:
    require_cookie_write_origin(request, settings)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=422, detail={"code": "EMPTY_UPDATE"})
    new_display_name = updates.get("display_name")
    new_username = updates.get("username")
    new_email = updates.get("email")
    if (
        "display_name" in updates
        and not isinstance(new_display_name, str)
        or "username" in updates
        and not isinstance(new_username, str)
        or "email" in updates
        and new_email is not None
        and not isinstance(new_email, str)
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_PROFILE"})
    if isinstance(new_username, str):
        username_taken = session.scalar(
            select(User.id).where(
                func.lower(User.username) == new_username.lower(),
                User.id != user.id,
            )
        )
        if username_taken is not None:
            raise HTTPException(status_code=409, detail={"code": "USERNAME_TAKEN"})
    if isinstance(new_email, str):
        email_taken = session.scalar(
            select(User.id).where(
                func.lower(User.email) == new_email.lower(),
                User.id != user.id,
            )
        )
        if email_taken is not None:
            raise HTTPException(status_code=409, detail={"code": "EMAIL_TAKEN"})
    if isinstance(new_display_name, str):
        user.display_name = new_display_name
    if isinstance(new_username, str):
        user.username = new_username
    if "email" in updates:
        user.email = new_email if isinstance(new_email, str) else None
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        message = str(exc.orig).lower()
        if "username" in message:
            raise HTTPException(status_code=409, detail={"code": "USERNAME_TAKEN"}) from None
        if "email" in message:
            raise HTTPException(status_code=409, detail={"code": "EMAIL_TAKEN"}) from None
        raise HTTPException(status_code=409, detail={"code": "PROFILE_CONFLICT"}) from None
    session.refresh(user)
    return user


@router.patch(ME_PREFERENCES_PATH, response_model=UserResponse)
def update_preferences(
    payload: PreferencesUpdate,
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    settings: Annotated[Settings, Depends(request_settings)],
) -> User:
    require_cookie_write_origin(request, settings)
    updates = payload.model_dump(exclude_unset=True)
    if any(
        field in updates and updates[field] is None
        for field in ("preferred_language", "preferred_theme")
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_PREFERENCES"})
    if "new_password" in updates:
        current_password = updates.pop("current_password", None)
        new_password = updates.pop("new_password")
        if not isinstance(new_password, str):
            raise HTTPException(status_code=422, detail={"code": "NEW_PASSWORD_REQUIRED"})
        valid, _ = verify_and_update_password(current_password or "", user.password_hash)
        if not valid:
            raise HTTPException(status_code=400, detail={"code": "CURRENT_PASSWORD_INVALID"})
        user.password_hash = hash_password(new_password)
        user.session_version += 1
    elif "current_password" in updates:
        raise HTTPException(status_code=422, detail={"code": "NEW_PASSWORD_REQUIRED"})
    for field in ("preferred_language", "preferred_theme"):
        if field in updates:
            setattr(user, field, updates[field])
    session.commit()
    session.refresh(user)
    return user
