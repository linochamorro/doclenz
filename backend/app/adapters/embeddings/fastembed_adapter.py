"""Adaptador lazy-loaded de embeddings locales ONNX CPU.

La librería de terceros se importa únicamente dentro de ``_ensure_model``:
importar este módulo no carga ONNX ni dispara descargas.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any, Literal

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MODEL_SOURCE = "Qdrant/paraphrase-multilingual-MiniLM-L12-v2-onnx-Q"
MODEL_LICENSE = "apache-2.0"
MODEL_DIMENSIONS = 384
DEFAULT_CACHE_DIR = "data/models/embeddings"


class FastEmbedAdapter:
    """Embeddings multilingües 384-dim con carga diferida y cierre explícito."""

    def __init__(
        self,
        *,
        cache_dir: str | Path = DEFAULT_CACHE_DIR,
        model_name: str = MODEL_NAME,
        batch_size: int = 64,
    ) -> None:
        self._cache_dir = str(cache_dir)
        self._model_name = model_name
        self._batch_size = batch_size
        self._model: Any | None = None

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def license(self) -> str:
        return MODEL_LICENSE

    @property
    def dimension(self) -> int:
        return MODEL_DIMENSIONS

    @property
    def cache_dir(self) -> str:
        return self._cache_dir

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def _cache_path(self) -> str:
        path = Path(self._cache_dir)
        if not path.is_absolute():
            path = Path(__file__).resolve().parents[4] / path
        return str(path)

    def _ensure_model(self) -> Any:
        if self._model is None:
            from fastembed import TextEmbedding

            self._model = TextEmbedding(
                model_name=self._model_name,
                cache_dir=self._cache_path(),
            )
        return self._model

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Devuelve un vector por texto; ``[]`` si no hay entradas."""

        if not texts:
            return []
        model = self._ensure_model()
        vectors = model.embed(list(texts), batch_size=self._batch_size)
        return [[float(component) for component in vector] for vector in vectors]

    def available(self) -> bool:
        """Comprueba si el modelo local puede construirse; nunca lanza."""

        try:
            self._ensure_model()
        except Exception:
            return False
        return True

    def close(self) -> None:
        """Libera el modelo cargado; la siguiente llamada lo reconstruirá."""

        self._model = None

    def __enter__(self) -> FastEmbedAdapter:
        return self

    def __exit__(self, *_: object) -> Literal[False]:
        self.close()
        return False
