"""A06: embeddings reales en ingesta, validez y fallback sin pérdida (CA-02)."""

from __future__ import annotations

import asyncio
import io
import threading
from collections.abc import Sequence
from typing import Any

import numpy as np
import pymupdf
import pytest
from PIL import Image

from app.adapters.db.models import Document, DocumentChunk, Receipt
from app.adapters.embeddings import FastEmbedAdapter, NullEmbeddingAdapter
from app.modules.search.query_routes import query_router
from app.modules.search.routes import search_router
from conftest import F02ApiContext, StaticOcrAdapter

RECEIPT_TEXT = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Indexacion Sintetica S.A.C.
Fecha de emisión: 2026-05-14
Serie F001-00012345
Subtotal: 100.00
IGV: 18.00
Total: 118.00
1 UNI Servicio de indexacion 100.00 100.00
"""


class _CountingAdapter:
    def __init__(self, dimensions: int = 384) -> None:
        self.dimensions = dimensions
        self.calls = 0
        self.texts = 0

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls += 1
        self.texts += len(texts)
        return [[1.0 / self.dimensions] * self.dimensions for _ in texts]

    def available(self) -> bool:
        return True

    @property
    def dimension(self) -> int:
        return self.dimensions


class _RaisingAdapter:
    def embed(self, texts: Sequence[str]) -> list[Sequence[float]]:
        del texts
        raise RuntimeError("synthetic onnx failure")

    def available(self) -> bool:
        return True

    @property
    def dimension(self) -> int:
        return 384


class _ThreadProbeAdapter:
    """Registra si `embed` corre dentro del event loop (N-02)."""

    def __init__(self) -> None:
        self.event_loop_flags: list[bool] = []
        self.thread_ids: list[int] = []

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        try:
            asyncio.get_running_loop()
            self.event_loop_flags.append(True)
        except RuntimeError:
            self.event_loop_flags.append(False)
        self.thread_ids.append(threading.get_ident())
        return [[1.0 / 384] * 384 for _ in texts]

    def available(self) -> bool:
        return True

    @property
    def dimension(self) -> int:
        return 384


class _InvalidVectorAdapter:
    def __init__(self, vector: Sequence[object]) -> None:
        self.vector = vector

    def embed(self, texts: Sequence[str]) -> list[Sequence[float]]:
        return [self.vector for _ in texts]

    def available(self) -> bool:
        return True

    @property
    def dimension(self) -> int:
        return len(self.vector)


def _pdf_bytes(pages: int = 1) -> bytes:
    document = pymupdf.open()
    for _ in range(pages):
        document.new_page()
    payload = document.tobytes()
    document.close()
    return payload


def _png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), (20, 40, 90)).save(buffer, format="PNG")
    return buffer.getvalue()


def _headers(api: F02ApiContext, user: str = "admin-test") -> dict[str, str]:
    return api.auth(user)


def _include_search(api: F02ApiContext, adapter: object | None = None) -> None:
    api.client.app.include_router(search_router, prefix="/api/v1")
    api.client.app.include_router(query_router, prefix="/api/v1")
    if adapter is not None:
        api.client.app.state.search_embedding_adapter = adapter


def _upload(api: F02ApiContext, *, name: str = "index.pdf") -> dict[str, Any]:
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=RECEIPT_TEXT)
    response = api.client.post(
        "/api/v1/documents",
        headers=_headers(api),
        data={"review_status": "confirmed"},
        files={"file": (name, _pdf_bytes(), "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _chunks(api: F02ApiContext, document_id: str) -> list[DocumentChunk]:
    with api.sessions() as session:
        return list(
            session.query(DocumentChunk)
            .filter(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.page_number, DocumentChunk.chunk_index)
            .all()
        )


def _vector_length(chunk: DocumentChunk) -> int | None:
    if chunk.embedding_vector is None:
        return None
    return int(np.asarray(chunk.embedding_vector, dtype=np.float32).shape[0])


def _assert_vectors(api: F02ApiContext, document_id: str, *, expected: bool) -> None:
    chunks = _chunks(api, document_id)
    assert chunks
    for chunk in chunks:
        if chunk.chunk_index == 1_000_000:
            continue
        if expected:
            assert _vector_length(chunk) == 384
        else:
            assert chunk.embedding_vector is None


def test_upload_indexes_384_vectors_with_deterministic_adapter(
    f02_api: F02ApiContext,
) -> None:
    created = _upload(f02_api)

    _assert_vectors(f02_api, created["id"], expected=True)
    with f02_api.sessions() as session:
        assert session.query(Receipt).count() == 1
        assert session.query(Document).count() == 1


def test_semantic_enabled_false_skips_vectors_but_keeps_document(
    f02_api: F02ApiContext,
) -> None:
    from sqlalchemy import select

    from app.adapters.db.models import SystemSettings

    with f02_api.sessions.begin() as session:
        row = session.scalar(select(SystemSettings).where(SystemSettings.id == "default"))
        assert row is not None
        row.semantic_enabled = False

    adapter = _CountingAdapter()
    _include_search(f02_api, adapter)
    created = _upload(f02_api)

    _assert_vectors(f02_api, created["id"], expected=False)
    assert adapter.calls == 0

    response = f02_api.client.post(
        "/api/v1/search",
        headers=_headers(f02_api),
        json={"query": "indexacion", "mode": "semantic"},
    )
    assert response.status_code == 200
    assert response.json()["items"]


def test_null_adapter_persists_document_and_file_without_vectors(
    f02_api: F02ApiContext,
) -> None:
    f02_api.client.app.state.ingestion_embedding_adapter = NullEmbeddingAdapter()
    created = _upload(f02_api)

    _assert_vectors(f02_api, created["id"], expected=False)
    with f02_api.sessions() as session:
        document = session.get(Document, created["id"])
        assert document is not None
        stored = f02_api.storage_root / document.storage_rel_path
    assert stored.is_file()
    assert stored.stat().st_size > 0


def test_raising_adapter_never_loses_document_or_file(f02_api: F02ApiContext) -> None:
    f02_api.client.app.state.ingestion_embedding_adapter = _RaisingAdapter()
    created = _upload(f02_api)

    _assert_vectors(f02_api, created["id"], expected=False)
    with f02_api.sessions() as session:
        document = session.get(Document, created["id"])
        assert document is not None
        assert (f02_api.storage_root / document.storage_rel_path).is_file()


@pytest.mark.parametrize(
    "vector",
    [
        [0.1, 0.2],
        [float("nan")] * 384,
        [float("inf")] * 384,
        [10**400] * 384,
    ],
)
def test_invalid_vectors_are_discarded_without_rollback(
    f02_api: F02ApiContext, vector: list[object]
) -> None:
    f02_api.client.app.state.ingestion_embedding_adapter = _InvalidVectorAdapter(vector)
    created = _upload(f02_api, name="invalid-vector.pdf")

    _assert_vectors(f02_api, created["id"], expected=False)
    with f02_api.sessions() as session:
        document = session.query(Document).filter(Document.id == created["id"]).one()
        assert (f02_api.storage_root / document.storage_rel_path).is_file()


def test_upload_vectorizes_outside_the_event_loop(f02_api: F02ApiContext) -> None:
    adapter = _ThreadProbeAdapter()
    f02_api.client.app.state.ingestion_embedding_adapter = adapter

    created = _upload(f02_api, name="threadpool.pdf")

    assert created["id"]
    assert adapter.event_loop_flags == [False]
    _assert_vectors(f02_api, created["id"], expected=True)


def test_folder_import_indexes_vectors_per_document(f02_api: F02ApiContext) -> None:
    (f02_api.folder_root / "lote.pdf").write_bytes(_pdf_bytes())
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=RECEIPT_TEXT)

    response = f02_api.client.post(
        "/api/v1/documents/import-folder",
        headers=_headers(f02_api),
        json={"folder_path": str(f02_api.folder_root)},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["imported"] == 1
    _assert_vectors(f02_api, body["imported_documents"][0], expected=True)


def test_reextract_recomputes_vectors_without_duplicating_chunks(
    f02_api: F02ApiContext,
) -> None:
    created = _upload(f02_api)
    document_id = created["id"]
    before = _chunks(f02_api, document_id)
    assert before

    response = f02_api.client.post(
        f"/api/v1/documents/{document_id}/reextract", headers=_headers(f02_api)
    )

    assert response.status_code == 200, response.text
    after = _chunks(f02_api, document_id)
    assert [chunk.chunk_index for chunk in after] == [
        chunk.chunk_index for chunk in before
    ]
    _assert_vectors(f02_api, document_id, expected=True)


def test_adapter_is_called_once_per_document_not_once_per_chunk(
    f02_api: F02ApiContext,
) -> None:
    adapter = _CountingAdapter()
    f02_api.client.app.state.ingestion_embedding_adapter = adapter
    created = _upload(f02_api)

    chunks = [chunk for chunk in _chunks(f02_api, created["id"]) if chunk.chunk_index != 1_000_000]
    assert chunks
    assert adapter.calls == 1
    assert adapter.texts == len(chunks)


def test_patch_receipt_does_not_vectorize_the_summary_chunk(
    f02_api: F02ApiContext,
) -> None:
    created = _upload(f02_api)
    document_id = created["id"]

    response = f02_api.client.patch(
        f"/api/v1/documents/{document_id}/receipt",
        headers=_headers(f02_api),
        json={
            "receipt_type": "boleta",
            "series": "B002",
            "correlative": "00000077",
            "currency": "PEN",
            "issuer_name": "Editado sintetico",
            "items": [{"line_number": 1, "description": "Item sintetico"}],
        },
    )

    assert response.status_code == 200, response.text
    summary = [
        chunk for chunk in _chunks(f02_api, document_id) if chunk.chunk_index == 1_000_000
    ]
    assert len(summary) == 1
    assert summary[0].embedding_vector is None


def test_real_fastembed_ingestion_generates_semantic_hits(
    f02_api: F02ApiContext,
) -> None:
    adapter = FastEmbedAdapter()
    if not adapter.available():
        pytest.skip("FastEmbed local no disponible en este entorno (C-14)")
    _include_search(f02_api, adapter)
    f02_api.client.app.state.ingestion_embedding_adapter = adapter
    try:
        created = _upload(f02_api, name="real-embedding.pdf")

        chunks = [
            chunk
            for chunk in _chunks(f02_api, created["id"])
            if chunk.chunk_index != 1_000_000
        ]
        assert chunks
        assert all(_vector_length(chunk) == 384 for chunk in chunks)

        for mode in ("semantic", "hybrid"):
            response = f02_api.client.post(
                "/api/v1/search",
                headers=_headers(f02_api),
                json={"query": "servicio de indexacion", "mode": mode},
            )
            assert response.status_code == 200, response.text
            assert created["id"] in {
                item["document_id"] for item in response.json()["items"]
            }, mode
    finally:
        adapter.close()
