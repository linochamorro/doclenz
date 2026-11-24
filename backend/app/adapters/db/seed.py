"""Idempotent local demo seed for the first admin, user and base profiles."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.db.models import (
    SystemSettings,
    User,
)
from app.adapters.db.profile_catalog import reconcile_profile_catalog


def seed_database(
    sessions: sessionmaker[Session],
    admin_password_hash: str,
    user_password_hash: str,
) -> None:
    if not admin_password_hash.strip() or not user_password_hash.strip():
        raise ValueError("seed password hashes must be supplied by the caller")

    with sessions.begin() as session:
        dialect_name = session.bind.dialect.name if session.bind else "sqlite"
        insert = pg_insert if dialect_name == "postgresql" else sqlite_insert
        session.execute(
            insert(SystemSettings)
            .values(id="default", storage_path="data/documents", quota_bytes=2 * 1024**3)
            .on_conflict_do_nothing(index_elements=[SystemSettings.id])
        )
        admin_exists = session.scalar(select(User.id).where(User.username == "admin"))
        if admin_exists is None:
            session.execute(
                insert(User)
                .values(
                    id="admin",
                    username="admin",
                    display_name="Administrator",
                    password_hash=admin_password_hash,
                    role="admin",
                    is_active=True,
                    preferred_language="es",
                    preferred_theme="light",
                )
                .on_conflict_do_nothing(index_elements=[User.username])
            )
        user_exists = session.scalar(select(User.id).where(User.username == "user"))
        if user_exists is None:
            session.execute(
                insert(User)
                .values(
                    id="user",
                    username="user",
                    display_name="User",
                    password_hash=user_password_hash,
                    role="user",
                    is_active=True,
                    preferred_language="es",
                    preferred_theme="light",
                )
                .on_conflict_do_nothing(index_elements=[User.username])
            )

        reconcile_profile_catalog(session)
