from __future__ import annotations

import shutil
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.orm import sessionmaker

from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import Base, DocumentProfile, SystemSettings, User
from app.core.config import Settings

PROJECT_ROOT = Path(__file__).resolve().parents[3]
_TEST_SIGNING_KEY = "synthetic-f02-key-" + "x" * 40


@dataclass
class F02ApiContext:
    client: TestClient
    sessions: sessionmaker
    storage_root: Path
    folder_root: Path
    signing_key: str

    def auth(self, user_id: str) -> dict[str, str]:
        now = datetime.now(UTC)
        token = jwt.encode(
            {
                "sub": user_id,
                "jti": str(uuid4()),
                "iat": now,
                "exp": now + timedelta(minutes=10),
                "iss": "doclenz.local",
                "aud": "doclenz.api",
                "sv": 0,
            },
            self.signing_key,
            algorithm="HS256",
        )
        return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def f02_api() -> Iterator[F02ApiContext]:
    test_root = PROJECT_ROOT / "tests" / ".tmp" / f"settings-api-{uuid4().hex}"
    test_root.mkdir(parents=True)
    storage_root = test_root / "documents"
    folder_root = test_root / "scan"
    folder_root.mkdir()
    database_file = test_root / "metadata.sqlite3"
    database_url = f"sqlite:///{database_file.as_posix()}"
    engine = make_engine(database_url)
    Base.metadata.create_all(engine)
    if engine.dialect.name == "sqlite":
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
            connection.exec_driver_sql(
                "CREATE TRIGGER document_chunks_fts_update AFTER UPDATE OF content "
                "ON document_chunks BEGIN DELETE FROM document_chunks_fts "
                "WHERE document_chunk_id=old.id; INSERT INTO document_chunks_fts "
                "(document_chunk_id, content) VALUES (new.id, new.content); END"
            )
            connection.exec_driver_sql(
                "CREATE TRIGGER document_chunks_fts_delete AFTER DELETE ON document_chunks "
                "BEGIN DELETE FROM document_chunks_fts "
                "WHERE document_chunk_id=old.id; END"
            )
    sessions = make_session_factory(engine)
    with sessions.begin() as session:
        session.add_all(
            [
                DocumentProfile(
                    id="invoice",
                    slug="invoice",
                    name_es="Factura",
                    name_en="Invoice",
                    is_system_default=True,
                ),
                User(
                    id="admin-test",
                    username="admin-test",
                    display_name="Admin Test",
                    password_hash="not-used-by-request",
                    role="admin",
                    is_active=True,
                    session_version=0,
                ),
                User(
                    id="user-test",
                    username="user-test",
                    display_name="User Test",
                    password_hash="not-used-by-request",
                    role="user",
                    is_active=True,
                    session_version=0,
                ),
                SystemSettings(
                    id="default",
                    storage_path=str(storage_root),
                    quota_bytes=2048 * 1024**2,
                    llm_enabled=False,
                    llm_provider="disabled",
                    semantic_enabled=True,
                ),
            ]
        )

    from app.modules.ingestion.app_factory import create_f02_app

    app = create_f02_app(
        settings_override=Settings(
            _env_file=None,
            db_url=database_url,
            storage_path=str(storage_root),
            auth_secret=SecretStr(_TEST_SIGNING_KEY),
        ),
        session_factory=sessions,
    )
    from app.modules.ingestion.path_policy import FolderPathPolicy

    app.state.import_folder_policy = FolderPathPolicy(
        allowed_roots=(test_root.resolve(strict=True),)
    )
    context = F02ApiContext(
        client=TestClient(app),
        sessions=sessions,
        storage_root=storage_root,
        folder_root=folder_root,
        signing_key=_TEST_SIGNING_KEY,
    )
    try:
        with context.client:
            yield context
    finally:
        engine.dispose(close=True)
        shutil.rmtree(test_root)
        assert not test_root.exists(), "temporary API fixture directory was not removed"
