"""Fixture HTTP aislada para Evals con SQLite real en ``tests/.tmp/``."""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from uuid import uuid4

import pytest
from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import Base, User
from app.core.config import Settings
from app.modules.search.app_factory import create_f03_app
from eval_context import EvalApiContext
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
_TEST_SIGNING_KEY = "synthetic-evals-key-" + "x" * 40


def _create_fts5(engine: Engine) -> None:
    """Índice FTS5 y disparadores, igual que en el directorio de pruebas de búsqueda."""

    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE VIRTUAL TABLE document_chunks_fts USING "
            "fts5(document_chunk_id UNINDEXED, content)"
        )
        connection.exec_driver_sql(
            "CREATE TRIGGER document_chunks_fts_insert AFTER INSERT ON document_chunks "
            "BEGIN INSERT INTO document_chunks_fts(document_chunk_id, content) "
            "VALUES (new.id, new.content); END"
        )


@pytest.fixture
def eval_api() -> Iterator[EvalApiContext]:
    """Crea una BD temporal, monta ``create_f03_app()`` y la elimina al terminar."""

    test_root = PROJECT_ROOT / "tests" / ".tmp" / f"evals-api-{uuid4().hex}"
    engine: Engine | None = None
    try:
        test_root.mkdir(parents=True)
        database_file = test_root / "metadata.sqlite3"
        database_url = f"sqlite:///{database_file.as_posix()}"
        engine = make_engine(database_url)
        Base.metadata.create_all(engine)
        _create_fts5(engine)
        sessions: sessionmaker[Session] = make_session_factory(engine)
        with sessions.begin() as session:
            session.add_all(
                [
                    User(
                        id="admin-evals",
                        username="admin-evals",
                        display_name="Admin Evals",
                        password_hash="not-used-by-request",
                        role="admin",
                        is_active=True,
                        session_version=0,
                    ),
                    User(
                        id="user-evals",
                        username="user-evals",
                        display_name="User Evals",
                        password_hash="not-used-by-request",
                        role="user",
                        is_active=True,
                        session_version=0,
                    ),
                ]
            )

        app = create_f03_app(
            settings_override=Settings(
                _env_file=None,
                db_url=database_url,
                storage_path=str(test_root),
                auth_secret=SecretStr(_TEST_SIGNING_KEY),
            ),
            session_factory=sessions,
        )
        context = EvalApiContext(
            client=TestClient(app),
            sessions=sessions,
            signing_key=_TEST_SIGNING_KEY,
            test_root=test_root,
        )
        with context.client:
            yield context
    finally:
        if engine is not None:
            engine.dispose(close=True)
        if test_root.exists():
            shutil.rmtree(test_root)
        assert not test_root.exists(), "temporary evals fixture directory was not removed"
