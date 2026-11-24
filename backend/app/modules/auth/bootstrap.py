"""Safe, one-time creation of the first local administrator."""

from __future__ import annotations

from getpass import getpass
from pathlib import Path
from uuid import uuid4

from alembic.config import Config
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from alembic import command
from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import User
from app.adapters.db.sqlite_url import alembic_url, normalize_sqlite_url
from app.core.config import settings
from app.core.dependencies import auth_signing_key
from app.modules.auth.security import hash_password


class BootstrapAlreadyConfigured(Exception):
    """An administrator already exists; bootstrap must not reset credentials."""


def bootstrap_admin(
    sessions: sessionmaker[Session],
    *,
    username: str,
    display_name: str,
    password: str,
    email: str | None = None,
) -> str:
    username = username.strip()
    display_name = display_name.strip()
    if not username or not display_name:
        raise ValueError("administrator username and display name are required")
    if len(password) < 12:
        raise ValueError("administrator password must contain at least 12 characters")
    with sessions.begin() as session:
        existing_admin = session.scalar(select(User.id).where(User.role == "admin"))
        if existing_admin is not None:
            raise BootstrapAlreadyConfigured
        admin = User(
            id=str(uuid4()),
            username=username,
            display_name=display_name,
            email=email,
            password_hash=hash_password(password),
            role="admin",
            is_active=True,
        )
        session.add(admin)
        session.flush()
        admin_id = admin.id
    return admin_id


def main() -> int:
    """Interactively provision the first administrator without printing credentials."""
    try:
        auth_signing_key(settings)
    except HTTPException:
        print(
            "Auth is unavailable. Configure a strong DOCLENZ_AUTH_SECRET in the local environment."
        )
        return 2

    normalized_url = normalize_sqlite_url(settings.db_url)
    backend_root = Path(__file__).resolve().parents[3]
    alembic_config = Config(str(backend_root / "alembic.ini"))
    alembic_config.set_main_option("sqlalchemy.url", alembic_url(normalized_url))
    command.upgrade(alembic_config, "head")

    username = input("Admin username: ").strip()
    display_name = input("Admin display name: ").strip()
    email = input("Admin email (optional): ").strip() or None
    password = getpass("Admin password (12+ characters): ")
    confirmation = getpass("Confirm admin password: ")
    if password != confirmation:
        print("Passwords do not match.")
        return 2

    engine = make_engine(normalized_url)
    try:
        bootstrap_admin(
            make_session_factory(engine),
            username=username,
            display_name=display_name,
            email=email,
            password=password,
        )
    except BootstrapAlreadyConfigured:
        print("An administrator is already provisioned; bootstrap was not changed.")
        return 2
    except IntegrityError:
        print("Bootstrap was not completed; check the requested account and database state.")
        return 2
    except ValueError as exc:
        print(str(exc))
        return 2
    finally:
        engine.dispose()
    print("Administrator provisioned.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
