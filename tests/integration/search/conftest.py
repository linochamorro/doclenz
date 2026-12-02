"""Fixture HTTP aislada para búsqueda híbrida con SQLite + FTS5 + vectores."""

from __future__ import annotations

import hashlib
import re
import shutil
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import httpx
import jwt
import numpy as np
import pytest
from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import (
    Base,
    Document,
    DocumentChunk,
    DocumentProfile,
    Receipt,
    SystemSettings,
    User,
)
from app.adapters.embeddings import FastEmbedAdapter, NullEmbeddingAdapter
from app.core.config import Settings
from app.ports import EmbeddingPort
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parents[3]
_TEST_SIGNING_KEY = "synthetic-f03-key-" + "x" * 40

_SEED_CHUNKS = [
    (
        "doc-a",
        "invoice",
        date(2026, 1, 10),
        "Factura Suiza Labs",
        1,
        0,
        "La factura de Suiza Labs corresponde al mes de enero.",
    ),
    (
        "doc-a",
        "invoice",
        date(2026, 1, 10),
        "Factura Suiza Labs",
        1,
        1,
        "Suiza Labs facturo los servicios de consultoria.",
    ),
    (
        "doc-b",
        "invoice",
        date(2026, 2, 20),
        "Factura de oficina",
        2,
        1,
        "Pago de alquiler de la oficina central.",
    ),
    (
        "doc-c",
        "contract",
        date(2026, 1, 10),
        "Contrato Suiza Labs",
        1,
        0,
        "Acuerdo legal con Suiza Labs firmado en enero.",
    ),
    (
        "doc-d",
        "invoice",
        date(2026, 3, 5),
        "Recibo de servicios",
        1,
        0,
        "Recibo de servicios basicos del local.",
    ),
    (
        "doc-e",
        "note",
        date(2026, 1, 10),
        "Nota interna",
        3,
        2,
        "Nota interna sobre el proyecto Suiza Labs.",
    ),
    (
        "doc-e",
        "note",
        date(2026, 1, 10),
        "Nota interna",
        3,
        3,
        "El equipo reviso la documentacion de Suiza Labs.",
    ),
]


class DeterministicEmbeddingAdapter:
    """Embeddings sintéticos de 384 dimensiones, estables entre corridas."""

    def __init__(self, dimensions: int = 384) -> None:
        self.dimensions = dimensions

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            vector = np.zeros(self.dimensions, dtype=np.float32)
            for token in re.findall(r"\w+", text.casefold()):
                slot = int(hashlib.sha256(token.encode("utf-8")).hexdigest()[:8], 16)
                vector[slot % self.dimensions] += 1.0
            norm = float(np.linalg.norm(vector))
            if norm:
                vector /= norm
            vectors.append([float(value) for value in vector])
        return vectors

    def available(self) -> bool:
        return True

    @property
    def dimension(self) -> int:
        return self.dimensions


@dataclass
class F03ApiContext:
    client: TestClient
    sessions: sessionmaker
    signing_key: str
    test_root: Path

    def auth(self, user_id: str = "admin-test") -> dict[str, str]:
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

    def set_semantic_enabled(self, value: bool) -> None:
        with self.sessions.begin() as session:
            settings_row = session.get(SystemSettings, "default")
            assert settings_row is not None
            settings_row.semantic_enabled = value

    def set_llm(
        self,
        *,
        enabled: bool,
        provider: str,
        transport: httpx.BaseTransport | None = None,
        api_key: str | None = None,
    ) -> None:
        with self.sessions.begin() as session:
            settings_row = session.get(SystemSettings, "default")
            assert settings_row is not None
            settings_row.llm_enabled = enabled
            settings_row.llm_provider = provider
        self.client.app.state.llm_transport = transport
        self.client.app.state.llm_api_key = api_key


def _create_fts5(engine: object) -> None:
    from sqlalchemy.engine import Engine

    assert isinstance(engine, Engine)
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
            "BEGIN DELETE FROM document_chunks_fts WHERE document_chunk_id=old.id; END"
        )


def _seed(session: Session, embedding_adapter: EmbeddingPort) -> None:
    session.add_all(
        [
            DocumentProfile(
                id="invoice",
                slug="invoice",
                name_es="Factura",
                name_en="Invoice",
                is_system_default=True,
            ),
            DocumentProfile(
                id="contract",
                slug="contract",
                name_es="Contrato",
                name_en="Contract",
                is_system_default=True,
            ),
            DocumentProfile(
                id="note",
                slug="note",
                name_es="Nota",
                name_en="Note",
                is_system_default=True,
            ),
            DocumentProfile(
                id="factura",
                slug="factura",
                name_es="Factura",
                name_en="Invoice",
                is_system_default=True,
            ),
            DocumentProfile(
                id="boleta",
                slug="boleta",
                name_es="Boleta",
                name_en="Receipt",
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
                storage_path="data/documents",
                quota_bytes=2048 * 1024**2,
                llm_enabled=False,
                llm_provider="disabled",
                semantic_enabled=True,
            ),
        ]
    )
    session.flush()
    vectors = embedding_adapter.embed([row[6] for row in _SEED_CHUNKS])
    documents: dict[str, Document] = {}
    for document_id, profile_id, when, title, *_ in _SEED_CHUNKS:
        if document_id in documents:
            continue
        documents[document_id] = Document(
            id=document_id,
            profile_id=profile_id,
            uploaded_by="admin-test",
            title=title,
            original_filename=f"{document_id}.txt",
            mime_type="text/plain",
            detected_format="txt",
            size_bytes=128,
            sha256="synthetic" * 8,
            storage_rel_path=f"documents/{document_id}.txt",
            document_date=when,
            ocr_status="ready",
            ocr_engine="PyMuPDF/UTF-8",
            page_count=3,
        )
    session.add_all(documents.values())
    session.flush()
    # M11/C-02: solo los documentos con `Receipt` confirmado son citables.
    for document_id, profile_id, when, title, *_ in _SEED_CHUNKS:
        if document_id in session.scalars(
            select(Receipt.document_id).where(Receipt.document_id == document_id)
        ).all():
            continue
        session.add(
            Receipt(
                id=f"receipt-{document_id}",
                document_id=document_id,
                receipt_type="factura" if profile_id != "note" else "boleta",
                issue_date=when,
                issuer_name=title,
            )
        )
    session.flush()
    for (document_id, _, _, _, page, chunk, content), vector in zip(
        _SEED_CHUNKS, vectors, strict=True
    ):
        session.add(
            DocumentChunk(
                id=f"{document_id}-chunk-{page}-{chunk}",
                document_id=document_id,
                page_number=page,
                chunk_index=chunk,
                content=content,
                char_start=0,
                char_end=len(content),
                embedding_vector=list(vector) if len(vector) == 384 else None,
            )
        )


def _build_context(embedding_adapter: EmbeddingPort) -> Iterator[F03ApiContext]:
    from app.modules.search.app_factory import create_f03_app

    test_root = PROJECT_ROOT / "tests" / ".tmp" / f"search-api-{uuid4().hex}"
    engine = None
    try:
        test_root.mkdir(parents=True)
        database_file = test_root / "metadata.sqlite3"
        database_url = f"sqlite:///{database_file.as_posix()}"
        engine = make_engine(database_url)
        Base.metadata.create_all(engine)
        _create_fts5(engine)
        sessions = make_session_factory(engine)
        with sessions.begin() as session:
            _seed(session, embedding_adapter)

        app = create_f03_app(
            settings_override=Settings(
                _env_file=None,
                db_url=database_url,
                storage_path=str(test_root),
                auth_secret=SecretStr(_TEST_SIGNING_KEY),
            ),
            session_factory=sessions,
            embedding_adapter=embedding_adapter,
        )
        # IMP6/CA-03: la edición y la ingesta comparten el mismo adaptador de
        # embeddings que la búsqueda para que el resumen quede vectorizado.
        app.state.ingestion_embedding_adapter = embedding_adapter
        context = F03ApiContext(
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
        assert not test_root.exists(), "temporary search fixture directory was not removed"


@pytest.fixture
def f03_api() -> Iterator[F03ApiContext]:
    yield from _build_context(DeterministicEmbeddingAdapter())


@pytest.fixture
def f03_api_lexical() -> Iterator[F03ApiContext]:
    yield from _build_context(NullEmbeddingAdapter())


@pytest.fixture
def f03_api_real_embeddings() -> Iterator[F03ApiContext]:
    yield from _build_context(FastEmbedAdapter())
