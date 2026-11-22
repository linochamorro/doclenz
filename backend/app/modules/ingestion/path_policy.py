"""Confinamiento canónico de la carpeta de importación (`RF-02b`, PRE-01/PRE-02).

La ruta suministrada por el cliente nunca se usa directamente: se rechazan formas
UNC/dispositivo y unidad alternativa, se resuelve con ``resolve(strict=True)``, se
comprueba que no hay reparse points en el camino y se exige que el resultado quede
dentro de una allowlist y fuera de las zonas protegidas del sistema operativo.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from app.adapters.storage.local_quota import _is_reparse_point, _path_is_within

MAX_FOLDER_PATH_LENGTH = 2048

_DRIVE_RELATIVE = re.compile(r"^[A-Za-z]:(?![\\/])")
_ALTERNATE_STREAM = re.compile(r"^[A-Za-z]:[\\/].*:")
_UNC_OR_DEVICE_PREFIX = ("\\\\", "//")


class FolderPathError(ValueError):
    """Error de ruta con código estable, sin texto de excepción ni ruta del host."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class FolderPathPolicy:
    """Allowlist de raíces desde las que se permite importar."""

    allowed_roots: tuple[Path, ...]

    def contains(self, candidate: Path) -> bool:
        return any(_path_is_within(candidate, root) for root in self.allowed_roots)


def default_folder_policy() -> FolderPathPolicy:
    """Construye la allowlist: variable de entorno opcional o directorio personal."""
    configured = os.environ.get("DOCLENZ_IMPORT_ALLOWED_ROOTS", "")
    roots: list[Path] = []
    for part in configured.split(os.pathsep):
        item = part.strip()
        if not item:
            continue
        try:
            roots.append(Path(item).expanduser().resolve(strict=True))
        except (OSError, RuntimeError):
            continue
    if not roots:
        home = Path.home()
        try:
            roots.append(home.resolve(strict=True))
        except (OSError, RuntimeError):
            roots.append(home)
    return FolderPathPolicy(tuple(roots))


def _protected_directories() -> tuple[Path, ...]:
    protected: list[Path] = []
    for name in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)"):
        value = os.environ.get(name)
        if not value:
            continue
        try:
            protected.append(Path(value).expanduser().resolve(strict=True))
        except (OSError, RuntimeError):
            continue
    if os.name != "nt":
        for component in ("etc", "usr", "var", "proc", "sys", "dev", "boot"):
            candidate = Path(os.sep) / component
            if candidate.exists():
                protected.append(candidate)
    return tuple(protected)


def _is_protected(resolved: Path) -> bool:
    for protected in _protected_directories():
        if resolved == protected or _path_is_within(resolved, protected):
            return True
    return False


def resolve_import_root(folder_path: str, policy: FolderPathPolicy) -> Path:
    """Devuelve la raíz real y confinada, o lanza ``FolderPathError`` con código estable."""
    if not isinstance(folder_path, str) or not folder_path.strip():
        raise FolderPathError("INVALID_FOLDER_PATH")
    candidate_text = folder_path.strip()
    if len(candidate_text) > MAX_FOLDER_PATH_LENGTH:
        raise FolderPathError("INVALID_FOLDER_PATH")
    if any(ord(character) < 32 or ord(character) == 127 for character in candidate_text):
        raise FolderPathError("INVALID_FOLDER_PATH")
    if candidate_text.startswith(_UNC_OR_DEVICE_PREFIX):
        raise FolderPathError("UNSUPPORTED_PATH_FORM")
    if _DRIVE_RELATIVE.match(candidate_text) or _ALTERNATE_STREAM.match(candidate_text):
        raise FolderPathError("UNSUPPORTED_PATH_FORM")

    candidate = Path(candidate_text).expanduser()
    if candidate.parent == candidate:
        raise FolderPathError("PROTECTED_PATH")
    for ancestor in (candidate, *candidate.parents):
        if ancestor.exists() and _is_reparse_point(ancestor):
            raise FolderPathError("SYMLINK_ESCAPE")

    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise FolderPathError("FOLDER_NOT_FOUND") from error
    if resolved.parent == resolved:
        raise FolderPathError("PROTECTED_PATH")
    if not resolved.is_dir():
        raise FolderPathError("NOT_A_DIRECTORY")
    for ancestor in (resolved, *resolved.parents):
        if _is_reparse_point(ancestor):
            raise FolderPathError("SYMLINK_ESCAPE")
    if _is_protected(resolved):
        raise FolderPathError("PROTECTED_PATH")
    if not policy.contains(resolved):
        raise FolderPathError("PATH_OUTSIDE_ALLOWED_ROOT")
    return resolved


__all__ = [
    "MAX_FOLDER_PATH_LENGTH",
    "FolderPathError",
    "FolderPathPolicy",
    "default_folder_policy",
    "resolve_import_root",
]
