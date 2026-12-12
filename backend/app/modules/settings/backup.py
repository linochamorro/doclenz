"""Respaldos locales completos y recuperación segura (`CA-03`).

El respaldo v2 empaqueta un volcado saneado de todas las tablas del producto, un
snapshot binario consistente de SQLite y los archivos originales. La lectura de
manifiestos ``v1`` se conserva, pero la recuperación completa exige el snapshot
de base de datos y los originales de ``v2``.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sqlite3
import stat
import threading
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from sqlalchemy import Engine, delete, func, select
from sqlalchemy.orm import Session

from app.adapters.db.models import Base, Document, Receipt, SystemSettings
from app.adapters.storage.local_quota import (
    LocalQuotaStorageAdapter,
    StoragePathError,
    _is_reparse_point,
)

BACKUP_FORMAT_VERSION = 2
BACKUP_ARTIFACT_PREFIX = "doclenz-backup-"
BACKUP_DATED_NAME_PATTERN = re.compile(r"^doclenz-backup-\d{8}-\d{2,}\.zip$")
# El respaldo preventivo de `restore` usa un nombre interno (`.pre-restore-<hex>.zip`)
# que no cumple el patrón público: no se lista ni se puede descargar.
PRE_RESTORE_NAME_PREFIX = ".pre-restore-"
BACKUP_NAME_PATTERN = re.compile(r"^doclenz-backup-(?:\d{8}-\d{2,}|[0-9a-f]{32})\.zip$")
DATABASE_ENTRY = "database/doclenz.db"
FILES_PREFIX = "files/"
METADATA_ENTRY = "metadata.json"
MANIFEST_ENTRY = "manifest.json"

MAX_RESTORE_ARCHIVE_BYTES = 1024 * 1024 * 1024
MAX_RESTORE_ENTRIES = 10_000
MAX_RESTORE_ENTRY_BYTES = 512 * 1024 * 1024
MAX_RESTORE_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024
MAX_RESTORE_COMPRESSION_RATIO = 500
MAX_MANIFEST_BYTES = 16 * 1024 * 1024

_OBJECT_KEY_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,254}$")
_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
_ALLOWED_ENTRIES = {METADATA_ENTRY, MANIFEST_ENTRY, DATABASE_ENTRY, FILES_PREFIX}
_SANITIZED_COLUMNS = {("users", "password_hash")}
# `system_settings` es configuración local del servidor: el snapshot SQLite la
# conserva para integridad, pero no se exporta como dato restaurable porque el
# equipo destino mantiene la suya vigente (`R-M01`).
_EXCLUDED_METADATA_TABLES = frozenset({"system_settings"})
_WINDOWS_RESERVED_OBJECT_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{index}" for index in range(1, 10)),
    *(f"LPT{index}" for index in range(1, 10)),
}
_RESTORE_LOCK = threading.Lock()


class BackupIntegrityError(RuntimeError):
    pass


class BackupBackendUnsupported(RuntimeError):
    pass


class BackupNameError(ValueError):
    """Nombre de respaldo que no cumple el patrón estricto."""


class RestoreError(ValueError):
    """Error de recuperación con código estable y estado intacto o revertido."""

    def __init__(self, code: str, *, status_code: int = 422) -> None:
        super().__init__(code)
        self.code = code
        self.status_code = status_code


def _serialize_value(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.hex()
    return value


def _safe_columns() -> dict[str, tuple[str, ...]]:
    columns: dict[str, tuple[str, ...]] = {}
    for table_name, table in Base.metadata.tables.items():
        if table_name in _EXCLUDED_METADATA_TABLES:
            continue
        columns[table_name] = tuple(
            column.name
            for column in table.columns
            if (table_name, column.name) not in _SANITIZED_COLUMNS
        )
    return columns


def _capture_system_settings(session: Session) -> dict[str, Any] | None:
    """Copia la fila local vigente antes de reemplazar la base de datos."""

    row = session.get(SystemSettings, "default")
    if row is None:
        row = session.scalars(select(SystemSettings)).first()
    if row is None:
        return None
    return {column.key: getattr(row, column.key) for column in SystemSettings.__table__.columns}


def _reapply_local_settings(bind: Engine, settings: dict[str, Any] | None) -> None:
    """Reinserta la configuración local capturada en la base ya restaurada."""

    if settings is None:
        return
    Base.metadata.tables["system_settings"].create(bind=bind, checkfirst=True)
    with Session(bind=bind) as session:
        session.execute(delete(SystemSettings))
        session.add(SystemSettings(**settings))
        session.commit()


def _table_rows(
    snapshot: sqlite3.Connection,
    table_name: str,
    columns: tuple[str, ...],
) -> list[dict[str, Any]]:
    exists = snapshot.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone()
    if exists is None:
        return []
    selected_columns = ", ".join(f'"{column}"' for column in columns)
    rows = snapshot.execute(f'SELECT {selected_columns} FROM "{table_name}"').fetchall()
    return [
        {column: _serialize_value(value) for column, value in zip(columns, row, strict=True)}
        for row in rows
    ]


def _metadata_from_snapshot(snapshot: sqlite3.Connection) -> dict[str, Any]:
    safe_columns = _safe_columns()
    result: dict[str, Any] = {
        table: _table_rows(snapshot, table, columns) for table, columns in safe_columns.items()
    }
    result["format_version"] = BACKUP_FORMAT_VERSION
    return result


def _object_manifest(session: Session, storage: LocalQuotaStorageAdapter) -> list[dict[str, Any]]:
    documents = session.scalars(select(Document).order_by(Document.id)).all()
    manifest: list[dict[str, Any]] = []
    for document in documents:
        try:
            digest, size = storage.verify_object(
                document.storage_rel_path,
                document.sha256,
                document.size_bytes,
            )
        except (OSError, StoragePathError) as error:
            raise BackupIntegrityError(
                "La integridad de uno o más documentos no pudo verificarse"
            ) from error
        manifest.append(
            {
                "object_key": document.storage_rel_path,
                "size_bytes": size,
                "sha256": digest,
            }
        )
    return manifest


def _sqlite_snapshot(session: Session) -> sqlite3.Connection:
    bind = session.get_bind()
    if not isinstance(bind, Engine) or bind.dialect.name != "sqlite":
        raise BackupBackendUnsupported("El respaldo local requiere SQLite")
    session.flush()
    # F01 starts write transactions with BEGIN IMMEDIATE. SQLite's backup API
    # can wait forever when its source is the same connection holding that
    # transaction, so finish the read-only request transaction and take the
    # WAL-aware snapshot through a separate DBAPI connection.
    session.commit()
    source_connection = bind.raw_connection()
    raw_connection = source_connection.driver_connection
    snapshot = sqlite3.connect(":memory:")
    snapshot.row_factory = sqlite3.Row
    try:
        if raw_connection is None:
            raise BackupBackendUnsupported("No se pudo abrir la conexión SQLite del respaldo")
        raw_connection.backup(snapshot)
    except sqlite3.Error:
        snapshot.close()
        raise
    finally:
        source_connection.close()
    return snapshot


def _ensure_backup_directory(
    storage: LocalQuotaStorageAdapter, *, create: bool
) -> Path:
    storage._verify_root()
    backup_dir = storage.root / ".backups"
    if backup_dir.exists() or create:
        if _is_reparse_point(backup_dir):
            raise StoragePathError("El directorio local de respaldos no es seguro")
        if create:
            backup_dir.mkdir(parents=True, exist_ok=True)
        canonical = backup_dir.resolve(strict=True)
        if canonical.parent != storage.root:
            raise StoragePathError("El directorio local de respaldos queda fuera de la raíz")
        return canonical
    return backup_dir


def _write_json(value: dict[str, Any]) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")


def _backup_day_stamp() -> str:
    """Fecha local del respaldo con formato `AAAAMMDD`."""

    return datetime.now().strftime("%Y%m%d")


def _next_daily_sequence(backup_dir: Path, day: str) -> int:
    """Siguiente correlativo entero libre del día (mínimo `1`)."""

    highest = 0
    try:
        entries = list(backup_dir.iterdir())
    except OSError:
        return 1
    for entry in entries:
        if BACKUP_DATED_NAME_PATTERN.fullmatch(entry.name) is None:
            continue
        stem = entry.name.removeprefix(BACKUP_ARTIFACT_PREFIX).removesuffix(".zip")
        entry_day, _, sequence = stem.partition("-")
        if entry_day == day:
            highest = max(highest, int(sequence))
    return highest + 1


def _allocate_daily_backup_name(backup_dir: Path) -> tuple[str, str]:
    day = _backup_day_stamp()
    sequence = _next_daily_sequence(backup_dir, day)
    while True:
        artifact_name = f"{BACKUP_ARTIFACT_PREFIX}{day}-{sequence:02d}.zip"
        temp_name = f".{artifact_name}.part"
        if not (backup_dir / artifact_name).exists() and not (backup_dir / temp_name).exists():
            return artifact_name, temp_name
        sequence += 1


def _allocate_pre_restore_name(backup_dir: Path) -> tuple[str, str]:
    while True:
        artifact_name = f"{PRE_RESTORE_NAME_PREFIX}{uuid4().hex}.zip"
        temp_name = f"{artifact_name}.part"
        if not (backup_dir / artifact_name).exists() and not (backup_dir / temp_name).exists():
            return artifact_name, temp_name


@dataclass(frozen=True, slots=True)
class _BackupPayload:
    metadata: bytes
    manifest: bytes
    database: bytes
    objects: list[dict[str, Any]]
    estimated_bytes: int


def _build_backup_payload(
    session: Session, storage: LocalQuotaStorageAdapter
) -> _BackupPayload:
    snapshot = _sqlite_snapshot(session)
    try:
        metadata = _metadata_from_snapshot(snapshot)
        database_bytes = snapshot.serialize()
    finally:
        snapshot.close()

    objects = _object_manifest(session, storage)
    created_at = datetime.now(UTC).isoformat()
    metadata_bytes = _write_json(metadata)
    manifest_data = {
        "format_version": BACKUP_FORMAT_VERSION,
        "created_at": created_at,
        "database": {
            "path": DATABASE_ENTRY,
            "size_bytes": len(database_bytes),
            "sha256": hashlib.sha256(database_bytes).hexdigest(),
        },
        "objects": objects,
    }
    manifest_bytes = _write_json(manifest_data)
    estimated_bytes = (
        len(metadata_bytes)
        + len(manifest_bytes)
        + len(database_bytes)
        + sum(int(item["size_bytes"]) for item in objects)
        + 8192
    )
    return _BackupPayload(
        metadata=metadata_bytes,
        manifest=manifest_bytes,
        database=database_bytes,
        objects=objects,
        estimated_bytes=estimated_bytes,
    )


def _write_backup_artifact(
    storage: LocalQuotaStorageAdapter,
    payload: _BackupPayload,
    allocate_name: Callable[[Path], tuple[str, str]],
) -> tuple[str, Path]:
    """Escribe el ZIP bajo `storage._lock` con un nombre asignado atómicamente."""

    with storage._lock:
        storage.check_disk_reserve(payload.estimated_bytes)
        backup_dir = _ensure_backup_directory(storage, create=True)
        artifact_name, temp_name = allocate_name(backup_dir)
        temp_path = backup_dir / temp_name
        final_path = backup_dir / artifact_name
        if temp_path.exists() or final_path.exists():
            raise FileExistsError("El identificador del respaldo ya existe")
        created_final = False
        descriptor = os.open(
            temp_path,
            os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        try:
            with os.fdopen(descriptor, "w+b", closefd=False) as output:
                with zipfile.ZipFile(
                    output, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
                ) as archive:
                    archive.writestr(METADATA_ENTRY, payload.metadata)
                    archive.writestr(MANIFEST_ENTRY, payload.manifest)
                    archive.writestr(DATABASE_ENTRY, payload.database)
                    archive.writestr(FILES_PREFIX, b"")
                    for item in payload.objects:
                        object_key = str(item["object_key"])
                        archive.write(storage.root / object_key, FILES_PREFIX + object_key)
                output.flush()
                os.fsync(descriptor)
            os.close(descriptor)
            descriptor = -1
            with zipfile.ZipFile(temp_path, mode="r") as archive:
                if archive.testzip() is not None:
                    raise BackupIntegrityError(
                        "No se pudo verificar la integridad del ZIP de respaldo"
                    )
            storage.check_disk_reserve(0)
            try:
                os.link(temp_path, final_path)
                created_final = True
            except OSError:
                # FAT32/exFAT/SMB may not support hardlinks; a same-directory
                # rename is still atomic because the artifact name is unique.
                os.replace(temp_path, final_path)
                created_final = True
            else:
                try:
                    temp_path.unlink()
                except OSError:
                    pass
            storage.check_disk_reserve(0)
        except Exception:
            if created_final and final_path.exists():
                final_path.unlink()
            temp_path.unlink(missing_ok=True)
            raise
        finally:
            if descriptor >= 0:
                os.close(descriptor)
    return artifact_name, final_path


def create_local_backup(session: Session, storage: LocalQuotaStorageAdapter) -> dict[str, Any]:
    payload = _build_backup_payload(session, storage)
    artifact_name, final_path = _write_backup_artifact(
        storage, payload, _allocate_daily_backup_name
    )

    digest = hashlib.sha256()
    artifact_size = 0
    with final_path.open("rb") as archive_file:
        for chunk in iter(lambda: archive_file.read(1024 * 1024), b""):
            artifact_size += len(chunk)
            digest.update(chunk)
    return {
        "backup_id": artifact_name.removeprefix(BACKUP_ARTIFACT_PREFIX).removesuffix(".zip"),
        "artifact_name": artifact_name,
        "size_bytes": artifact_size,
        "sha256": digest.hexdigest(),
        "objects_checked": len(payload.objects),
        "integrity_verified": True,
        "retained": True,
    }


def _create_pre_restore_backup(
    session: Session, storage: LocalQuotaStorageAdapter
) -> tuple[str, Path]:
    """Crea el respaldo preventivo interno, invisible para el listado público."""

    payload = _build_backup_payload(session, storage)
    return _write_backup_artifact(storage, payload, _allocate_pre_restore_name)


def list_local_backups(storage: LocalQuotaStorageAdapter) -> list[dict[str, Any]]:
    backup_dir = _ensure_backup_directory(storage, create=False)
    if not backup_dir.is_dir():
        return []
    items: list[dict[str, Any]] = []
    for entry in backup_dir.iterdir():
        if not BACKUP_NAME_PATTERN.fullmatch(entry.name) or _is_reparse_point(entry):
            continue
        try:
            metadata = entry.stat(follow_symlinks=False)
        except OSError:
            continue
        if not stat.S_ISREG(metadata.st_mode):
            continue
        items.append(
            {
                "filename": entry.name,
                "created_at": datetime.fromtimestamp(metadata.st_mtime, UTC).isoformat(),
                "size_bytes": metadata.st_size,
            }
        )
    items.sort(key=lambda item: (str(item["created_at"]), str(item["filename"])), reverse=True)
    return items


def resolve_backup_artifact(storage: LocalQuotaStorageAdapter, filename: str) -> Path:
    if not isinstance(filename, str) or not BACKUP_NAME_PATTERN.fullmatch(filename):
        raise BackupNameError("El nombre del respaldo no es válido")
    backup_dir = _ensure_backup_directory(storage, create=False)
    candidate = backup_dir / filename
    if not candidate.is_file() or _is_reparse_point(candidate):
        raise FileNotFoundError("El respaldo no existe")
    resolved = candidate.resolve(strict=True)
    if resolved.parent != backup_dir:
        raise StoragePathError("El respaldo queda fuera del directorio local")
    return resolved


def _unsafe_entry_name(name: str) -> bool:
    if not name or "\x00" in name:
        return True
    if name.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", name):
        return True
    if "\\" in name:
        return True
    normalized = name[:-1] if name.endswith("/") else name
    if not normalized:
        return True
    return any(part in {"", ".", ".."} for part in normalized.split("/"))


def _reject_link_entry(info: zipfile.ZipInfo) -> bool:
    mode = info.external_attr >> 16
    return stat.S_ISLNK(mode) != 0


def _object_key_is_safe(key: str) -> bool:
    if not _OBJECT_KEY_PATTERN.fullmatch(key) or ".." in key:
        return False
    if key.endswith((".", " ")):
        return False
    return key.split(".", 1)[0].upper() not in _WINDOWS_RESERVED_OBJECT_NAMES


def _validate_entry_metadata(archive: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    infos = archive.infolist()
    if len(infos) > MAX_RESTORE_ENTRIES:
        raise RestoreError("RESTORE_ZIP_BOMB")
    entry_names = [info.filename for info in infos]
    if len(set(entry_names)) != len(entry_names):
        raise RestoreError("RESTORE_MANIFEST_INVALID")
    seen = set(entry_names)
    for name in entry_names:
        if name == FILES_PREFIX or name.endswith("/"):
            continue
        parts = name.split("/")
        for index in range(1, len(parts)):
            if "/".join(parts[:index]) in seen:
                raise RestoreError("RESTORE_INVALID_ZIP")
    total_uncompressed = 0
    for info in infos:
        name = info.filename
        if _reject_link_entry(info):
            raise RestoreError("RESTORE_ZIP_SLIP")
        if _unsafe_entry_name(name):
            raise RestoreError("RESTORE_ZIP_SLIP")
        if name not in _ALLOWED_ENTRIES and not name.startswith(FILES_PREFIX):
            raise RestoreError("RESTORE_MANIFEST_INVALID")
        if name.endswith("/") and name != FILES_PREFIX:
            raise RestoreError("RESTORE_MANIFEST_INVALID")
        if name.startswith(FILES_PREFIX) and name != FILES_PREFIX:
            if not _object_key_is_safe(name[len(FILES_PREFIX) :]):
                raise RestoreError("RESTORE_MANIFEST_INVALID")
        if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            raise RestoreError("RESTORE_INVALID_ZIP")
        if info.file_size > MAX_RESTORE_ENTRY_BYTES:
            raise RestoreError("RESTORE_ZIP_BOMB")
        total_uncompressed += info.file_size
        if total_uncompressed > MAX_RESTORE_UNCOMPRESSED_BYTES:
            raise RestoreError("RESTORE_ZIP_BOMB")
        if (
            name.startswith(FILES_PREFIX)
            and name != FILES_PREFIX
            and info.file_size > 64 * 1024
            and info.file_size / max(info.compress_size, 1) > MAX_RESTORE_COMPRESSION_RATIO
        ):
            raise RestoreError("RESTORE_ZIP_BOMB")
    return infos


def _read_json_entry(archive: zipfile.ZipFile, name: str) -> dict[str, Any]:
    try:
        info = archive.getinfo(name)
    except KeyError as error:
        raise RestoreError("RESTORE_MANIFEST_INVALID") from error
    if info.file_size > MAX_MANIFEST_BYTES:
        raise RestoreError("RESTORE_MANIFEST_INVALID")
    try:
        with archive.open(info) as stream:
            raw = stream.read(MAX_MANIFEST_BYTES + 1)
        if len(raw) > MAX_MANIFEST_BYTES:
            raise RestoreError("RESTORE_MANIFEST_INVALID")
        value = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, zipfile.BadZipFile) as error:
        raise RestoreError("RESTORE_MANIFEST_INVALID") from error
    if not isinstance(value, dict):
        raise RestoreError("RESTORE_MANIFEST_INVALID")
    return value


def _extract_entry(
    archive: zipfile.ZipFile, info: zipfile.ZipInfo, staging: Path
) -> tuple[Path, str, int]:
    digest = hashlib.sha256()
    size = 0
    descriptor: int | None = None
    try:
        target = staging / info.filename
        target.parent.mkdir(parents=True, exist_ok=True)
        flags = (
            os.O_CREAT
            | os.O_EXCL
            | os.O_WRONLY
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_BINARY", 0)
        )
        descriptor = os.open(target, flags, 0o600)
        with os.fdopen(descriptor, "wb", closefd=False) as output:
            with archive.open(info) as source:
                while chunk := source.read(1024 * 1024):
                    size += len(chunk)
                    if size > MAX_RESTORE_ENTRY_BYTES:
                        raise RestoreError("RESTORE_ZIP_BOMB")
                    digest.update(chunk)
                    output.write(chunk)
            output.flush()
            os.fsync(descriptor)
    except RestoreError:
        raise
    except (OSError, zipfile.BadZipFile) as error:
        raise RestoreError("RESTORE_INVALID_ZIP") from error
    finally:
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError:
                pass
    return target, digest.hexdigest(), size


@dataclass(frozen=True, slots=True)
class _ExtractedBackup:
    manifest: dict[str, Any]
    metadata: dict[str, Any]
    database: Path
    objects: dict[str, Path]


def _manifest_objects(manifest: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw_objects = manifest.get("objects")
    if not isinstance(raw_objects, list):
        raise RestoreError("RESTORE_MANIFEST_INVALID")
    objects: dict[str, dict[str, Any]] = {}
    for item in raw_objects:
        if not isinstance(item, dict):
            raise RestoreError("RESTORE_MANIFEST_INVALID")
        key = item.get("object_key")
        size = item.get("size_bytes")
        digest = item.get("sha256")
        if (
            not isinstance(key, str)
            or not _object_key_is_safe(key)
            or isinstance(size, bool)
            or not isinstance(size, int)
            or size < 0
            or not isinstance(digest, str)
            or not _SHA256_PATTERN.fullmatch(digest)
        ):
            raise RestoreError("RESTORE_MANIFEST_INVALID")
        if key in objects:
            raise RestoreError("RESTORE_MANIFEST_INVALID")
        objects[key] = {"size_bytes": size, "sha256": digest}
    return objects


def _validate_database_snapshot(
    path: Path, expected_objects: set[str], expected_document_ids: set[str]
) -> None:
    """Comprueba que el snapshot sea SQLite íntegro y coherente con archivos y metadata."""

    connection: sqlite3.Connection | None = None
    try:
        connection = sqlite3.connect(str(path))
        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        tables = {
            str(row[0])
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        if not integrity or integrity[0] != "ok" or not {"users", "documents"}.issubset(tables):
            raise RestoreError("RESTORE_INVALID_ZIP")
        referenced = {
            str(row[0])
            for row in connection.execute("SELECT storage_rel_path FROM documents").fetchall()
        }
        document_ids = {
            str(row[0]) for row in connection.execute("SELECT id FROM documents").fetchall()
        }
    except sqlite3.Error as error:
        raise RestoreError("RESTORE_INVALID_ZIP") from error
    finally:
        if connection is not None:
            connection.close()
    if referenced != expected_objects:
        raise RestoreError("RESTORE_MANIFEST_INVALID")
    if document_ids != expected_document_ids:
        raise RestoreError("RESTORE_METADATA_MISMATCH")


def _validate_and_extract(archive: zipfile.ZipFile, staging: Path) -> _ExtractedBackup:
    infos = _validate_entry_metadata(archive)
    by_name = {info.filename: info for info in infos}
    if METADATA_ENTRY not in by_name or MANIFEST_ENTRY not in by_name:
        raise RestoreError("RESTORE_MANIFEST_INVALID")
    manifest = _read_json_entry(archive, MANIFEST_ENTRY)
    metadata = _read_json_entry(archive, METADATA_ENTRY)
    version = manifest.get("format_version")
    if version not in (1, 2):
        raise RestoreError("RESTORE_MANIFEST_INVALID")
    if metadata.get("format_version") != version:
        raise RestoreError("RESTORE_MANIFEST_INVALID")
    objects_expected = _manifest_objects(manifest)
    expected_document_ids: set[str] = set()
    if version == 2:
        metadata_documents = metadata.get("documents")
        if not isinstance(metadata_documents, list):
            raise RestoreError("RESTORE_METADATA_INVALID")
        for row in metadata_documents:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str):
                raise RestoreError("RESTORE_METADATA_INVALID")
            expected_document_ids.add(row["id"])
        if len(expected_document_ids) != len(metadata_documents):
            raise RestoreError("RESTORE_METADATA_INVALID")

    extracted_files: dict[str, tuple[Path, str, int]] = {}
    for name, info in by_name.items():
        if not name.startswith(FILES_PREFIX) or name == FILES_PREFIX:
            continue
        key = name[len(FILES_PREFIX) :]
        if key not in objects_expected:
            raise RestoreError("RESTORE_MANIFEST_INVALID")
        extracted_files[key] = _extract_entry(archive, info, staging)
    if set(extracted_files) != set(objects_expected):
        raise RestoreError("RESTORE_MANIFEST_INVALID")

    for key, expected in objects_expected.items():
        path, digest, size = extracted_files[key]
        if size != expected["size_bytes"] or digest != expected["sha256"]:
            raise RestoreError("RESTORE_HASH_MISMATCH")

    if version == 1:
        raise RestoreError("RESTORE_UNSUPPORTED")
    database_info = by_name.get(DATABASE_ENTRY)
    database_spec = manifest.get("database")
    if database_info is None or not isinstance(database_spec, dict):
        raise RestoreError("RESTORE_MANIFEST_INVALID")
    if database_spec.get("path") != DATABASE_ENTRY:
        raise RestoreError("RESTORE_MANIFEST_INVALID")
    expected_size = database_spec.get("size_bytes")
    expected_digest = database_spec.get("sha256")
    if (
        isinstance(expected_size, bool)
        or not isinstance(expected_size, int)
        or expected_size < 0
        or not isinstance(expected_digest, str)
        or not _SHA256_PATTERN.fullmatch(expected_digest)
    ):
        raise RestoreError("RESTORE_MANIFEST_INVALID")
    database_path, database_digest, database_size = _extract_entry(
        archive, database_info, staging
    )
    if database_size != expected_size or database_digest != expected_digest:
        raise RestoreError("RESTORE_HASH_MISMATCH")
    _validate_database_snapshot(
        database_path, set(objects_expected), expected_document_ids
    )

    return _ExtractedBackup(
        manifest=manifest,
        metadata=metadata,
        database=database_path,
        objects={key: value[0] for key, value in extracted_files.items()},
    )


def _make_staging_directory(storage: LocalQuotaStorageAdapter) -> Path:
    with storage._lock:
        storage._verify_root()
        staging = storage.root / f".restore-{uuid4().hex}"
        os.mkdir(staging, 0o700)
        resolved = staging.resolve(strict=True)
        if resolved.parent != storage.root or _is_reparse_point(staging):
            shutil.rmtree(staging, ignore_errors=True)
            raise StoragePathError("El área temporal de restauración no es segura")
        return resolved


def _remove_sidecars(database_path: Path) -> None:
    for suffix in ("-wal", "-shm"):
        candidate = database_path.with_name(database_path.name + suffix)
        try:
            candidate.unlink(missing_ok=True)
        except OSError:
            pass


def _database_path(engine: Engine) -> Path:
    database = engine.url.database
    if not database or database == ":memory:":
        raise RestoreError("RESTORE_UNSUPPORTED")
    return Path(os.path.abspath(database))


def _restore_database_and_files(
    session: Session,
    storage: LocalQuotaStorageAdapter,
    extracted: _ExtractedBackup,
    staging: Path,
) -> dict[str, int]:
    bind = session.get_bind()
    if not isinstance(bind, Engine) or bind.dialect.name != "sqlite":
        raise RestoreError("RESTORE_UNSUPPORTED")
    target_database = _database_path(bind)
    if not target_database.is_file():
        raise RestoreError("RESTORE_UNSUPPORTED")
    protected_names = {
        target_database.name,
        target_database.name + "-wal",
        target_database.name + "-shm",
    }
    if set(extracted.objects).intersection(protected_names):
        raise RestoreError("RESTORE_MANIFEST_INVALID")
    current_objects = {
        str(key) for key in session.scalars(select(Document.storage_rel_path)).all()
    }
    local_settings = _capture_system_settings(session)

    rollback_database = staging / "rollback.db"
    rollback_snapshot = _sqlite_snapshot(session)
    try:
        rollback_database.write_bytes(rollback_snapshot.serialize())
    finally:
        rollback_snapshot.close()
    session.close()
    bind.dispose(close=True)

    rollback_files = staging / "rollback-files"
    rollback_files.mkdir()
    moved: list[tuple[Path, Path]] = []
    placed: list[Path] = []
    try:
        _remove_sidecars(target_database)
        os.replace(extracted.database, target_database)
        for key, staged_path in extracted.objects.items():
            target = storage._object_path(key)
            if target.exists():
                saved = rollback_files / key
                os.replace(target, saved)
                moved.append((saved, target))
            os.replace(staged_path, target)
            placed.append(target)
        for key in sorted(current_objects.difference(extracted.objects)):
            if key in protected_names:
                continue
            try:
                stale = storage._object_path(key)
            except (OSError, StoragePathError):
                continue
            if stale.exists():
                saved = rollback_files / key
                os.replace(stale, saved)
                moved.append((saved, stale))
    except Exception as error:
        for target in reversed(placed):
            try:
                target.unlink(missing_ok=True)
            except OSError:
                pass
        for saved, target in reversed(moved):
            try:
                if saved.exists():
                    os.replace(saved, target)
            except OSError:
                pass
        try:
            _remove_sidecars(target_database)
            os.replace(rollback_database, target_database)
        except OSError:
            pass
        bind.dispose(close=True)
        if isinstance(error, RestoreError):
            raise
        raise RestoreError("RESTORE_APPLY_FAILED", status_code=409) from error

    bind.dispose(close=True)
    _reapply_local_settings(bind, local_settings)
    with Session(bind=bind) as restored_session:
        documents = int(
            restored_session.scalar(select(func.count()).select_from(Document)) or 0
        )
        receipts = int(
            restored_session.scalar(select(func.count()).select_from(Receipt)) or 0
        )
    return {"restored_documents": documents, "restored_receipts": receipts}


def _restore_local_backup_locked(
    session: Session,
    storage: LocalQuotaStorageAdapter,
    archive_path: Path,
) -> dict[str, Any]:
    """Valida un ZIP completo, crea respaldo preventivo y restaura el estado."""

    if not archive_path.is_file() or _is_reparse_point(archive_path):
        raise RestoreError("RESTORE_INVALID_ZIP")
    try:
        archive_size = archive_path.stat().st_size
    except OSError as error:
        raise RestoreError("RESTORE_INVALID_ZIP") from error
    if archive_size > MAX_RESTORE_ARCHIVE_BYTES:
        raise RestoreError("RESTORE_ZIP_BOMB")

    staging = _make_staging_directory(storage)
    pre_restore_backup: str | None = None
    try:
        try:
            with zipfile.ZipFile(archive_path) as archive:
                extracted = _validate_and_extract(archive, staging)
        except zipfile.BadZipFile as error:
            raise RestoreError("RESTORE_INVALID_ZIP") from error
        preventive_name, preventive_path = _create_pre_restore_backup(session, storage)
        counts = _restore_database_and_files(session, storage, extracted, staging)
        try:
            preventive_path.unlink()
        except FileNotFoundError:
            pass
        except OSError:
            # Si la limpieza falla, el preventivo se conserva para diagnóstico y
            # se informa su nombre interno (nunca es descargable).
            pre_restore_backup = preventive_name
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return {**counts, "pre_restore_backup": pre_restore_backup}


def restore_local_backup(
    session: Session,
    storage: LocalQuotaStorageAdapter,
    archive_path: Path,
) -> dict[str, Any]:
    """Serializa restauraciones con un lock de proceso no bloqueante."""

    if not _RESTORE_LOCK.acquire(blocking=False):
        raise RestoreError("RESTORE_BUSY", status_code=409)
    try:
        return _restore_local_backup_locked(session, storage, archive_path)
    finally:
        _RESTORE_LOCK.release()


__all__ = [
    "BACKUP_FORMAT_VERSION",
    "BackupBackendUnsupported",
    "BackupIntegrityError",
    "BackupNameError",
    "RestoreError",
    "create_local_backup",
    "list_local_backups",
    "resolve_backup_artifact",
    "restore_local_backup",
]
