"""Pruebas unitarias de los adaptadores de embeddings (CA-02)."""

from __future__ import annotations

import inspect
from collections.abc import Sequence
from typing import Any

import app.adapters.embeddings.fastembed_adapter as fastembed_adapter_module
from app.adapters.embeddings import (
    DEFAULT_CACHE_DIR,
    MODEL_DIMENSIONS,
    MODEL_LICENSE,
    MODEL_NAME,
    FastEmbedAdapter,
    NullEmbeddingAdapter,
    make_embedding_adapter,
)


class _FakeModel:
    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def embed(self, documents: Sequence[str], **_: Any) -> list[list[float]]:
        self.calls.append(list(documents))
        return [[float(len(document)), 1.0, 0.0] for document in documents]


def test_null_embedding_adapter_is_deterministic_and_signalises_no_semantics() -> None:
    adapter = NullEmbeddingAdapter()

    assert adapter.embed(["uno", "dos"]) == [(), ()]
    assert adapter.embed(["uno", "dos"]) == adapter.embed(["uno", "dos"])
    assert adapter.available() is False
    assert adapter.dimension == 0


def test_fastembed_adapter_defers_third_party_import_and_uses_injected_model() -> None:
    prefix = inspect.getsource(fastembed_adapter_module).split("def _ensure_model")[0]
    assert "from fastembed" not in prefix
    assert "import fastembed" not in prefix

    adapter = FastEmbedAdapter()
    assert adapter.is_loaded is False
    assert adapter.model_name == MODEL_NAME
    assert adapter.dimension == MODEL_DIMENSIONS
    assert adapter.license == MODEL_LICENSE
    assert adapter.cache_dir == DEFAULT_CACHE_DIR

    fake = _FakeModel()
    adapter._model = fake
    vectors = adapter.embed(["hola", "mundo"])

    assert fake.calls == [["hola", "mundo"]]
    assert vectors == [[4.0, 1.0, 0.0], [5.0, 1.0, 0.0]]
    assert adapter.is_loaded is True

    with adapter as managed:
        assert managed is adapter
    assert adapter.is_loaded is False


def test_embedding_factory_respects_configuration_and_model_availability(
    monkeypatch: Any,
) -> None:
    disabled = make_embedding_adapter(semantic_enabled=False)
    assert isinstance(disabled, NullEmbeddingAdapter)

    monkeypatch.setattr(FastEmbedAdapter, "available", lambda self: False)
    unavailable = make_embedding_adapter(semantic_enabled=True)
    assert isinstance(unavailable, NullEmbeddingAdapter)
