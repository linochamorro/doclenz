from __future__ import annotations

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.adapters.db.models import User
from app.core.config import Settings
from app.core.dependencies import (
    database_session,
    request_settings,
    require_admin,
    require_cookie_write_origin,
)
from app.modules.auth.schemas import UserCreate, UserResponse, UserUpdate
from app.modules.auth.security import hash_password

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserResponse])
def list_users(
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
) -> list[User]:
    """Devuelve activos e inactivos con `is_active`; el tope cuenta solo activos."""

    return list(session.scalars(select(User).order_by(User.username)).all())


@router.post("", response_model=UserResponse, status_code=201)
def create_user(
    payload: UserCreate,
    request: Request,
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> User:
    require_cookie_write_origin(request, app_settings)
    user = User(
        id=str(uuid4()),
        username=payload.username,
        display_name=payload.display_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="user",
        is_active=True,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        message = str(exc.orig).lower()
        if "four active accounts" in message or "maximum three active users" in message:
            raise HTTPException(status_code=409, detail={"code": "USER_LIMIT_REACHED"}) from None
        if "unique" in message or "duplicate" in message:
            raise HTTPException(status_code=409, detail={"code": "USERNAME_TAKEN"}) from None
        raise HTTPException(status_code=409, detail={"code": "USER_CONFLICT"}) from None
    session.refresh(user)
    return user


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: str,
    payload: UserUpdate,
    request: Request,
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> User:
    require_cookie_write_origin(request, app_settings)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND"})
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=422, detail={"code": "EMPTY_UPDATE"})
    if any(
        field in updates and updates[field] is None
        for field in ("display_name", "role", "is_active")
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_USER_UPDATE"})
    for field, value in updates.items():
        setattr(user, field, value)
    if "role" in updates or updates.get("is_active") is False:
        user.session_version += 1
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        message = str(exc.orig).lower()
        if "active admin required" in message:
            raise HTTPException(status_code=409, detail={"code": "ADMIN_REQUIRED"}) from None
        if "single active admin" in message:
            raise HTTPException(status_code=409, detail={"code": "ADMIN_ALREADY_EXISTS"}) from None
        raise HTTPException(status_code=409, detail={"code": "USER_CONFLICT"}) from None
    session.refresh(user)
    return user


@router.delete("/{user_id}", status_code=204)
def delete_user(
    user_id: str,
    request: Request,
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> None:
    require_cookie_write_origin(request, app_settings)
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND"})
    # Preserve uploader attribution and documents; revoking the account is a soft-delete.
    user.is_active = False
    user.session_version += 1
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        message = str(exc.orig).lower()
        if "active admin required" in message:
            raise HTTPException(status_code=409, detail={"code": "ADMIN_REQUIRED"}) from None
        raise HTTPException(status_code=409, detail={"code": "USER_CONFLICT"}) from None
