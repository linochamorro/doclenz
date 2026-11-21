from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pytest
from alembic import command
from alembic.config import Config
from app.adapters.db.models import Document, DocumentChunk, User
from app.adapters.db.seed import seed_database
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.environ.get("DOCLENZ_DB_URL")
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_CONFIG = PROJECT_ROOT / "backend" / "alembic.ini"

pytestmark = pytest.mark.skipif(
    not DATABASE_URL or not DATABASE_URL.startswith("postgresql"),
    reason="requires the PostgreSQL + pgvector CI service",
)


def test_postgres_migrations_pgvector_fts_and_seed() -> None:
    assert DATABASE_URL is not None
    config = Config(str(ALEMBIC_CONFIG))
    config.set_main_option("sqlalchemy.url", DATABASE_URL.replace("%", "%%"))
    command.upgrade(config, "head")
    engine = create_engine(DATABASE_URL)
    try:
        sessions = sessionmaker(bind=engine, expire_on_commit=False)
        seed_database(sessions, "synthetic-admin-hash", "synthetic-user-hash")
        seed_database(sessions, "synthetic-admin-hash", "synthetic-user-hash")
        vector = np.asarray([1.0] + [0.0] * 383, dtype=np.float32)
        with sessions.begin() as session:
            session.add(
                Document(
                    id="ci-vector-doc",
                    profile_id="general-note",
                    uploaded_by="admin",
                    title="CI vector",
                    original_filename="ci.md",
                    mime_type="text/markdown",
                    detected_format="md",
                    size_bytes=1,
                    sha256="ci-vector",
                    storage_rel_path="objects/ci-vector.md",
                    chunks=[
                        DocumentChunk(
                            id="ci-vector-chunk",
                            page_number=1,
                            chunk_index=0,
                            content="verifiable postgres phrase",
                            char_start=0,
                            char_end=27,
                            embedding_vector=vector,
                        )
                    ],
                )
            )
        with sessions() as session:
            chunk = session.get(DocumentChunk, "ci-vector-chunk")
            stored_vector = chunk.embedding_vector
            search_vector = chunk.search_vector
        with pytest.raises(IntegrityError, match="four active accounts maximum"), sessions.begin() as session:
            session.add_all(
                [
                    User(
                        id=f"ci-extra-{number}",
                        username=f"ci-extra-{number}",
                        display_name="CI extra",
                        password_hash="synthetic",
                        role="user",
                    )
                    for number in range(1, 4)
                ]
            )
        with pytest.raises(IntegrityError, match="active admin required"), sessions.begin() as session:
            session.delete(session.get(User, "admin"))
        with engine.connect() as connection:
            vector_extension = connection.execute(
                text("SELECT extname FROM pg_extension WHERE extname='vector'")
            ).scalar_one()
            vector_type = connection.execute(
                text(
                    "SELECT data_type FROM information_schema.columns WHERE table_name='document_chunks' AND column_name='embedding_vector'"
                )
            ).scalar_one()
            fts_index = connection.execute(
                text(
                    "SELECT indexname FROM pg_indexes WHERE tablename='document_chunks' AND indexname='ix_document_chunks_search_vector_gin'"
                )
            ).scalar_one()
            user_count = connection.execute(
                text("SELECT count(*) FROM users")
            ).scalar_one()
            profile_count = connection.execute(
                text("SELECT count(*) FROM document_profiles")
            ).scalar_one()
    finally:
        engine.dispose()

    assert vector_extension == "vector"
    assert vector_type == "USER-DEFINED"
    assert fts_index == "ix_document_chunks_search_vector_gin"
    assert user_count == 2
    assert profile_count == 5
    assert isinstance(stored_vector, np.ndarray)
    assert stored_vector.dtype == np.float32
    assert stored_vector.shape == (384,)
    assert search_vector is not None and "verifi" in search_vector
