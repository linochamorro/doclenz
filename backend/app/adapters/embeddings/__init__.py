"""Adaptadores locales de embeddings para búsqueda semántica."""

from __future__ import annotations

from app.adapters.embeddings.factory import make_embedding_adapter
from app.adapters.embeddings.fastembed_adapter import (
    DEFAULT_CACHE_DIR,
    MODEL_DIMENSIONS,
    MODEL_LICENSE,
    MODEL_NAME,
    MODEL_SOURCE,
    FastEmbedAdapter,
)
from app.adapters.embeddings.null_adapter import NullEmbeddingAdapter

__all__ = [
    "DEFAULT_CACHE_DIR",
    "MODEL_DIMENSIONS",
    "MODEL_LICENSE",
    "MODEL_NAME",
    "MODEL_SOURCE",
    "FastEmbedAdapter",
    "NullEmbeddingAdapter",
    "make_embedding_adapter",
]
