"""Fallback determinista sin semántica: la búsqueda degrada a solo-léxico."""

from __future__ import annotations

from collections.abc import Sequence


class NullEmbeddingAdapter:
    """Señal explícita de ausencia de embeddings, sin fallar en runtime."""

    def embed(self, texts: Sequence[str]) -> list[Sequence[float]]:
        return [() for _ in texts]

    def available(self) -> bool:
        return False

    @property
    def dimension(self) -> int:
        return 0
