"""Request-scoped database and authorization dependencies."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated, cast

import jwt
from fastapi import Depends, HTTPException, Request
from pydantic import SecretStr
from sqlalchemy.orm import Session

from app.adapters.db.models import User
from app.core.config import Settings

TOKEN_ISSUER = "doclenz.local"
TOKEN_AUDIENCE = "doclenz.api"
SESSION_COOKIE = "doclenz_session"


def request_settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


def database_session(request: Request) -> Iterator[Session]:
    session_factory = request.app.state.session_factory
    if session_factory is None:
        raise HTTPException(status_code=503, detail={"code": "DATABASE_UNAVAILABLE"})
    with session_factory() as session:
        yield session


def auth_signing_key(settings: Settings) -> str:
    secret: SecretStr | None = settings.auth_secret
    if secret is None:
        raise HTTPException(status_code=503, detail={"code": "AUTH_UNAVAILABLE"})
    value = secret.get_secret_value()
    if len(value.encode("utf-8")) < 32:
        raise HTTPException(status_code=503, detail={"code": "AUTH_UNAVAILABLE"})
    return value


def _unauthorized() -> HTTPException:
    return HTTPException(status_code=401, detail={"code": "UNAUTHENTICATED"})


def current_user(
    request: Request,
    session: Annotated[Session, Depends(database_session)],
    settings: Annotated[Settings, Depends(request_settings)],
) -> User:
    key = auth_signing_key(settings)
    authorization = request.headers.get("authorization")
    if authorization is not None:
        scheme, separator, bearer_value = authorization.partition(" ")
        if scheme.lower() != "bearer" or not separator or not bearer_value:
            raise _unauthorized()
    else:
        bearer_value = request.cookies.get(SESSION_COOKIE, "")
        if not bearer_value:
            raise _unauthorized()
    try:
        claims = jwt.decode(
            bearer_value,
            key,
            algorithms=["HS256"],
            audience=TOKEN_AUDIENCE,
            issuer=TOKEN_ISSUER,
            options={"require": ["sub", "jti", "iat", "exp", "iss", "aud", "sv"]},
        )
        subject = claims.get("sub")
        session_version = claims.get("sv")
        if not isinstance(subject, str) or not isinstance(session_version, int):
            raise _unauthorized()
    except jwt.InvalidTokenError as exc:
        raise _unauthorized() from exc
    user = session.get(User, subject)
    if user is None or not user.is_active or user.session_version != session_version:
        raise _unauthorized()
    return user


def require_admin(user: Annotated[User, Depends(current_user)]) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN"})
    return user


def enforce_origin(request: Request, settings: Settings, *, required: bool = False) -> None:
    origin = request.headers.get("origin")
    if (required and origin not in settings.cors_allowed_origins) or (
        origin is not None and origin not in settings.cors_allowed_origins
    ):
        raise HTTPException(status_code=403, detail={"code": "ORIGIN_NOT_ALLOWED"})


def require_cookie_write_origin(request: Request, settings: Settings) -> None:
    if (
        request.method in {"POST", "PUT", "PATCH", "DELETE"}
        and request.cookies.get(SESSION_COOKIE)
        and request.headers.get("authorization") is None
    ):
        enforce_origin(request, settings, required=True)
