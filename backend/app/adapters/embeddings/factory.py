"""Selección del adaptador de embeddings según configuración y disponibilidad."""

from __future__ import annotations

from app.adapters.embeddings.fastembed_adapter import DEFAULT_CACHE_DIR, FastEmbedAdapter
from app.adapters.embeddings.null_adapter import NullEmbeddingAdapter
from app.ports import EmbeddingPort


def make_embedding_adapter(
    *,
    semantic_enabled: bool,
    cache_dir: str = DEFAULT_CACHE_DIR,
) -> EmbeddingPort:
    """Devuelve el adaptador real o el fallback léxico, según corresponda."""

    if not semantic_enabled:
        return NullEmbeddingAdapter()
    adapter = FastEmbedAdapter(cache_dir=cache_dir)
    if not adapter.available():
        return NullEmbeddingAdapter()
    return adapter
