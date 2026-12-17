"""Genera el ZIP de actualización y el instalador Windows de DocLenz."""

# ruff: noqa: N999 -- nombre del script fijado por el contrato de tarea.

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tomllib
import zipfile
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIRNAME = "dist-releases"
UPDATE_FORMAT_VERSION = 1
UPDATE_APP_NAME = "doclenz"
MANIFEST_NAME = "manifest.json"

_UPDATE_EXACT = (
    "VERSION",
    "backend/alembic.ini",
    "backend/pyproject.toml",
    "backend/uv.lock",
    ".env.example",
)
_UPDATE_PREFIXES = (
    "backend/app/",
    "backend/alembic/",
    "frontend/dist/",
    "tools/dist/",
)
# Bajo `tools/dist/` estos archivos solo pertenecen al instalador exterior o al
# desarrollo local; nunca se empaquetan en el payload de actualización.
_UPDATE_EXCLUDED_DIST_BASENAMES = frozenset(
    {
        "generar-release.bat",
        "instalar-doclenz.bat",
        "install-doclenz.ps1",
    }
)

# Puente de compatibilidad para instalaciones legadas v1.0.2: su actualizador
# valida con la whitelist histórica (7 exactos + 3 prefijos) y ejecuta el worker
# ya instalado, por lo que un release con scripts nuevos no puede entrar directo.
LEGACY_V1_0_2_WHITELIST_EXACT = frozenset(
    {
        "VERSION",
        "backend/alembic.ini",
        "backend/pyproject.toml",
        "backend/uv.lock",
        ".env.example",
        "tools/dist/Iniciar-DocLenz.bat",
        "tools/dist/apply-update.ps1",
    }
)
LEGACY_V1_0_2_WHITELIST_PREFIXES = (
    "backend/app/",
    "backend/alembic/",
    "frontend/dist/",
)
LEGACY_BRIDGE_VERSION = "1.0.2"
LEGACY_BRIDGE_PAYLOAD_FILES = (
    "backend/app/modules/settings/updater.py",
    "tools/dist/apply-update.ps1",
    "tools/dist/Iniciar-DocLenz.bat",
)
_PROHIBITED_SEGMENTS = frozenset(
    {
        "data",
        ".backups",
        ".git",
        ".venv",
        "node_modules",
        "tests",
        "reports",
        "temporary",
        ".agents",
        ".pi",
        "imp",
        "imp2",
    }
)
_PROHIBITED_SUFFIXES = (".db", ".sqlite", ".sqlite3", ".sqlite-wal", ".sqlite-shm")
_VERSION_PATTERN = re.compile(r"^[0-9A-Za-z][0-9A-Za-z._+-]{0,63}$")


class ReleaseError(RuntimeError):
    """Error de empaquetado o de la guardia de archivos prohibidos."""


def _is_prohibited(path: str) -> bool:
    lower = path.replace("\\", "/").lower()
    if lower == MANIFEST_NAME:
        return False
    if lower == "tools/dist/generar-release.bat":
        return True
    if lower == ".env" or (lower.startswith(".env.") and lower != ".env.example"):
        return True
    parts = lower.split("/")
    if any(
        part == ".env" or (part.startswith(".env.") and part != ".env.example")
        for part in parts
    ):
        return True
    if any(part in _PROHIBITED_SEGMENTS for part in parts):
        return True
    if any(parts[index] == "docs" and parts[index + 1] == "sdd" for index in range(len(parts) - 1)):
        return True
    name = parts[-1]
    return name.endswith(_PROHIBITED_SUFFIXES) or ".sqlite" in name


def validate_release_entries(entries: Iterable[str]) -> None:
    """Aborta si alguna entrada del paquete toca archivos prohibidos o inseguros."""

    for entry in entries:
        if not isinstance(entry, str) or not entry or "\x00" in entry:
            raise ReleaseError("Entrada de paquete vacía o inválida")
        normalized = entry.replace("\\", "/")
        if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
            raise ReleaseError("Entrada de paquete con ruta absoluta")
        if any(part in {"", ".", ".."} for part in normalized.split("/")):
            raise ReleaseError("Entrada de paquete con traversal")
        if _is_prohibited(normalized):
            raise ReleaseError(f"Archivo prohibido detectado: {normalized}")


def _is_excluded_update_path(relative: str) -> bool:
    normalized = relative.replace("\\", "/").lower()
    if not normalized.startswith("tools/dist/"):
        return False
    return normalized.rsplit("/", 1)[-1] in _UPDATE_EXCLUDED_DIST_BASENAMES


def _is_whitelisted_update_path(relative: str) -> bool:
    if _is_excluded_update_path(relative):
        return False
    if relative in _UPDATE_EXACT:
        return True
    return any(relative.startswith(prefix) for prefix in _UPDATE_PREFIXES)


def _validate_source_versions(root: Path) -> str:
    """Verifica que VERSION, pyproject, uv.lock y package.json coincidan."""

    try:
        root_version = (root / "VERSION").read_text(encoding="utf-8").strip()
    except OSError as error:
        raise ReleaseError("No se encontró VERSION en la raíz de origen") from error
    if not root_version:
        raise ReleaseError("VERSION está vacío en la raíz de origen")

    try:
        pyproject = tomllib.loads(
            (root / "backend" / "pyproject.toml").read_text(encoding="utf-8")
        )
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise ReleaseError("No se pudo leer backend/pyproject.toml") from error
    project = pyproject.get("project")
    pyproject_version = project.get("version") if isinstance(project, dict) else None
    if pyproject_version != root_version:
        raise ReleaseError("Versión de backend/pyproject.toml desincronizada con VERSION")

    try:
        lock = tomllib.loads((root / "backend" / "uv.lock").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise ReleaseError("No se pudo leer backend/uv.lock") from error
    packages = lock.get("package")
    lock_version: str | None = None
    if isinstance(packages, list):
        for item in packages:
            if isinstance(item, dict) and item.get("name") == UPDATE_APP_NAME + "-backend":
                raw_version = item.get("version")
                if isinstance(raw_version, str):
                    lock_version = raw_version
                break
    if lock_version != root_version:
        raise ReleaseError(
            "Versión de backend/uv.lock (doclenz-backend) desincronizada con VERSION"
        )

    try:
        package = json.loads(
            (root / "frontend" / "package.json").read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError) as error:
        raise ReleaseError("No se pudo leer frontend/package.json") from error
    package_version = package.get("version") if isinstance(package, dict) else None
    if package_version != root_version:
        raise ReleaseError("Versión de frontend/package.json desincronizada con VERSION")
    return root_version


def _is_link_or_reparse(path: Path) -> bool:
    try:
        if path.is_symlink():
            return True
        is_junction = getattr(path, "is_junction", None)
        if callable(is_junction) and is_junction():
            return True
        info = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(info.st_mode):
        return True
    attributes = getattr(info, "st_file_attributes", 0)
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return bool(attributes & reparse_flag)


def _assert_within_source_root(root: Path, candidate: Path, relative: str) -> Path:
    try:
        resolved = candidate.resolve(strict=True)
    except OSError as error:
        raise ReleaseError(f"Ruta inaccesible en el paquete: {relative}") from error
    if not resolved.is_relative_to(root):
        raise ReleaseError(f"Ruta fuera de la raíz de origen: {relative}")
    return resolved


def _resolve_safe_source_file(
    root: Path, relative: str, *, missing_message: str
) -> Path:
    current = root
    for part in relative.split("/"):
        current = current / part
        if _is_link_or_reparse(current):
            raise ReleaseError(f"Enlace o junction no permitido en el paquete: {relative}")
    if not current.is_file():
        raise ReleaseError(missing_message)
    resolved = _assert_within_source_root(root, current, relative)
    if not resolved.is_file():
        raise ReleaseError(missing_message)
    return current


def _walk_whitelisted_directory(
    root: Path,
    directory: Path,
    relative_dir: str,
    collected: dict[str, Path],
) -> None:
    try:
        with os.scandir(directory) as iterator:
            entries = sorted(iterator, key=lambda entry: entry.name)
    except OSError as error:
        raise ReleaseError(f"No se pudo leer el directorio del paquete: {relative_dir}") from error
    for entry in entries:
        entry_path = Path(entry.path)
        relative = f"{relative_dir}/{entry.name}"
        if _is_link_or_reparse(entry_path):
            raise ReleaseError(f"Enlace o junction no permitido en el paquete: {relative}")
        try:
            if entry.is_symlink():
                raise ReleaseError(f"Enlace o junction no permitido en el paquete: {relative}")
            resolved = entry_path.resolve(strict=True)
            is_dir = entry.is_dir(follow_symlinks=False)
            is_file = entry.is_file(follow_symlinks=False)
        except ReleaseError:
            raise
        except OSError as error:
            raise ReleaseError(f"Ruta inaccesible en el paquete: {relative}") from error
        if not resolved.is_relative_to(root):
            raise ReleaseError(f"Ruta fuera de la raíz de origen: {relative}")
        if is_dir:
            if entry.name == "__pycache__":
                continue
            _walk_whitelisted_directory(root, entry_path, relative, collected)
        elif is_file:
            if entry_path.suffix in {".pyc", ".pyo"}:
                continue
            if _is_excluded_update_path(relative):
                continue
            validate_release_entries([relative])
            if not _is_whitelisted_update_path(relative):
                raise ReleaseError(f"Archivo fuera de la lista blanca: {relative}")
            collected[relative] = entry_path
        else:
            raise ReleaseError(f"Entrada no permitida en el paquete: {relative}")


def _collect_update_files(source_root: Path) -> list[tuple[str, Path]]:
    try:
        root = source_root.resolve(strict=True)
    except OSError as error:
        raise ReleaseError("La raíz de origen no existe o no es accesible") from error
    if not root.is_dir():
        raise ReleaseError("La raíz de origen no es un directorio")
    collected: dict[str, Path] = {}
    for relative in _UPDATE_EXACT:
        candidate = _resolve_safe_source_file(
            root,
            relative,
            missing_message=f"Falta archivo requerido: {relative}",
        )
        validate_release_entries([relative])
        collected[relative] = candidate
    for prefix in _UPDATE_PREFIXES:
        relative_base = prefix.rstrip("/")
        base = root / relative_base
        current = root
        for part in relative_base.split("/"):
            current = current / part
            if _is_link_or_reparse(current):
                raise ReleaseError(
                    f"Enlace o junction no permitido en el paquete: {relative_base}"
                )
        if not base.is_dir():
            raise ReleaseError(f"Falta directorio requerido: {prefix}")
        resolved_base = _assert_within_source_root(root, base, relative_base)
        if not resolved_base.is_dir():
            raise ReleaseError(f"Falta directorio requerido: {prefix}")
        _walk_whitelisted_directory(root, base, relative_base, collected)
    return [(relative, collected[relative]) for relative in sorted(collected)]


def _hash_file(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def _manifest_bytes(version: str, files: list[dict[str, Any]]) -> bytes:
    manifest = {
        "format_version": UPDATE_FORMAT_VERSION,
        "app": UPDATE_APP_NAME,
        "version": version,
        "built_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "files": files,
    }
    return (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode(
        "utf-8"
    )


def _verify_update_zip(update_zip: Path) -> None:
    with zipfile.ZipFile(update_zip) as archive:
        names = archive.namelist()
        validate_release_entries(names)
        if MANIFEST_NAME not in names:
            raise ReleaseError("El ZIP de actualización no contiene manifest.json")
        manifest = json.loads(archive.read(MANIFEST_NAME).decode("utf-8"))
        raw_files = manifest.get("files")
        if not isinstance(raw_files, list):
            raise ReleaseError("Manifiesto sin lista de archivos")
        listed: dict[str, dict[str, Any]] = {}
        for item in raw_files:
            if not isinstance(item, dict) or not isinstance(item.get("path"), str):
                raise ReleaseError("Entrada de manifiesto inválida")
            path = item["path"]
            if path in listed or path == MANIFEST_NAME:
                raise ReleaseError("Manifiesto con rutas duplicadas o manifiesto listado")
            listed[path] = item
        file_names = set(names) - {MANIFEST_NAME}
        if set(listed) != file_names:
            raise ReleaseError("El manifiesto no coincide con las entradas del ZIP")
        for path, item in listed.items():
            content = archive.read(path)
            if item.get("size") != len(content):
                raise ReleaseError("Tamaño de archivo no coincide con el manifiesto")
            if item.get("sha256") != hashlib.sha256(content).hexdigest():
                raise ReleaseError("SHA-256 de archivo no coincide con el manifiesto")


def _run_frontend_build(source_root: Path) -> None:
    executable = shutil.which("pnpm")
    if executable is None:
        raise ReleaseError("pnpm no está disponible; usa --skip-build")
    command = [executable, "--dir", "frontend", "build"]
    if os.name == "nt" and Path(executable).suffix.lower() in {".cmd", ".bat"}:
        command = ["cmd.exe", "/d", "/c", executable, "--dir", "frontend", "build"]
    result = subprocess.run(command, cwd=source_root, check=False)
    if result.returncode != 0:
        raise ReleaseError("La compilación de frontend falló")


def _write_update_zip(
    source_root: Path, output_dir: Path, version: str
) -> Path:
    files = _collect_update_files(source_root)
    generated_contents = {"VERSION": f"{version}\n".encode()}
    manifest_files: list[dict[str, Any]] = []
    for relative, path in files:
        generated = generated_contents.get(relative)
        if generated is not None:
            sha256 = hashlib.sha256(generated).hexdigest()
            size = len(generated)
        else:
            sha256, size = _hash_file(path)
        manifest_files.append({"path": relative, "sha256": sha256, "size": size})
    update_zip = output_dir / f"doclenz-update-v{version}.zip"
    temporary = output_dir / f".doclenz-update-v{version}.{uuid4().hex}.tmp"
    try:
        with zipfile.ZipFile(
            temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as archive:
            archive.writestr(MANIFEST_NAME, _manifest_bytes(version, manifest_files))
            for relative, path in files:
                generated = generated_contents.get(relative)
                if generated is not None:
                    archive.writestr(relative, generated)
                else:
                    archive.write(path, arcname=relative)
        _verify_update_zip(temporary)
        os.replace(temporary, update_zip)
    except Exception:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return update_zip


def build_legacy_bridge(
    *,
    source_root: Path | str = PROJECT_ROOT,
    output_dir: Path | str | None = None,
) -> dict[str, str]:
    """Genera el puente compatible con instalaciones v1.0.2 (`1.0.2 → 1.0.2`).

    Solo incluye archivos de la whitelist histórica de v1.0.2: actualiza el
    `updater.py` (whitelist 9+3), el worker `apply-update.ps1` y el lanzador
    oculto. Tras aplicarlo y reiniciar, el paquete completo `v1.0.3` ya puede
    inspeccionarse y aplicarse con el worker nuevo.
    """

    root = Path(source_root).resolve()
    if not root.is_dir():
        raise ReleaseError("La raíz de origen no existe o no es accesible")
    destination = (
        Path(output_dir).resolve()
        if output_dir is not None
        else root / DEFAULT_OUTPUT_DIRNAME
    )
    destination.mkdir(parents=True, exist_ok=True)
    resolved_files: list[tuple[str, Path]] = []
    for relative in LEGACY_BRIDGE_PAYLOAD_FILES:
        if not (
            relative in LEGACY_V1_0_2_WHITELIST_EXACT
            or relative.startswith(LEGACY_V1_0_2_WHITELIST_PREFIXES)
        ):
            raise ReleaseError(f"Archivo de puente fuera de la whitelist v1.0.2: {relative}")
        validate_release_entries([relative])
        resolved_files.append(
            (
                relative,
                _resolve_safe_source_file(
                    root,
                    relative,
                    missing_message=f"Falta archivo requerido para el puente: {relative}",
                ),
            )
        )
    entries = [*resolved_files, ("VERSION", root / "VERSION")]
    generated_contents = {"VERSION": f"{LEGACY_BRIDGE_VERSION}\n".encode()}
    manifest_files: list[dict[str, Any]] = []
    for relative, path in sorted(entries, key=lambda item: item[0]):
        generated = generated_contents.get(relative)
        if generated is not None:
            sha256 = hashlib.sha256(generated).hexdigest()
            size = len(generated)
        else:
            sha256, size = _hash_file(path)
        manifest_files.append({"path": relative, "sha256": sha256, "size": size})
    bridge_name = f"doclenz-update-v{LEGACY_BRIDGE_VERSION}-bridge.zip"
    bridge_zip = destination / bridge_name
    temporary = destination / (
        f".doclenz-update-v{LEGACY_BRIDGE_VERSION}-bridge.{uuid4().hex}.tmp"
    )
    try:
        with zipfile.ZipFile(
            temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as archive:
            archive.writestr(
                MANIFEST_NAME, _manifest_bytes(LEGACY_BRIDGE_VERSION, manifest_files)
            )
            for relative, path in sorted(entries, key=lambda item: item[0]):
                generated = generated_contents.get(relative)
                if generated is not None:
                    archive.writestr(relative, generated)
                else:
                    archive.write(path, arcname=relative)
        _verify_update_zip(temporary)
        with zipfile.ZipFile(temporary) as written:
            if written.read("VERSION") != generated_contents["VERSION"]:
                raise ReleaseError("VERSION del puente no coincide con su versión")
        os.replace(temporary, bridge_zip)
    except Exception:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return {"version": LEGACY_BRIDGE_VERSION, "bridge_zip": bridge_name}


def _write_installer_zip(
    source_root: Path, output_dir: Path, version: str, update_zip: Path
) -> Path:
    installer_sources = [
        ("Instalar-DocLenz.bat", "tools/dist/Instalar-DocLenz.bat"),
        ("scripts/install-doclenz.ps1", "tools/dist/install-doclenz.ps1"),
        ("README-INSTALACION.txt", "tools/dist/README-INSTALACION.txt"),
    ]
    entries = [arcname for arcname, _ in installer_sources] + [update_zip.name]
    validate_release_entries(entries)
    try:
        installer_root = source_root.resolve(strict=True)
    except OSError as error:
        raise ReleaseError("La raíz de origen no existe o no es accesible") from error
    installer_paths: dict[str, Path] = {}
    for _, relative in installer_sources:
        installer_paths[relative] = _resolve_safe_source_file(
            installer_root,
            relative,
            missing_message=f"Falta archivo de instalador: {relative}",
        )
    installer_zip = output_dir / f"doclenz-installer-v{version}.zip"
    temporary = output_dir / f".doclenz-installer-v{version}.{uuid4().hex}.tmp"
    expected_payload = update_zip.read_bytes()
    try:
        with zipfile.ZipFile(
            temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
        ) as archive:
            for arcname, relative in installer_sources:
                archive.write(installer_paths[relative], arcname=arcname)
            archive.write(update_zip, arcname=update_zip.name)
        with zipfile.ZipFile(temporary) as written:
            names = written.namelist()
            validate_release_entries(names)
            if set(names) != set(entries):
                raise ReleaseError("El instalador no contiene exactamente las entradas esperadas")
            if written.read(update_zip.name) != expected_payload:
                raise ReleaseError("El payload embebido del instalador no coincide")
        os.replace(temporary, installer_zip)
    except Exception:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return installer_zip


def build_release(
    *,
    source_root: Path | str = PROJECT_ROOT,
    output_dir: Path | str | None = None,
    version: str | None = None,
    skip_build: bool = False,
) -> dict[str, str]:
    """Construye `doclenz-update` y `doclenz-installer` en `output_dir`."""

    root = Path(source_root).resolve()
    destination = (
        Path(output_dir).resolve()
        if output_dir is not None
        else root / DEFAULT_OUTPUT_DIRNAME
    )
    source_version = _validate_source_versions(root)
    if version is None:
        resolved_version = source_version
    else:
        resolved_version = version.strip()
    if not _VERSION_PATTERN.fullmatch(resolved_version):
        raise ReleaseError("Versión de release inválida")
    if not skip_build:
        _run_frontend_build(root)
    destination.mkdir(parents=True, exist_ok=True)
    update_zip = _write_update_zip(root, destination, resolved_version)
    installer_zip = _write_installer_zip(root, destination, resolved_version, update_zip)
    return {
        "version": resolved_version,
        "update_zip": update_zip.name,
        "installer_zip": installer_zip.name,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Genera los paquetes de DocLenz.")
    parser.add_argument("--version", default=None, help="versión de release (por defecto VERSION)")
    parser.add_argument(
        "--skip-build",
        action="store_true",
        help="no ejecuta pnpm --dir frontend build",
    )
    parser.add_argument(
        "--output-dir",
        default=str(PROJECT_ROOT / DEFAULT_OUTPUT_DIRNAME),
        help="directorio de salida (por defecto dist-releases/)",
    )
    parser.add_argument(
        "--legacy-bridge",
        action="store_true",
        help="genera solo el puente compatible con instalaciones v1.0.2",
    )
    args = parser.parse_args(argv)
    if args.legacy_bridge:
        bridge_result = build_legacy_bridge(
            source_root=PROJECT_ROOT,
            output_dir=args.output_dir,
        )
        print(f"bridge: {bridge_result['bridge_zip']}")
        return 0
    result = build_release(
        source_root=PROJECT_ROOT,
        output_dir=args.output_dir,
        version=args.version,
        skip_build=args.skip_build,
    )
    print(f"update: {result['update_zip']}")
    print(f"installer: {result['installer_zip']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
