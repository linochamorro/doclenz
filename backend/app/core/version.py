"""Versión canónica de DocLenz leída desde ``VERSION`` en la raíz."""

from __future__ import annotations

from pathlib import Path

_FALLBACK_VERSION = "1.0.6"
_PROJECT_ROOT = Path(__file__).resolve().parents[3]


def read_version(root: Path | None = None) -> str:
    """Lee la versión desde ``<root>/VERSION`` con fallback seguro."""

    base = root if root is not None else _PROJECT_ROOT
    try:
        value = (base / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return _FALLBACK_VERSION
    return value or _FALLBACK_VERSION


APP_VERSION = read_version()

__all__ = ["APP_VERSION", "read_version"]
