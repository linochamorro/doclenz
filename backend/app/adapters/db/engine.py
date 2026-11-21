"""Database engine and session configuration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


def make_engine(database_url: str | None = None, **options: Any) -> Engine:
    url = database_url or settings.db_url
    connect_args: dict[str, Any] = {}
    if url.startswith("sqlite:"):
        parsed_url = make_url(url)
        database_name = parsed_url.database
        if database_name and database_name != ":memory:":
            database_path = Path(database_name)
            if not database_path.is_absolute():
                database_path = Path(__file__).resolve().parents[4] / database_path
            database_path.parent.mkdir(parents=True, exist_ok=True)
            url = parsed_url.set(database=database_path.as_posix()).render_as_string(
                hide_password=False
            )
        connect_args["check_same_thread"] = False
    engine = create_engine(url, connect_args=connect_args, **options)

    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def _sqlite_pragmas(dbapi_connection: Any, _: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

        @event.listens_for(engine, "begin")
        def _begin_immediate(connection: Any) -> None:
            connection.exec_driver_sql("BEGIN IMMEDIATE")

    return engine


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)
