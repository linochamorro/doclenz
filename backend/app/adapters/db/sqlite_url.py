"""Normalización unificada de URLs SQLite relativas (`F05-T04-B01`).

Un único helper resuelve ``sqlite:///...`` relativo contra la raíz del proyecto
y crea el directorio padre. Lo usan el engine de la aplicación, el bootstrap y
el entorno de Alembic (modos online y offline, incluido el override
``DOCLENZ_DB_URL``), de modo que migración y aplicación abren el mismo archivo
con cualquier ``cwd``.
"""

from __future__ import annotations

from pathlib import Path

from sqlalchemy.engine import make_url

_PROJECT_ROOT = Path(__file__).resolve().parents[4]


def normalize_sqlite_url(url: str) -> str:
    """Devuelve ``url`` con la ruta SQLite relativa resuelta y su directorio creado.

    Las URLs no SQLite, ``sqlite://`` y ``sqlite:///:memory:`` se devuelven
    intactas. La raíz de resolución es siempre la raíz del proyecto, nunca el
    directorio de trabajo del proceso.
    """

    parsed = make_url(url)
    if parsed.get_backend_name() != "sqlite":
        return url
    database = parsed.database
    if not database or database in {":memory:", ""}:
        return url
    path = Path(database)
    if path.is_absolute():
        path.parent.mkdir(parents=True, exist_ok=True)
        return url
    resolved = (_PROJECT_ROOT / path).resolve()
    resolved.parent.mkdir(parents=True, exist_ok=True)
    return parsed.set(database=resolved.as_posix()).render_as_string(hide_password=False)


def alembic_url(url: str) -> str:
    """URL lista para ``Config.set_main_option`` (que interpreta ``%`` como plantilla)."""

    return normalize_sqlite_url(url).replace("%", "%%")


__all__ = ["alembic_url", "normalize_sqlite_url"]
