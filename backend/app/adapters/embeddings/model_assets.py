"""Provisión explícita y confinada del modelo local de embeddings FastEmbed.

Uso (instalador/actualizador, no en runtime):

    python -m app.adapters.embeddings.model_assets

El runtime usa ``FastEmbedAdapter(local_files_only=True)`` y nunca descarga. Este
CLI es idempotente: si el modelo ya puede construirse desde la caché local no
realiza red; si ``HF_HUB_OFFLINE`` está activo y falta la caché falla con un
error claro sin descargar.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from app.adapters.embeddings.fastembed_adapter import (
    CACHE_PATH_ENV,
    DEFAULT_CACHE_DIR,
    MODEL_NAME,
    FastEmbedAdapter,
    resolve_configured_cache_dir,
)


class EmbeddingProvisionError(RuntimeError):
    """La caché local del modelo FastEmbed falta o no pudo verificarse."""


def project_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _is_offline(env: Mapping[str, str] | None = None) -> bool:
    source = env if env is not None else os.environ
    value = str(source.get("HF_HUB_OFFLINE", "")).strip().lower()
    return value in {"1", "true", "yes", "on"}


def embeddings_cache_path(
    root: Path | None = None, *, settings_obj: Any | None = None
) -> Path:
    """Resuelve la caché configurada (env/``.env``) relativa a ``root``."""

    base = (root if root is not None else project_root()).resolve()
    configured = resolve_configured_cache_dir(settings_obj)
    candidate = Path(configured)
    if not candidate.is_absolute():
        candidate = base / candidate
    return candidate.resolve(strict=False)


def _cache_is_loadable(cache_dir: Path) -> bool:
    adapter = FastEmbedAdapter(cache_dir=str(cache_dir), local_files_only=True)
    try:
        return adapter.available()
    finally:
        adapter.close()


def provision_embeddings_model(
    root: Path | None = None,
    *,
    offline: bool | None = None,
    settings_obj: Any | None = None,
) -> Path:
    """Descarga (si hace falta) y verifica la caché; devuelve la ruta local."""

    cache_dir = embeddings_cache_path(root, settings_obj=settings_obj)
    if _cache_is_loadable(cache_dir):
        return cache_dir
    if offline is None:
        offline = _is_offline()
    if offline:
        raise EmbeddingProvisionError(
            "FastEmbed cache is missing and offline mode (HF_HUB_OFFLINE) is enabled"
        )
    try:
        from fastembed import TextEmbedding

        TextEmbedding(
            model_name=MODEL_NAME,
            cache_dir=str(cache_dir),
            local_files_only=False,
        )
    except Exception as error:
        raise EmbeddingProvisionError("FastEmbed model download failed") from error
    if not _cache_is_loadable(cache_dir):
        raise EmbeddingProvisionError("FastEmbed model verification failed after provisioning")
    return cache_dir


def _display_path(cache_dir: Path) -> str:
    try:
        return cache_dir.resolve().relative_to(project_root().resolve()).as_posix()
    except ValueError:
        return f"<configured>/{cache_dir.name or DEFAULT_CACHE_DIR}"


def main(argv: Sequence[str] | None = None) -> int:
    del argv
    try:
        cache_dir = provision_embeddings_model()
    except EmbeddingProvisionError as error:
        print(f"FastEmbed embeddings provisioning failed: {error}", file=sys.stderr)
        return 1
    display = _display_path(cache_dir)
    print(f"FastEmbed embeddings cache ready: {display}")
    print(f"Model: {MODEL_NAME}")
    return 0


__all__ = [
    "CACHE_PATH_ENV",
    "EmbeddingProvisionError",
    "embeddings_cache_path",
    "main",
    "project_root",
    "provision_embeddings_model",
]

if __name__ == "__main__":
    raise SystemExit(main())
