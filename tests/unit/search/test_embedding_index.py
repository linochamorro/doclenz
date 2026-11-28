"""Pruebas unitarias de la indexación de embeddings en ingesta (A06/C-03)."""

from __future__ import annotations

import inspect
from collections.abc import Sequence

import numpy as np
import pytest

import app.modules.search.embedding_index as embedding_index_module
from app.adapters.embeddings import NullEmbeddingAdapter
from app.modules.search.embedding_index import (
    assign_embeddings,
    reset_embedding_cache,
    safe_embed,
)


class _FixedAdapter:
    def __init__(self, vectors: Sequence[Sequence[float]]) -> None:
        self.vectors = vectors
        self.calls: list[list[str]] = []

    def embed(self, texts: Sequence[str]) -> list[Sequence[float]]:
        self.calls.append(list(texts))
        return list(self.vectors)


class _RaisingAdapter:
    def embed(self, texts: Sequence[str]) -> list[Sequence[float]]:
        del texts
        raise RuntimeError("onnx unavailable")


class _Chunk:
    def __init__(self, content: str) -> None:
        self.content = content
        self.embedding_vector: object | None = "unset"


def test_safe_embed_validates_dimensions_and_finiteness() -> None:
    short = _FixedAdapter([[1.0, 2.0]])
    nan_vector = [0.0] * 384
    nan_vector[7] = float("nan")
    with_nan = _FixedAdapter([nan_vector])
    valid = _FixedAdapter([[0.5] * 384])

    assert safe_embed(short, ["texto"]) == [None]
    assert safe_embed(with_nan, ["texto"]) == [None]
    result = safe_embed(valid, ["texto"])
    assert result is not None and result[0] is not None
    assert len(result[0]) == 384


def test_safe_embed_never_raises_and_handles_count_mismatch() -> None:
    assert safe_embed(_RaisingAdapter(), ["a", "b"]) == [None, None]

    too_few = _FixedAdapter([[0.1] * 384])
    assert safe_embed(too_few, ["a", "b"]) == [None, None]


def test_safe_embed_contains_overflow_and_non_numeric_vectors() -> None:
    huge = _FixedAdapter([[10**400] * 384])
    non_numeric = _FixedAdapter([[object()] * 384])

    assert safe_embed(huge, ["texto"]) == [None]
    assert safe_embed(non_numeric, ["texto"]) == [None]

    chunks = [_Chunk("texto")]
    assert assign_embeddings(chunks, huge) == 0
    assert chunks[0].embedding_vector is None


def test_null_embedding_adapter_yields_none_vectors() -> None:
    assert safe_embed(NullEmbeddingAdapter(), ["uno", "dos"]) == [None, None]

    chunks = [_Chunk("uno"), _Chunk("dos")]
    indexed = assign_embeddings(chunks, NullEmbeddingAdapter())

    assert indexed == 0
    assert [chunk.embedding_vector for chunk in chunks] == [None, None]


def test_assign_embeddings_batches_one_call_for_all_chunks() -> None:
    vectors = [[0.25] * 384, [0.75] * 384]
    adapter = _FixedAdapter(vectors)
    chunks = [_Chunk("primero"), _Chunk("segundo")]

    indexed = assign_embeddings(chunks, adapter)

    assert indexed == 2
    assert adapter.calls == [["primero", "segundo"]]
    for chunk, expected in zip(chunks, vectors, strict=True):
        assert chunk.embedding_vector is not None
        array = np.asarray(chunk.embedding_vector, dtype=np.float32)
        assert array.shape == (384,)


def test_cached_adapter_respects_semantic_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_embedding_cache()
    created: list[bool] = []

    def _fake_make_embedding_adapter(
        *, semantic_enabled: bool, cache_dir: str
    ) -> NullEmbeddingAdapter:
        del cache_dir
        created.append(semantic_enabled)
        return NullEmbeddingAdapter()

    monkeypatch.setattr(
        embedding_index_module,
        "make_embedding_adapter",
        _fake_make_embedding_adapter,
    )
    disabled = embedding_index_module.get_cached_embedding_adapter(semantic_enabled=False)
    assert isinstance(disabled, NullEmbeddingAdapter)
    assert created == []

    first = embedding_index_module.get_cached_embedding_adapter(semantic_enabled=True)
    second = embedding_index_module.get_cached_embedding_adapter(semantic_enabled=True)
    assert first is second
    assert created == [True]
    reset_embedding_cache()


def test_module_does_not_import_fastembed_at_import_time() -> None:
    prefix = inspect.getsource(embedding_index_module).split("def _validate_vector")[0]
    assert "from fastembed" not in prefix
    assert "import fastembed" not in prefix
