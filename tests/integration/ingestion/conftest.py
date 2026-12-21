from __future__ import annotations

import hashlib
import re
import shutil
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import jwt
import numpy as np
import pytest
from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import (
    Base,
    DocumentProfile,
    ProfileField,
    SystemSettings,
    User,
)
from app.core.config import Settings
from app.ports import OcrPage
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parents[3]
_TEST_SIGNING_KEY = "synthetic-f02-key-" + "x" * 40
_SYNTHETIC_RECEIPT = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Inversiones Ñandú S.A.C.
Fecha de emisión: 2026-05-14
Serie F001-00012345
Subtotal: 100.00
IGV: 18.00
Total: 118.00
1 UNI Servicio de consultoría 100.00 100.00
"""


class DeterministicEmbeddingAdapter:
    """Embeddings sintéticos de 384 dimensiones para la ingesta de prueba."""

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


class StaticOcrAdapter:
    """OCR determinista de prueba: evita depender del modelo ONNX en la API."""

    def __init__(self, text: str = _SYNTHETIC_RECEIPT, pages: int = 1) -> None:
        self.text = text
        self.pages = pages
        self.ocr_used = False

    def extract_text(self, content: bytes, media_type: str) -> list[OcrPage]:
        del content, media_type
        return [OcrPage(page_number=number, text=self.text) for number in range(1, self.pages + 1)]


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
                    id="factura",
                    slug="factura",
                    name_es="Factura",
                    name_en="Invoice",
                    is_system_default=True,
                    fields=[
                        ProfileField(
                            id="factura-issuer-ruc",
                            profile_id="factura",
                            key="issuer_ruc",
                            label_es="RUC del emisor",
                            label_en="Issuer RUC",
                            field_type="identity_doc",
                            required=False,
                        )
                    ],
                ),
                DocumentProfile(
                    id="boleta",
                    slug="boleta",
                    name_es="Boleta de Venta",
                    name_en="Sales Receipt",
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
    app.state.receipt_ocr_adapter = StaticOcrAdapter()
    app.state.ingestion_embedding_adapter = DeterministicEmbeddingAdapter()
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
