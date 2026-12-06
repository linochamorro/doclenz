"""Confinamiento canónico de la carpeta de importación (`RF-02b`, PRE-01/PRE-02).

La ruta suministrada por el cliente nunca se usa directamente: se rechazan formas
UNC/dispositivo y unidad alternativa, se resuelve con ``resolve(strict=True)``, se
comprueba que no hay reparse points en el camino y se exige que el resultado quede
dentro de una allowlist y fuera de las zonas protegidas del sistema operativo.

``CA-07`` amplía esa allowlist con las carpetas estándar del usuario y con las
carpetas elegidas explícitamente en el selector nativo local. El registro de
selecciones es acotado y vive solo en memoria del proceso; nunca relaja las
barreras de ``resolve_import_root``.
"""

from __future__ import annotations

import os
import re
import threading
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from app.adapters.storage.local_quota import _is_reparse_point, _path_is_within

MAX_FOLDER_PATH_LENGTH = 2048
PICKED_ROOTS_LIMIT = 32

_DRIVE_RELATIVE = re.compile(r"^[A-Za-z]:(?![\\/])")
_ALTERNATE_STREAM = re.compile(r"^[A-Za-z]:[\\/].*:")
_UNC_OR_DEVICE_PREFIX = ("\\\\", "//")
_STANDARD_FOLDER_NAMES = ("Desktop", "Escritorio", "Documents", "Downloads")
_ONEDRIVE_ENV_NAMES = ("OneDrive", "OneDriveConsumer", "OneDriveCommercial")

_PICKED_ROOTS: deque[Path] = deque(maxlen=PICKED_ROOTS_LIMIT)
_PICKED_ROOTS_LOCK = threading.Lock()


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


def _user_home() -> Path:
    """Punto de corte estable para pruebas del directorio personal."""

    return Path.home()


def _add_existing_directory(roots: list[Path], candidate: Path) -> None:
    try:
        resolved = candidate.expanduser().resolve(strict=True)
    except (OSError, RuntimeError):
        return
    if resolved.parent == resolved or not resolved.is_dir():
        return
    if resolved not in roots:
        roots.append(resolved)


def _standard_user_roots(home: Path) -> list[Path]:
    roots: list[Path] = [home]
    roots.extend(home / name for name in _STANDARD_FOLDER_NAMES)
    roots.extend(
        Path(value)
        for name in _ONEDRIVE_ENV_NAMES
        if (value := os.environ.get(name))
    )
    return roots


def _configured_roots() -> list[Path]:
    configured = os.environ.get("DOCLENZ_IMPORT_ALLOWED_ROOTS", "")
    return [Path(part.strip()) for part in configured.split(os.pathsep) if part.strip()]


def picked_roots() -> tuple[Path, ...]:
    """Copia estable de las raíces autorizadas por el selector nativo."""

    with _PICKED_ROOTS_LOCK:
        return tuple(_PICKED_ROOTS)


def reset_picked_roots() -> None:
    """Limpia el registro en memoria (pruebas y cierre de sesión local)."""

    with _PICKED_ROOTS_LOCK:
        _PICKED_ROOTS.clear()


def default_folder_policy() -> FolderPathPolicy:
    """Allowlist con home, carpetas estándar del usuario y selecciones nativas."""

    roots: list[Path] = []
    for candidate in _configured_roots():
        _add_existing_directory(roots, candidate)
    home = _user_home()
    for candidate in _standard_user_roots(home):
        _add_existing_directory(roots, candidate)
    for candidate in picked_roots():
        _add_existing_directory(roots, candidate)
    if not roots:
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


def _validate_candidate(folder_path: str) -> Path:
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
    return resolved


def register_picked_root(folder_path: str) -> Path:
    """Autoriza en memoria una carpeta elegida por el usuario tras validarla.

    La validación es la misma que exige ``resolve_import_root`` salvo la
    pertenencia a la allowlist (la carpeta se está añadiendo). Se rechazan
    raíces de disco, UNC, rutas protegidas y enlaces/reparse points.
    """

    resolved = _validate_candidate(folder_path)
    with _PICKED_ROOTS_LOCK:
        try:
            _PICKED_ROOTS.remove(resolved)
        except ValueError:
            pass
        _PICKED_ROOTS.append(resolved)
    return resolved


def resolve_import_root(folder_path: str, policy: FolderPathPolicy) -> Path:
    """Devuelve la raíz real y confinada, o lanza ``FolderPathError`` con código estable."""
    resolved = _validate_candidate(folder_path)
    if not policy.contains(resolved):
        raise FolderPathError("PATH_OUTSIDE_ALLOWED_ROOT")
    return resolved


__all__ = [
    "MAX_FOLDER_PATH_LENGTH",
    "PICKED_ROOTS_LIMIT",
    "FolderPathError",
    "FolderPathPolicy",
    "default_folder_policy",
    "picked_roots",
    "register_picked_root",
    "reset_picked_roots",
    "resolve_import_root",
]
