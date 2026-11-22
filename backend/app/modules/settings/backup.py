from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import zipfile
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.adapters.db.models import Document
from app.adapters.storage.local_quota import (
    LocalQuotaStorageAdapter,
    StoragePathError,
)


class BackupIntegrityError(RuntimeError):
    pass


class BackupBackendUnsupported(RuntimeError):
    pass


def _serialize_value(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.hex()
    return value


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
    safe_columns = {
        "users": (
            "id",
            "username",
            "display_name",
            "email",
            "role",
            "is_active",
            "preferred_language",
            "preferred_theme",
            "created_at",
            "updated_at",
        ),
        "document_profiles": (
            "id",
            "slug",
            "name_es",
            "name_en",
            "description",
            "is_system_default",
            "created_at",
        ),
        "profile_fields": (
            "id",
            "profile_id",
            "key",
            "label_es",
            "label_en",
            "field_type",
            "required",
            "general_validator",
            "profile_rule_json",
            "display_order",
        ),
        "documents": (
            "id",
            "profile_id",
            "uploaded_by",
            "title",
            "original_filename",
            "mime_type",
            "detected_format",
            "size_bytes",
            "sha256",
            "document_date",
            "ocr_status",
            "ocr_engine",
            "page_count",
            "created_at",
            "updated_at",
        ),
        "document_pages": ("id", "document_id", "page_number", "extracted_text"),
        "document_chunks": (
            "id",
            "document_id",
            "page_number",
            "chunk_index",
            "content",
            "char_start",
            "char_end",
            "bbox_json",
        ),
        "document_field_values": (
            "id",
            "document_id",
            "field_key",
            "extracted_value",
            "corrected_value",
            "is_manually_edited",
            "validation_status",
            "validation_errors_json",
            "source_chunk_id",
            "updated_by",
            "updated_at",
        ),
        "system_settings": (
            "id",
            "quota_bytes",
            "llm_enabled",
            "llm_provider",
            "semantic_enabled",
        ),
    }
    result: dict[str, Any] = {
        table: _table_rows(snapshot, table, columns) for table, columns in safe_columns.items()
    }
    result["format_version"] = 1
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


def _ensure_backup_directory(storage: LocalQuotaStorageAdapter) -> Path:
    storage._verify_root()
    backup_dir = storage.root / ".backups"
    if backup_dir.is_symlink() or getattr(backup_dir, "is_junction", lambda: False)():
        raise StoragePathError("El directorio local de respaldos no es seguro")
    backup_dir.mkdir(parents=True, exist_ok=True)
    canonical = backup_dir.resolve(strict=True)
    if canonical.parent != storage.root:
        raise StoragePathError("El directorio local de respaldos queda fuera de la raíz")
    return canonical


def create_local_backup(session: Session, storage: LocalQuotaStorageAdapter) -> dict[str, Any]:
    snapshot = _sqlite_snapshot(session)
    try:
        metadata = _metadata_from_snapshot(snapshot)
    finally:
        snapshot.close()

    objects = _object_manifest(session, storage)
    created_at = datetime.now(UTC).isoformat()
    metadata_bytes = (
        json.dumps(metadata, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")
    manifest_data = {
        "format_version": 1,
        "created_at": created_at,
        "objects": objects,
    }
    manifest_bytes = (
        json.dumps(manifest_data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")
    estimated_bytes = len(metadata_bytes) + len(manifest_bytes) + 8192

    backup_id = uuid4().hex
    artifact_name = f"doclenz-backup-{backup_id}.zip"
    temp_name = f".doclenz-backup-{backup_id}.zip.part"
    final_path: Path | None = None
    temp_path: Path | None = None

    with storage._lock:
        storage.check_disk_reserve(estimated_bytes)
        backup_dir = _ensure_backup_directory(storage)
        temp_path = backup_dir / temp_name
        final_path = backup_dir / artifact_name
        if temp_path.exists() or final_path.exists():
            raise FileExistsError("El identificador del respaldo ya existe")
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(temp_path, flags, 0o600)
        try:
            with os.fdopen(descriptor, "w+b", closefd=False) as output:
                with zipfile.ZipFile(
                    output, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
                ) as archive:
                    archive.writestr("metadata.json", metadata_bytes)
                    archive.writestr("manifest.json", manifest_bytes)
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
            os.link(temp_path, final_path)
            temp_path.unlink()
            storage.check_disk_reserve(0)
        except Exception:
            if final_path is not None and final_path.exists():
                final_path.unlink()
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
            raise
        finally:
            if descriptor >= 0:
                os.close(descriptor)

    digest = hashlib.sha256()
    artifact_size = 0
    with final_path.open("rb") as archive_file:
        for chunk in iter(lambda: archive_file.read(1024 * 1024), b""):
            artifact_size += len(chunk)
            digest.update(chunk)
    return {
        "backup_id": backup_id,
        "artifact_name": artifact_name,
        "size_bytes": artifact_size,
        "sha256": digest.hexdigest(),
        "objects_checked": len(objects),
        "integrity_verified": True,
        "retained": True,
    }
