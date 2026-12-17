"""Adaptador lazy-loaded de embeddings locales ONNX CPU.

La librería de terceros se importa únicamente dentro de ``_ensure_model``:
importar este módulo no carga ONNX ni dispara descargas. En runtime el
adaptador usa únicamente la caché local (``local_files_only=True``); la descarga
explícita del modelo solo ocurre en ``app.adapters.embeddings.model_assets``.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Literal

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MODEL_SOURCE = "Qdrant/paraphrase-multilingual-MiniLM-L12-v2-onnx-Q"
MODEL_LICENSE = "apache-2.0"
MODEL_DIMENSIONS = 384
DEFAULT_CACHE_DIR = "data/models/embeddings"
CACHE_PATH_ENV = "FASTEMBED_CACHE_PATH"
_PROJECT_ROOT = Path(__file__).resolve().parents[4]


def resolve_configured_cache_dir(settings_obj: Any | None = None) -> str:
    """Resuelve ``FASTEMBED_CACHE_PATH`` (entorno o ``.env`` de la app).

    El valor explícito de ``os.environ`` tiene prioridad; si no existe se
    consulta ``Settings.fastembed_cache_path`` (cargado desde ``.env``). Sin
    configuración se devuelve la ruta relativa por defecto ``data/models/embeddings``.
    """

    env_value = os.environ.get(CACHE_PATH_ENV, "").strip()
    if env_value:
        return env_value
    active = settings_obj
    if active is None:
        try:
            from app.core import config as config_module

            active = config_module.settings
        except Exception:
            active = None
    configured = getattr(active, "fastembed_cache_path", None) if active is not None else None
    if isinstance(configured, str) and configured.strip():
        return configured.strip()
    return DEFAULT_CACHE_DIR


def resolve_cache_dir(
    cache_dir: str | Path | None = None, *, settings_obj: Any | None = None
) -> str:
    """Devuelve la caché efectiva respetando un ``cache_dir`` explícito no por defecto."""

    if cache_dir is not None:
        text = str(cache_dir).strip()
        if text and text != DEFAULT_CACHE_DIR:
            return text
    return resolve_configured_cache_dir(settings_obj)


class FastEmbedAdapter:
    """Embeddings multilingües 384-dim con carga diferida y cierre explícito."""

    def __init__(
        self,
        *,
        cache_dir: str | Path = DEFAULT_CACHE_DIR,
        model_name: str = MODEL_NAME,
        batch_size: int = 64,
        local_files_only: bool = True,
    ) -> None:
        self._cache_dir = resolve_cache_dir(cache_dir)
        self._model_name = model_name
        self._batch_size = batch_size
        self._local_files_only = local_files_only
        self._model: Any | None = None
        self._unavailable = False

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
    def local_files_only(self) -> bool:
        return self._local_files_only

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def _cache_path(self) -> str:
        path = Path(self._cache_dir)
        if not path.is_absolute():
            path = _PROJECT_ROOT / path
        return str(path)

    def _ensure_model(self) -> Any:
        if self._model is None:
            if self._unavailable:
                raise RuntimeError("FastEmbed local model is unavailable")
            try:
                from fastembed import TextEmbedding

                self._model = TextEmbedding(
                    model_name=self._model_name,
                    cache_dir=self._cache_path(),
                    local_files_only=self._local_files_only,
                )
            except Exception:
                self._unavailable = True
                raise
        return self._model

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Devuelve un vector por texto; ``[]`` si no hay entradas."""

        if not texts:
            return []
        model = self._ensure_model()
        vectors = model.embed(list(texts), batch_size=self._batch_size)
        return [[float(component) for component in vector] for vector in vectors]

    def available(self) -> bool:
        """Comprueba si el modelo local puede construirse; nunca lanza ni descarga."""

        if self._model is not None:
            return True
        if self._unavailable:
            return False
        try:
            self._ensure_model()
        except Exception:
            self._unavailable = True
            return False
        return True

    def close(self) -> None:
        """Libera el modelo cargado; la siguiente llamada lo reconstruirá."""

        self._model = None
        self._unavailable = False

    def __enter__(self) -> FastEmbedAdapter:
        return self

    def __exit__(self, *_: object) -> Literal[False]:
        self.close()
        return False
