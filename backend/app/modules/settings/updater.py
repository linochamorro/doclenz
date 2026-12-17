"""Actualización local segura desde ZIP (`P-05-IMP20`, CA-04).

Valida el archivo contra un manifiesto exacto con SHA-256 real, bloquea rutas
protegidas y aplica los archivos de forma transaccional con rollback.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
import zipfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from sqlalchemy.orm import Session

from app.adapters.storage.local_quota import (
    LocalQuotaStorageAdapter,
    _is_reparse_point,
)
from app.core.version import APP_VERSION
from app.modules.settings.backup import create_local_backup

PROJECT_ROOT = Path(__file__).resolve().parents[4]
UPDATE_STAGING_DIRNAME = ".update-staging"
UPDATE_STATUS_FILENAME = ".update-status.json"
UPDATE_MANIFEST_FILENAME = "manifest.json"
UPDATE_FORMAT_VERSION = 1
UPDATE_APP_NAME = "doclenz"
UpdateStatusValue = Literal["applied", "restarting", "failed"]
UPDATE_STATUSES = frozenset({"applied", "restarting", "failed"})

MAX_UPDATE_ARCHIVE_BYTES = 150 * 1024 * 1024
MAX_UPDATE_UNCOMPRESSED_BYTES = 400 * 1024 * 1024
MAX_UPDATE_ENTRIES = 10_000
MAX_UPDATE_ENTRY_BYTES = 100 * 1024 * 1024
MAX_UPDATE_COMPRESSION_RATIO = 100
MIN_RATIO_CHECK_BYTES = 64 * 1024
MAX_UPDATE_MANIFEST_BYTES = 4 * 1024 * 1024
MAX_VERSION_FILE_BYTES = 1024
SHUTDOWN_DELAY_SECONDS = 0.75
SHUTDOWN_WATCHDOG_SECONDS = 1.5

_VERSION_PATTERN = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
_WINDOWS_DRIVE_PATTERN = re.compile(r"^[A-Za-z]:")
_WINDOWS_INVALID_CHARS = frozenset('<>:"|?*')

UPDATE_WHITELIST_EXACT = frozenset(
    {
        "VERSION",
        "backend/alembic.ini",
        "backend/pyproject.toml",
        "backend/uv.lock",
        ".env.example",
    }
)
UPDATE_WHITELIST_PREFIXES = (
    "backend/app/",
    "backend/alembic/",
    "frontend/dist/",
    "tools/dist/",
)
# El generador de releases solo es una herramienta local de desarrollo y nunca
# debe viajar ni aplicarse en instalaciones finales (comparación sin distinguir
# mayúsculas/minúsculas).
_EXCLUDED_UPDATE_PATHS = frozenset({"tools/dist/generar-release.bat"})
_PROTECTED_SEGMENTS = frozenset(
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


class UpdateError(ValueError):
    """Error de actualización con código estable y sin detalles internos."""

    def __init__(self, code: str, *, status_code: int = 422) -> None:
        super().__init__(code)
        self.code = code
        self.status_code = status_code


@dataclass(frozen=True, slots=True)
class UpdateFileSpec:
    path: str
    sha256: str
    size: int


@dataclass(frozen=True, slots=True)
class ValidatedUpdate:
    current_version: str
    target_version: str
    files: tuple[UpdateFileSpec, ...]
    total_bytes: int

    @property
    def file_count(self) -> int:
        return len(self.files)

    @property
    def is_same_version(self) -> bool:
        return self.target_version == self.current_version

    @property
    def is_downgrade(self) -> bool:
        target = _parse_version(self.target_version)
        current = _parse_version(self.current_version)
        if target is None or current is None:
            return False
        return target < current

    def inspection_payload(self) -> dict[str, object]:
        return {
            "valid": True,
            "current_version": self.current_version,
            "target_version": self.target_version,
            "file_count": self.file_count,
            "total_bytes": self.total_bytes,
            "sha256_verified": True,
            "is_same_version": self.is_same_version,
            "is_downgrade": self.is_downgrade,
        }


@dataclass(frozen=True, slots=True)
class UpdateApplyOutcome:
    status: Literal["applied", "restarting"]
    previous_version: str
    target_version: str
    backup_created: bool
    restart_required: bool


def _parse_version(value: str) -> tuple[int, int, int] | None:
    if not _VERSION_PATTERN.fullmatch(value):
        return None
    core = value.split("-", 1)[0].split("+", 1)[0]
    parts = core.split(".")
    if len(parts) != 3:
        return None
    return (int(parts[0]), int(parts[1]), int(parts[2]))


def _is_protected_path(path: str) -> bool:
    lower = path.lower()
    if lower == "manifest.json":
        return False
    if lower == ".env" or (lower.startswith(".env.") and lower != ".env.example"):
        return True
    if lower.startswith(".env/"):
        return True
    parts = lower.split("/")
    if any(
        part == ".env" or (part.startswith(".env.") and part != ".env.example")
        for part in parts
    ):
        return True
    if any(part in _PROTECTED_SEGMENTS for part in parts):
        return True
    if any(parts[index] == "docs" and parts[index + 1] == "sdd" for index in range(len(parts) - 1)):
        return True
    name = parts[-1]
    if name.endswith(".db") or ".sqlite" in name:
        return True
    return False


def _is_excluded_update_path(path: str) -> bool:
    return path.replace("\\", "/").lower() in _EXCLUDED_UPDATE_PATHS


def _is_whitelisted_path(path: str) -> bool:
    if path in UPDATE_WHITELIST_EXACT:
        return True
    if _is_excluded_update_path(path):
        return False
    return any(path.startswith(prefix) for prefix in UPDATE_WHITELIST_PREFIXES)


def _validate_safe_path(path: str) -> None:
    if not path or "\x00" in path or "\\" in path:
        raise UpdateError("INVALID_UPDATE_ARCHIVE")
    if path.startswith("/") or _WINDOWS_DRIVE_PATTERN.match(path):
        raise UpdateError("INVALID_UPDATE_ARCHIVE")
    if path.endswith("/"):
        raise UpdateError("INVALID_UPDATE_ARCHIVE")
    for segment in path.split("/"):
        if segment in {"", ".", ".."}:
            raise UpdateError("INVALID_UPDATE_ARCHIVE")
        if segment.endswith((".", " ")):
            raise UpdateError("INVALID_UPDATE_ARCHIVE")
        if any(character in _WINDOWS_INVALID_CHARS or ord(character) < 32 for character in segment):
            raise UpdateError("INVALID_UPDATE_ARCHIVE")


def _is_link_entry(info: zipfile.ZipInfo) -> bool:
    mode = info.external_attr >> 16
    return stat.S_ISLNK(mode) != 0


def _validate_zip_metadata(
    archive: zipfile.ZipFile,
) -> tuple[dict[str, zipfile.ZipInfo], zipfile.ZipInfo]:
    infos = archive.infolist()
    if len(infos) > MAX_UPDATE_ENTRIES:
        raise UpdateError("UPDATE_TOO_LARGE")
    seen: set[str] = set()
    file_entries: dict[str, zipfile.ZipInfo] = {}
    manifest_info: zipfile.ZipInfo | None = None
    total_declared = 0
    for info in infos:
        raw_name = info.filename
        if not isinstance(raw_name, str) or "\x00" in raw_name:
            raise UpdateError("INVALID_UPDATE_ARCHIVE")
        if _is_link_entry(info):
            raise UpdateError("INVALID_UPDATE_ARCHIVE")
        if raw_name in seen:
            raise UpdateError("INVALID_UPDATE_ARCHIVE")
        seen.add(raw_name)
        is_directory = raw_name.endswith("/")
        clean_name = raw_name[:-1] if is_directory else raw_name
        if is_directory:
            if not clean_name or "\\" in clean_name or clean_name.startswith("/"):
                raise UpdateError("INVALID_UPDATE_ARCHIVE")
            if _WINDOWS_DRIVE_PATTERN.match(clean_name):
                raise UpdateError("INVALID_UPDATE_ARCHIVE")
            for segment in clean_name.split("/"):
                if segment in {"", ".", ".."}:
                    raise UpdateError("INVALID_UPDATE_ARCHIVE")
            if _is_protected_path(clean_name):
                raise UpdateError("UPDATE_PROTECTED_PATH")
            continue
        _validate_safe_path(clean_name)
        if _is_protected_path(clean_name):
            raise UpdateError("UPDATE_PROTECTED_PATH")
        if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            raise UpdateError("INVALID_UPDATE_ARCHIVE")
        if info.file_size > MAX_UPDATE_ENTRY_BYTES:
            raise UpdateError("UPDATE_TOO_LARGE")
        total_declared += info.file_size
        if total_declared > MAX_UPDATE_UNCOMPRESSED_BYTES:
            raise UpdateError("UPDATE_TOO_LARGE")
        if (
            info.file_size > MIN_RATIO_CHECK_BYTES
            and info.file_size / max(info.compress_size, 1) > MAX_UPDATE_COMPRESSION_RATIO
        ):
            raise UpdateError("UPDATE_TOO_LARGE")
        if clean_name == UPDATE_MANIFEST_FILENAME:
            if manifest_info is not None:
                raise UpdateError("INVALID_UPDATE_ARCHIVE")
            manifest_info = info
        else:
            if not _is_whitelisted_path(clean_name):
                raise UpdateError("INVALID_UPDATE_ARCHIVE")
            file_entries[clean_name] = info
    if manifest_info is None:
        raise UpdateError("UPDATE_MANIFEST_INVALID")
    return file_entries, manifest_info


def _read_manifest(archive: zipfile.ZipFile, info: zipfile.ZipInfo) -> dict[str, Any]:
    if info.file_size > MAX_UPDATE_MANIFEST_BYTES:
        raise UpdateError("UPDATE_MANIFEST_INVALID")
    try:
        with archive.open(info) as stream:
            raw = stream.read(MAX_UPDATE_MANIFEST_BYTES + 1)
    except (OSError, zipfile.BadZipFile) as error:
        raise UpdateError("INVALID_UPDATE_ARCHIVE") from error
    if len(raw) > MAX_UPDATE_MANIFEST_BYTES:
        raise UpdateError("UPDATE_MANIFEST_INVALID")
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise UpdateError("UPDATE_MANIFEST_INVALID") from error
    if not isinstance(value, dict):
        raise UpdateError("UPDATE_MANIFEST_INVALID")
    return value


def _manifest_files(manifest: dict[str, Any]) -> dict[str, UpdateFileSpec]:
    format_version = manifest.get("format_version")
    if isinstance(format_version, bool) or format_version != UPDATE_FORMAT_VERSION:
        raise UpdateError("UPDATE_MANIFEST_INVALID")
    if manifest.get("app") != UPDATE_APP_NAME:
        raise UpdateError("UPDATE_MANIFEST_INVALID")
    version = manifest.get("version")
    if not isinstance(version, str) or _parse_version(version) is None:
        raise UpdateError("UPDATE_MANIFEST_INVALID")
    built_at = manifest.get("built_at")
    if built_at is not None and not isinstance(built_at, str):
        raise UpdateError("UPDATE_MANIFEST_INVALID")
    raw_files = manifest.get("files")
    if not isinstance(raw_files, list):
        raise UpdateError("UPDATE_MANIFEST_INVALID")
    files: dict[str, UpdateFileSpec] = {}
    for item in raw_files:
        if not isinstance(item, dict):
            raise UpdateError("UPDATE_MANIFEST_INVALID")
        path = item.get("path")
        sha256 = item.get("sha256")
        size = item.get("size")
        if not isinstance(path, str):
            raise UpdateError("UPDATE_MANIFEST_INVALID")
        try:
            _validate_safe_path(path)
        except UpdateError as error:
            raise UpdateError("UPDATE_MANIFEST_INVALID") from error
        if _is_protected_path(path):
            raise UpdateError("UPDATE_PROTECTED_PATH")
        if path == UPDATE_MANIFEST_FILENAME or not _is_whitelisted_path(path):
            raise UpdateError("UPDATE_MANIFEST_INVALID")
        if not isinstance(sha256, str) or not _SHA256_PATTERN.fullmatch(sha256):
            raise UpdateError("UPDATE_MANIFEST_INVALID")
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise UpdateError("UPDATE_MANIFEST_INVALID")
        if path == "VERSION" and size > MAX_VERSION_FILE_BYTES:
            raise UpdateError("UPDATE_MANIFEST_INVALID")
        if path in files:
            raise UpdateError("UPDATE_MANIFEST_INVALID")
        files[path] = UpdateFileSpec(path=path, sha256=sha256, size=size)
    if not files or "VERSION" not in files:
        raise UpdateError("UPDATE_MANIFEST_INVALID")
    return files


def _extract_verified_files(
    archive: zipfile.ZipFile,
    file_entries: dict[str, zipfile.ZipInfo],
    specs: dict[str, UpdateFileSpec],
    extract_dir: Path | None,
    manifest_version: str,
) -> int:
    total_bytes = 0
    extract_root: Path | None = None
    if extract_dir is not None:
        extract_dir.mkdir(parents=True, exist_ok=True)
        extract_root = extract_dir.resolve(strict=True)
        if not extract_root.is_dir() or _is_reparse_point(extract_root):
            raise UpdateError("INVALID_UPDATE_ARCHIVE")
    for path in sorted(file_entries):
        info = file_entries[path]
        spec = specs[path]
        digest = hashlib.sha256()
        size = 0
        version_content = bytearray() if path == "VERSION" else None
        target: Path | None = None
        descriptor: int | None = None
        if extract_root is not None:
            target = extract_root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            resolved_parent = target.parent.resolve(strict=True)
            if not resolved_parent.is_relative_to(extract_root):
                raise UpdateError("INVALID_UPDATE_ARCHIVE")
            flags = (
                os.O_CREAT
                | os.O_EXCL
                | os.O_WRONLY
                | getattr(os, "O_NOFOLLOW", 0)
                | getattr(os, "O_BINARY", 0)
            )
            try:
                descriptor = os.open(target, flags, 0o600)
            except OSError as error:
                raise UpdateError("INVALID_UPDATE_ARCHIVE") from error
        try:
            with archive.open(info) as source:
                output = (
                    os.fdopen(descriptor, "wb", closefd=False)
                    if descriptor is not None
                    else None
                )
                try:
                    while chunk := source.read(1024 * 1024):
                        size += len(chunk)
                        if size > MAX_UPDATE_ENTRY_BYTES:
                            raise UpdateError("UPDATE_TOO_LARGE")
                        if size > spec.size:
                            raise UpdateError("UPDATE_HASH_MISMATCH")
                        digest.update(chunk)
                        if version_content is not None:
                            version_content.extend(chunk)
                        if output is not None:
                            output.write(chunk)
                    if output is not None:
                        output.flush()
                        os.fsync(descriptor)  # type: ignore[arg-type]
                finally:
                    if output is not None:
                        output.close()
        except UpdateError:
            raise
        except (OSError, zipfile.BadZipFile) as error:
            raise UpdateError("INVALID_UPDATE_ARCHIVE") from error
        finally:
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError:
                    pass
        if size != spec.size or digest.hexdigest() != spec.sha256:
            raise UpdateError("UPDATE_HASH_MISMATCH")
        if version_content is not None:
            try:
                version_text = version_content.decode("utf-8")
            except UnicodeDecodeError as error:
                raise UpdateError("UPDATE_MANIFEST_INVALID") from error
            if version_text.strip() != manifest_version:
                raise UpdateError("UPDATE_MANIFEST_INVALID")
        total_bytes += size
        if total_bytes > MAX_UPDATE_UNCOMPRESSED_BYTES:
            raise UpdateError("UPDATE_TOO_LARGE")
    return total_bytes


def validate_update_archive(
    archive_path: Path,
    *,
    current_version: str,
    extract_dir: Path | None = None,
) -> ValidatedUpdate:
    if not archive_path.is_file() or _is_reparse_point(archive_path):
        raise UpdateError("INVALID_UPDATE_ARCHIVE")
    try:
        archive_size = archive_path.stat().st_size
    except OSError as error:
        raise UpdateError("INVALID_UPDATE_ARCHIVE") from error
    if archive_size <= 0:
        raise UpdateError("INVALID_UPDATE_ARCHIVE")
    if archive_size > MAX_UPDATE_ARCHIVE_BYTES:
        raise UpdateError("UPDATE_TOO_LARGE")
    try:
        with zipfile.ZipFile(archive_path) as archive:
            file_entries, manifest_info = _validate_zip_metadata(archive)
            manifest = _read_manifest(archive, manifest_info)
            specs = _manifest_files(manifest)
            if set(specs) != set(file_entries):
                raise UpdateError("UPDATE_MANIFEST_INVALID")
            target_version = str(manifest["version"])
            total_bytes = _extract_verified_files(
                archive, file_entries, specs, extract_dir, target_version
            )
    except UpdateError:
        raise
    except (zipfile.BadZipFile, OSError) as error:
        raise UpdateError("INVALID_UPDATE_ARCHIVE") from error
    return ValidatedUpdate(
        current_version=current_version,
        target_version=target_version,
        files=tuple(specs[path] for path in sorted(specs)),
        total_bytes=total_bytes,
    )


def inspect_update_archive(archive_path: Path, *, current_version: str) -> dict[str, object]:
    validated = validate_update_archive(archive_path, current_version=current_version)
    return validated.inspection_payload()


def read_app_version(app_root: Path) -> str:
    try:
        value = (app_root / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return APP_VERSION
    return value or APP_VERSION


def record_update_status(app_root: Path, status: UpdateStatusValue) -> None:
    if status not in UPDATE_STATUSES:
        return
    payload = json.dumps({"status": status}, separators=(",", ":")).encode("utf-8")
    target = app_root / UPDATE_STATUS_FILENAME
    temp = app_root / f".update-status-{uuid4().hex}.tmp"
    try:
        temp.write_bytes(payload)
        os.replace(temp, target)
    except OSError:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass


def read_update_status(app_root: Path) -> UpdateStatusValue | None:
    try:
        raw = (app_root / UPDATE_STATUS_FILENAME).read_text(encoding="utf-8-sig")
        value = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(value, dict):
        return None
    status = value.get("status")
    if status == "applied" or status == "restarting" or status == "failed":
        return status
    return None


def _ensure_staging_root(app_root: Path) -> Path:
    if not app_root.is_dir():
        raise UpdateError("UPDATE_APPLY_FAILED", status_code=500)
    resolved_root = app_root.resolve(strict=True)
    staging = resolved_root / UPDATE_STAGING_DIRNAME
    if staging.exists():
        if _is_reparse_point(staging) or not staging.is_dir():
            raise UpdateError("UPDATE_APPLY_FAILED", status_code=500)
    else:
        try:
            staging.mkdir(mode=0o700)
        except OSError as error:
            raise UpdateError("UPDATE_APPLY_FAILED", status_code=500) from error
    resolved = staging.resolve(strict=True)
    if resolved.parent != resolved_root:
        raise UpdateError("UPDATE_APPLY_FAILED", status_code=500)
    return resolved


def prepare_update_job(app_root: Path) -> tuple[str, Path]:
    staging_root = _ensure_staging_root(app_root)
    job_id = uuid4().hex
    job_dir = staging_root / job_id
    try:
        job_dir.mkdir(mode=0o700)
    except OSError as error:
        raise UpdateError("UPDATE_APPLY_FAILED", status_code=500) from error
    return job_id, job_dir


def cleanup_update_job(job_dir: Path, *, remove_empty_parent: bool = True) -> None:
    shutil.rmtree(job_dir, ignore_errors=True)
    if remove_empty_parent:
        try:
            job_dir.parent.rmdir()
        except OSError:
            pass


def _place_file(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + f".update-{uuid4().hex}.tmp")
    try:
        with source.open("rb") as source_stream, temporary.open("xb") as target_stream:
            shutil.copyfileobj(source_stream, target_stream, 1024 * 1024)
            target_stream.flush()
            os.fsync(target_stream.fileno())
        os.replace(temporary, target)
    except Exception:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _dotenv_pairs(env_file: Path) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    try:
        lines = env_file.read_text(encoding="utf-8").splitlines()
    except OSError:
        return pairs
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        key = key.strip()
        if not key:
            continue
        pairs.append((key, value.strip().strip('"').strip("'")))
    return pairs


def default_migration_runner(app_root: Path) -> None:
    backend_dir = app_root / "backend"
    if not (backend_dir / "alembic.ini").is_file():
        return
    candidates = [
        backend_dir / ".venv" / "Scripts" / "python.exe",
        backend_dir / ".venv" / "bin" / "python",
    ]
    python = next(
        (candidate for candidate in candidates if candidate.is_file()),
        Path(sys.executable),
    )
    env = os.environ.copy()
    env_file = app_root / ".env"
    if env_file.is_file():
        for key, value in _dotenv_pairs(env_file):
            env.setdefault(key, value)
    result = subprocess.run(
        [str(python), "-m", "alembic", "upgrade", "head"],
        cwd=backend_dir,
        env=env,
        check=False,
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError("alembic upgrade failed")


def _rollback(saved: list[tuple[Path, Path]], created: list[Path]) -> None:
    for target in reversed(created):
        try:
            if target.is_symlink() or target.is_file():
                target.unlink()
        except OSError:
            pass
    for target, backup in reversed(saved):
        try:
            _place_file(backup, target)
        except OSError:
            pass


def apply_staged_update(
    app_root: Path,
    job_dir: Path,
    files: Sequence[UpdateFileSpec | str],
    *,
    migration_runner: Callable[[Path], None] | None = None,
) -> None:
    resolved_root = app_root.resolve(strict=True)
    resolved_job = job_dir.resolve(strict=True)
    payload_dir = resolved_job / "payload"
    previous_dir = resolved_job / "previous"
    previous_dir.mkdir(mode=0o700, exist_ok=True)
    saved: list[tuple[Path, Path]] = []
    created: list[Path] = []
    try:
        for item in files:
            relative = item.path if isinstance(item, UpdateFileSpec) else item
            try:
                _validate_safe_path(relative)
            except UpdateError as error:
                raise UpdateError("UPDATE_APPLY_FAILED", status_code=500) from error
            if _is_protected_path(relative) or not _is_whitelisted_path(relative):
                raise UpdateError("UPDATE_APPLY_FAILED", status_code=500)
            source = payload_dir / relative
            target = resolved_root / relative
            if not source.is_file() or _is_reparse_point(source):
                raise OSError("missing staged payload file")
            if not target.resolve(strict=False).is_relative_to(resolved_root):
                raise OSError("target outside app root")
            if target.exists() or target.is_symlink():
                if _is_reparse_point(target) or not target.is_file():
                    raise OSError("unsafe target")
                backup = previous_dir / relative
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, backup)
                saved.append((target, backup))
            else:
                created.append(target)
            _place_file(source, target)
        runner = migration_runner if migration_runner is not None else default_migration_runner
        runner(resolved_root)
    except UpdateError:
        _rollback(saved, created)
        raise
    except Exception as error:
        _rollback(saved, created)
        raise UpdateError("UPDATE_APPLY_FAILED", status_code=500) from error


def managed_restart_enabled(managed_restart: bool) -> bool:
    if managed_restart:
        return True
    return os.environ.get("DOCLENZ_MANAGED_RESTART", "").strip().lower() in {"1", "true", "yes"}


def _resolve_managed_update_script(app_root: Path, job_dir: Path) -> Path:
    staged_script = job_dir / "payload" / "tools" / "dist" / "apply-update.ps1"
    if staged_script.is_file() and not _is_reparse_point(staged_script):
        try:
            resolved_job = job_dir.resolve(strict=True)
            resolved_staged = staged_script.resolve(strict=True)
        except OSError:
            pass
        else:
            if (
                resolved_job.is_dir()
                and resolved_staged.is_file()
                and resolved_staged.is_relative_to(resolved_job)
            ):
                return staged_script
    script = app_root / "tools" / "dist" / "apply-update.ps1"
    if not script.is_file() or _is_reparse_point(script):
        raise UpdateError("UPDATE_APPLY_FAILED", status_code=500)
    return script


def launch_managed_update(app_root: Path, job_dir: Path, port: int = 8000) -> None:
    script = _resolve_managed_update_script(app_root, job_dir)
    argv = [
        "powershell.exe",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script),
        "-AppRoot",
        str(app_root),
        "-JobDir",
        str(job_dir),
        "-ServerPid",
        str(os.getpid()),
        "-Port",
        str(port),
    ]
    if os.name == "nt":
        creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(
            subprocess, "CREATE_NO_WINDOW", 0
        )
        subprocess.Popen(
            argv,
            shell=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            creationflags=creationflags,
        )
    else:
        subprocess.Popen(
            argv,
            shell=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            start_new_session=True,
        )


def apply_update_archive(
    *,
    app_root: Path,
    job_dir: Path,
    archive_path: Path,
    current_version: str,
    session: Session,
    storage: LocalQuotaStorageAdapter,
    managed: bool,
    port: int = 8000,
    migration_runner: Callable[[Path], None] | None = None,
) -> UpdateApplyOutcome:
    try:
        validated = validate_update_archive(
            archive_path,
            current_version=current_version,
            extract_dir=job_dir / "payload",
        )
    except Exception:
        record_update_status(app_root, "failed")
        raise
    try:
        create_local_backup(session, storage)
        env_file = app_root / ".env"
        if env_file.is_file():
            try:
                shutil.copyfile(env_file, job_dir / "env.copy")
            except OSError as error:
                raise UpdateError("UPDATE_APPLY_FAILED", status_code=500) from error
        if managed:
            try:
                launch_managed_update(app_root, job_dir, port=port)
            except UpdateError:
                raise
            except OSError as error:
                raise UpdateError("UPDATE_APPLY_FAILED", status_code=500) from error
            record_update_status(app_root, "restarting")
            return UpdateApplyOutcome(
                status="restarting",
                previous_version=current_version,
                target_version=validated.target_version,
                backup_created=True,
                restart_required=True,
            )
        apply_staged_update(
            app_root,
            job_dir,
            validated.files,
            migration_runner=migration_runner,
        )
    except Exception:
        record_update_status(app_root, "failed")
        raise
    record_update_status(app_root, "applied")
    return UpdateApplyOutcome(
        status="applied",
        previous_version=current_version,
        target_version=validated.target_version,
        backup_created=True,
        restart_required=False,
    )


def _pytest_active() -> bool:
    if "pytest" in sys.modules:
        return True
    return "PYTEST_CURRENT_TEST" in os.environ


def _watchdog_force_exit() -> None:
    if os.name == "nt":
        os._exit(0)


def running_under_uvicorn() -> bool:
    if _pytest_active():
        return False
    return "uvicorn.server" in sys.modules


def schedule_process_shutdown(delay: float = SHUTDOWN_DELAY_SECONDS) -> None:
    if _pytest_active():
        return
    time.sleep(delay)
    try:
        signal.raise_signal(signal.SIGINT)
    except (OSError, ValueError):
        pass
    watchdog = threading.Timer(SHUTDOWN_WATCHDOG_SECONDS, _watchdog_force_exit)
    watchdog.daemon = True
    watchdog.start()


__all__ = [
    "MAX_UPDATE_ARCHIVE_BYTES",
    "MAX_UPDATE_UNCOMPRESSED_BYTES",
    "PROJECT_ROOT",
    "UPDATE_STAGING_DIRNAME",
    "UPDATE_STATUS_FILENAME",
    "UpdateApplyOutcome",
    "UpdateError",
    "UpdateFileSpec",
    "ValidatedUpdate",
    "apply_staged_update",
    "apply_update_archive",
    "cleanup_update_job",
    "default_migration_runner",
    "inspect_update_archive",
    "launch_managed_update",
    "managed_restart_enabled",
    "prepare_update_job",
    "read_app_version",
    "read_update_status",
    "record_update_status",
    "running_under_uvicorn",
    "schedule_process_shutdown",
    "validate_update_archive",
]
