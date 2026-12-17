"""Indexación de embeddings en ingesta (`A06` Opción A).

Un único punto de entrada para upload, lote, re-extracción y edición. El
adaptador real se construye de forma perezosa y se memoriza por proceso; si el
modelo local no está disponible se degrada a `NullEmbeddingAdapter`. Ningún
error de vectorización puede afectar la transacción del documento: los vectores
inválidos se descartan (`embedding_vector=None`) y el archivo se conserva.
"""

from __future__ import annotations

import threading
from collections.abc import Sequence
from typing import cast
from uuid import uuid4

import numpy as np
from fastapi import Request

from app.adapters.db.models import DocumentChunk
from app.adapters.db.types import VECTOR_DIMENSIONS
from app.adapters.embeddings import (
    DEFAULT_CACHE_DIR,
    NullEmbeddingAdapter,
    make_embedding_adapter,
)
from app.adapters.embeddings.fastembed_adapter import resolve_configured_cache_dir
from app.adapters.ocr.local_ocr import chunk_page_text
from app.ports import EmbeddingPort, OcrPage

_cache_lock = threading.Lock()
_cached_adapter: EmbeddingPort | None = None
_cached_cache_dir: str | None = None


def reset_embedding_cache() -> None:
    """Olvida el adaptador cacheado (pruebas y cambio de configuración)."""

    global _cached_adapter, _cached_cache_dir
    with _cache_lock:
        _cached_adapter = None
        _cached_cache_dir = None


def get_cached_embedding_adapter(
    *, semantic_enabled: bool = True, cache_dir: str = DEFAULT_CACHE_DIR
) -> EmbeddingPort:
    """Devuelve el adaptador de proceso, memorizando también el fallback."""

    if not semantic_enabled:
        return NullEmbeddingAdapter()
    global _cached_adapter, _cached_cache_dir
    with _cache_lock:
        if _cached_adapter is None or _cached_cache_dir != cache_dir:
            _cached_adapter = make_embedding_adapter(
                semantic_enabled=True,
                cache_dir=cache_dir,
            )
            _cached_cache_dir = cache_dir
        return _cached_adapter


def adapter_for_request(request: Request, *, semantic_enabled: bool) -> EmbeddingPort:
    """Resuelve el adaptador de ingesta: inyectado, cacheado o Null."""

    if not semantic_enabled:
        return NullEmbeddingAdapter()
    injected = getattr(request.app.state, "ingestion_embedding_adapter", None)
    if injected is not None:
        return cast(EmbeddingPort, injected)
    settings_obj = getattr(request.app.state, "settings", None)
    configured = (
        getattr(settings_obj, "fastembed_cache_path", None)
        if settings_obj is not None
        else None
    )
    cache_dir = (
        configured.strip()
        if isinstance(configured, str) and configured.strip()
        else resolve_configured_cache_dir()
    )
    return get_cached_embedding_adapter(cache_dir=cache_dir)


def _validate_vector(vector: object) -> list[float] | None:
    """Valida un vector aislado; ninguna conversión puede propagar excepción."""

    try:
        array = np.asarray(vector, dtype=np.float32)
        if array.shape != (VECTOR_DIMENSIONS,) or not np.isfinite(array).all():
            return None
        return [float(value) for value in array]
    except Exception:
        return None


def safe_embed(
    adapter: EmbeddingPort, texts: Sequence[str]
) -> list[list[float] | None]:
    """Vectoriza por lote y devuelve `None` por texto inválido o fallido."""

    if not texts:
        return []
    try:
        raw_vectors = list(adapter.embed(texts))
    except Exception:
        return [None] * len(texts)
    if len(raw_vectors) != len(texts):
        return [None] * len(texts)
    return [_validate_vector(vector) for vector in raw_vectors]


def assign_embeddings(
    chunks: Sequence[DocumentChunk], adapter: EmbeddingPort
) -> int:
    """Asigna un vector válido por chunk; devuelve cuántos quedaron indexados."""

    if not chunks:
        return 0
    vectors = safe_embed(adapter, [chunk.content for chunk in chunks])
    indexed = 0
    for chunk, vector in zip(chunks, vectors, strict=True):
        chunk.embedding_vector = vector
        if vector is not None:
            indexed += 1
    return indexed


def build_page_chunks(
    document_id: str, pages: Sequence[OcrPage]
) -> list[DocumentChunk]:
    """Construye los chunks OCR con el `page_number` de su propia página."""

    chunks: list[DocumentChunk] = []
    for ocr_page in pages:
        for chunk_index, (content, char_start, char_end) in enumerate(
            chunk_page_text(ocr_page.text)
        ):
            chunks.append(
                DocumentChunk(
                    id=str(uuid4()),
                    document_id=document_id,
                    page_number=ocr_page.page_number,
                    chunk_index=chunk_index,
                    content=content,
                    char_start=char_start,
                    char_end=char_end,
                )
            )
    return chunks


__all__ = [
    "adapter_for_request",
    "assign_embeddings",
    "build_page_chunks",
    "get_cached_embedding_adapter",
    "reset_embedding_cache",
    "safe_embed",
]
