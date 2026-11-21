from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pytest
from alembic import command
from alembic.config import Config
from app.adapters.db.engine import make_engine
from app.adapters.db.fts import rebuild_fts5
from app.adapters.db.models import Document, DocumentChunk
from app.adapters.db.seed import seed_database
from app.adapters.db.vectors import cosine_similarity
from sqlalchemy import Connection, Engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_CONFIG = PROJECT_ROOT / "backend" / "alembic.ini"


def _migrate(database_url: str, direction: str = "head") -> None:
    config = Config(str(ALEMBIC_CONFIG))
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    if direction == "base":
        command.downgrade(config, "base")
    else:
        command.upgrade(config, direction)


@pytest.fixture
def sqlite_engine(tmp_path: Path) -> Iterator[Engine]:
    db_file = tmp_path / "integration.sqlite3"
    database_url = f"sqlite:///{db_file.as_posix()}"
    _migrate(database_url)
    engine = make_engine(database_url)
    try:
        yield engine
    finally:
        engine.dispose()


def _sessions(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)


def _seed(engine: Engine) -> None:
    seed_database(
        _sessions(engine),
        admin_password_hash="synthetic-admin-hash",
        user_password_hash="synthetic-user-hash",
    )


def _insert_document(connection: Connection, doc_id: str, checksum: str) -> None:
    connection.execute(
        text(
            "INSERT INTO documents (id, profile_id, uploaded_by, title, original_filename, "
            "mime_type, detected_format, size_bytes, sha256, storage_rel_path) "
            "VALUES (:id, 'general-note', 'admin', 'Title', 'note.md', 'text/markdown', "
            "'md', 1, :sha256, :path)"
        ),
        {"id": doc_id, "sha256": checksum, "path": f"objects/{doc_id}.md"},
    )


def _insert_chunk(
    connection: Connection,
    chunk_id: str,
    doc_id: str,
    content: str,
    *,
    embedding: list[float] | None = None,
) -> None:
    connection.execute(
        text(
            "INSERT INTO document_chunks (id, document_id, page_number, chunk_index, content, "
            "char_start, char_end, embedding_vector) "
            "VALUES (:id, :document_id, 1, 0, :content, 0, length(:content), :embedding)"
        ),
        {
            "id": chunk_id,
            "document_id": doc_id,
            "content": content,
            "embedding": np.asarray(embedding, dtype=np.float32).tobytes()
            if embedding is not None
            else None,
        },
    )


def _insert_user(connection: Connection, user_id: str, username: str) -> None:
    connection.execute(
        text(
            "INSERT INTO users (id, username, display_name, password_hash, role, is_active, "
            "preferred_language, preferred_theme) "
            "VALUES (:id, :username, :display_name, 'synthetic', 'user', 1, 'es', 'light')"
        ),
        {"id": user_id, "username": username, "display_name": username},
    )


def test_sqlite_migration_creates_all_tables_and_fts5(sqlite_engine: Engine) -> None:
    with sqlite_engine.connect() as connection:
        table_names = set(
            connection.execute(
                text("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')")
            ).scalars()
        )
        fts_sql = connection.execute(
            text("SELECT sql FROM sqlite_master WHERE name = 'document_chunks_fts'")
        ).scalar_one()

    assert {
        "users",
        "document_profiles",
        "profile_fields",
        "documents",
        "document_pages",
        "document_chunks",
        "document_field_values",
        "eval_runs",
        "eval_case_results",
        "system_settings",
        "document_chunks_fts",
    }.issubset(table_names)
    assert "VIRTUAL TABLE" in fts_sql.upper()
    assert "fts5" in fts_sql.lower()


def test_migration_downgrade_and_upgrade_round_trip(sqlite_engine: Engine) -> None:
    database_url = str(sqlite_engine.url)
    _migrate(database_url, "base")
    _migrate(database_url)

    with sqlite_engine.connect() as connection:
        revision_table = connection.execute(
            text("SELECT name FROM sqlite_master WHERE name = 'alembic_version'")
        ).scalar_one()
        user_table = connection.execute(
            text("SELECT name FROM sqlite_master WHERE name = 'users'")
        ).scalar_one()

    assert revision_table == "alembic_version"
    assert user_table == "users"


def test_fts5_tracks_chunk_insert_update_and_delete(sqlite_engine: Engine) -> None:
    _seed(sqlite_engine)
    with sqlite_engine.begin() as connection:
        _insert_document(connection, "doc-1", "a")
        _insert_chunk(connection, "chunk-1", "doc-1", "original phrase")
        original = connection.execute(
            text(
                "SELECT document_chunk_id FROM document_chunks_fts WHERE document_chunks_fts MATCH 'original'"
            )
        ).scalar_one()
        connection.execute(
            text(
                "UPDATE document_chunks SET content='updated phrase' WHERE id='chunk-1'"
            )
        )
        updated = connection.execute(
            text(
                "SELECT document_chunk_id FROM document_chunks_fts WHERE document_chunks_fts MATCH 'updated'"
            )
        ).scalar_one()
        stale_count = connection.execute(
            text(
                "SELECT count(*) FROM document_chunks_fts WHERE document_chunks_fts MATCH 'original'"
            )
        ).scalar_one()
        connection.execute(text("DELETE FROM document_chunks WHERE id='chunk-1'"))
        remaining = connection.execute(
            text(
                "SELECT count(*) FROM document_chunks_fts WHERE document_chunks_fts MATCH 'updated'"
            )
        ).scalar_one()

    assert original == "chunk-1"
    assert updated == "chunk-1"
    assert stale_count == 0
    assert remaining == 0


def test_fts5_update_rolls_back_with_source_transaction(sqlite_engine: Engine) -> None:
    _seed(sqlite_engine)
    with sqlite_engine.begin() as connection:
        _insert_document(connection, "doc-2", "b")
        _insert_chunk(connection, "chunk-2", "doc-2", "committed phrase")

    with pytest.raises(RuntimeError, match="force rollback"), sqlite_engine.begin() as connection:
        connection.execute(
            text("UPDATE document_chunks SET content='rolled back phrase' WHERE id='chunk-2'")
            )
        raise RuntimeError("force rollback")

    with sqlite_engine.connect() as connection:
        committed = connection.execute(
            text(
                "SELECT document_chunk_id FROM document_chunks_fts WHERE document_chunks_fts MATCH 'committed'"
            )
        ).scalar_one()
        rolled_back = connection.execute(
            text(
                "SELECT count(*) FROM document_chunks_fts WHERE document_chunks_fts MATCH 'rolled'"
            )
        ).scalar_one()

    assert committed == "chunk-2"
    assert rolled_back == 0


def test_fts5_rebuild_restores_index_from_chunk_source(sqlite_engine: Engine) -> None:
    _seed(sqlite_engine)
    with sqlite_engine.begin() as connection:
        _insert_document(connection, "doc-3", "c")
        _insert_chunk(connection, "chunk-3", "doc-3", "recoverable phrase")
        connection.execute(text("DELETE FROM document_chunks_fts"))
        rebuild_fts5(connection)
        restored = connection.execute(
            text(
                "SELECT document_chunk_id FROM document_chunks_fts WHERE document_chunks_fts MATCH 'recoverable'"
            )
        ).scalar_one()

    assert restored == "chunk-3"


def test_vector_storage_round_trips_float32_and_cosine_search(
    sqlite_engine: Engine,
) -> None:
    _seed(sqlite_engine)
    sessions = _sessions(sqlite_engine)
    vector = np.asarray([1.0] + [0.0] * 383, dtype=np.float32)
    with sessions.begin() as session:
        session.add(
            Document(
                id="doc-4",
                profile_id="general-note",
                uploaded_by="admin",
                title="Title",
                original_filename="note.md",
                mime_type="text/markdown",
                detected_format="md",
                size_bytes=1,
                sha256="d",
                storage_rel_path="objects/doc-4.md",
                chunks=[
                    DocumentChunk(
                        id="chunk-4",
                        page_number=1,
                        chunk_index=0,
                        content="vector phrase",
                        char_start=0,
                        char_end=13,
                        embedding_vector=vector,
                    )
                ],
            )
        )
    with sessions() as session:
        stored_vector = session.get(DocumentChunk, "chunk-4").embedding_vector

    assert isinstance(stored_vector, np.ndarray)
    assert stored_vector.shape == (384,)
    assert str(stored_vector.dtype) == "float32"
    assert cosine_similarity(stored_vector, [1.0] + [0.0] * 383) == pytest.approx(1.0)
    assert cosine_similarity(stored_vector, [0.0, 1.0] + [0.0] * 382) == pytest.approx(
        0.0
    )


def test_seed_is_idempotent_for_admin_user_profiles_and_settings(
    sqlite_engine: Engine,
) -> None:
    sessions = _sessions(sqlite_engine)
    seed_database(sessions, "synthetic-admin-hash", "synthetic-user-hash")
    seed_database(sessions, "synthetic-admin-hash", "synthetic-user-hash")

    with sessions() as session:
        assert session.execute(text("SELECT count(*) FROM users")).scalar_one() == 2
        assert (
            session.execute(
                text("SELECT count(*) FROM users WHERE role='admin' AND is_active=1")
            ).scalar_one()
            == 1
        )
        assert (
            session.execute(
                text("SELECT count(*) FROM users WHERE role='user' AND is_active=1")
            ).scalar_one()
            == 1
        )
        assert (
            session.execute(text("SELECT count(*) FROM document_profiles")).scalar_one()
            == 5
        )
        assert (
            session.execute(text("SELECT count(*) FROM system_settings")).scalar_one()
            == 1
        )


def test_sqlite_engine_enables_foreign_keys_and_wal(sqlite_engine: Engine) -> None:
    with sqlite_engine.connect() as connection:
        foreign_keys = connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one()
        journal_mode = connection.exec_driver_sql("PRAGMA journal_mode").scalar_one()

    assert foreign_keys == 1
    assert journal_mode.lower() == "wal"


def test_account_invariants_reject_fifth_account_and_last_admin_removal(
    sqlite_engine: Engine,
) -> None:
    _seed(sqlite_engine)
    with sqlite_engine.begin() as connection:
        _insert_user(connection, "user-2", "user2")
        _insert_user(connection, "user-3", "user3")

    with pytest.raises(IntegrityError, match="four active accounts"), sqlite_engine.begin() as connection:
        _insert_user(connection, "user-4", "user4")

    with pytest.raises(IntegrityError, match="active admin required"), sqlite_engine.begin() as connection:
        connection.execute(text("DELETE FROM users WHERE id='admin'"))
