"""Orquestación de la ingesta por lote desde carpeta (`RF-02b`).

Cada documento se procesa de forma aislada: staging confinado -> validación
``RF-02`` -> publicación atómica -> OCR -> persistencia, con ``continue-on-error``
y parada limpia cuando se agotan cuota, disco o presupuesto del lote.
"""

from __future__ import annotations

import hashlib
import os
import stat
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

from sqlalchemy.orm import Session

from app.adapters.db.models import (
    Document,
    DocumentChunk,
    DocumentPage,
    User,
)
from app.adapters.ocr.local_ocr import LocalOcrAdapter, chunk_page_text
from app.adapters.storage.local_quota import (
    DiskReserveProtected,
    LocalQuotaStorageAdapter,
    StorageObjectTooLarge,
    StoragePathError,
    StorageQuotaExceeded,
    _is_reparse_point,
    _path_is_within,
)
from app.domain.receipts import ReceiptData, ReceiptRejection
from app.modules.ingestion.path_policy import FolderPathPolicy, resolve_import_root
from app.modules.ingestion.receipt_pipeline import extract_and_classify
from app.modules.ingestion.schemas import (
    FolderImportItem,
    FolderImportReason,
    FolderImportRequest,
    FolderImportResponse,
    FolderImportSuccessItem,
)
from app.modules.ingestion.validation import (
    MAX_DOCUMENT_BYTES,
    SUPPORTED_EXTENSIONS,
    DetectedDocument,
    DocumentValidationError,
    validate_staged_upload,
)
from app.modules.receipts.service import persist_receipt
from app.ports import OcrPage, OcrPort

MAX_IMPORT_FILES = 200
MAX_IMPORT_BATCH_BYTES = 512 * 1024 * 1024
MAX_IMPORT_DEPTH = 5
BATCH_TIMEOUT_SECONDS = 600.0
_READ_CHUNK_BYTES = 1024 * 1024


class FolderImportInputError(ValueError):
    """Entrada de lote no válida (perfil ausente), con código estable."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class ImportLimitExceeded(Exception):
    """Límite de enumeración agotado; lleva el código estable del motivo."""

    def __init__(self, code: FolderImportReason) -> None:
        super().__init__(code.value)
        self.code = code


class FolderReceiptRejection(Exception):
    """Rechazo de comprobante en lote, con código estable del resumen."""

    def __init__(self, code: FolderImportReason) -> None:
        super().__init__(code.value)
        self.code = code


@dataclass(frozen=True, slots=True)
class ImportLimits:
    max_files: int = MAX_IMPORT_FILES
    max_batch_bytes: int = MAX_IMPORT_BATCH_BYTES
    max_depth: int = MAX_IMPORT_DEPTH
    batch_timeout_seconds: float = BATCH_TIMEOUT_SECONDS


@dataclass
class BatchBudget:
    """Presupuesto de cantidad, bytes y tiempo de una corrida de lote."""

    limits: ImportLimits
    now: Callable[[], float] = field(default=time.monotonic)
    started: float = field(init=False)
    files: int = 0
    bytes: int = 0

    def __post_init__(self) -> None:
        self.started = self.now()

    def check_time(self) -> None:
        if self.now() - self.started > self.limits.batch_timeout_seconds:
            raise ImportLimitExceeded(FolderImportReason.BATCH_TIME_BUDGET_EXCEEDED)

    def account(self, size_bytes: int) -> None:
        if self.files >= self.limits.max_files:
            raise ImportLimitExceeded(FolderImportReason.TOO_MANY_FILES)
        if self.bytes + size_bytes > self.limits.max_batch_bytes:
            raise ImportLimitExceeded(FolderImportReason.BATCH_TOO_LARGE)
        self.files += 1
        self.bytes += size_bytes


@dataclass(frozen=True, slots=True)
class _Candidate:
    name: str
    path: Path
    size: int


def _safe_name(name: str) -> str:
    """Basename sin separadores ni caracteres de control (nunca una ruta)."""
    candidate = Path(name.replace("\\", "/")).name
    candidate = "".join(character for character in candidate if ord(character) >= 32)
    return candidate.strip(" .")[:512] or "document"


def _item(name: str, reason: FolderImportReason) -> FolderImportItem:
    return FolderImportItem(name=_safe_name(name), reason=reason)


def _read_confined(path: Path, chunk_bytes: int) -> Iterator[bytes]:
    """Lee el archivo ya resuelto con O_NOFOLLOW (mitiga TOCTOU validar/leer)."""
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    descriptor = os.open(path, flags)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise OSError("not a regular file")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            while chunk := stream.read(chunk_bytes):
                yield chunk
    finally:
        os.close(descriptor)


def enumerate_candidates(
    *,
    root: Path,
    recursive: bool,
    response: FolderImportResponse,
    budget: BatchBudget,
    limits: ImportLimits,
) -> Iterator[_Candidate]:
    """Enumera el árbol confinado, sin seguir enlaces que salgan de ``root``."""
    stack: list[tuple[Path, int]] = [(root, 0)]
    while stack:
        directory, level = stack.pop()
        if not _path_is_within(directory, root):
            response.failed.append(_item(directory.name, FolderImportReason.PATH_OUTSIDE_ROOT))
            continue
        if _is_reparse_point(directory):
            response.failed.append(_item(directory.name, FolderImportReason.SYMLINK_ESCAPE))
            continue
        try:
            budget.check_time()
            with os.scandir(directory) as scanner:
                entries = sorted(scanner, key=lambda entry: entry.name)
        except OSError:
            response.failed.append(_item(directory.name, FolderImportReason.FOLDER_UNREADABLE))
            continue
        except ImportLimitExceeded as error:
            response.failed.append(_item(directory.name, error.code))
            return

        for entry in entries:
            entry_path = Path(entry.path)
            try:
                real = entry_path.resolve(strict=True)
            except (OSError, RuntimeError):
                response.failed.append(_item(entry.name, FolderImportReason.SYMLINK_ESCAPE))
                continue
            if not _path_is_within(real, root):
                reason = (
                    FolderImportReason.SYMLINK_ESCAPE
                    if _is_reparse_point(entry_path)
                    else FolderImportReason.PATH_OUTSIDE_ROOT
                )
                response.failed.append(_item(entry.name, reason))
                continue
            try:
                metadata = real.stat(follow_symlinks=False)
            except OSError:
                response.failed.append(_item(entry.name, FolderImportReason.UNREADABLE_FILE))
                continue

            if stat.S_ISDIR(metadata.st_mode):
                if not recursive:
                    continue
                next_level = level + 1
                if next_level > limits.max_depth:
                    response.skipped.append(_item(entry.name, FolderImportReason.DEPTH_EXCEEDED))
                    continue
                stack.append((real, next_level))
                continue
            if not stat.S_ISREG(metadata.st_mode):
                response.skipped.append(_item(entry.name, FolderImportReason.NOT_A_REGULAR_FILE))
                continue

            response.total_found += 1
            if Path(entry.name).suffix.casefold() not in SUPPORTED_EXTENSIONS:
                response.skipped.append(_item(entry.name, FolderImportReason.UNSUPPORTED_EXTENSION))
                continue
            if metadata.st_size < 1:
                response.failed.append(_item(entry.name, FolderImportReason.INVALID_UPLOAD))
                continue
            if metadata.st_size > MAX_DOCUMENT_BYTES:
                response.failed.append(_item(entry.name, FolderImportReason.FILE_TOO_LARGE))
                continue
            try:
                budget.account(metadata.st_size)
            except ImportLimitExceeded as error:
                response.failed.append(_item(entry.name, error.code))
                return
            yield _Candidate(name=_safe_name(entry.name), path=real, size=metadata.st_size)


def run_folder_import(
    *,
    session: Session,
    user: User,
    storage: LocalQuotaStorageAdapter,
    policy: FolderPathPolicy,
    payload: FolderImportRequest,
    limits: ImportLimits | None = None,
    now: Callable[[], float] | None = None,
    ocr_adapter: OcrPort | None = None,
) -> FolderImportResponse:
    """Importa una carpeta completa y devuelve el resumen ``continue-on-error``."""

    ocr = ocr_adapter if ocr_adapter is not None else LocalOcrAdapter()
    response = FolderImportResponse(
        imported=0,
        total_found=0,
        imported_documents=[],
        skipped=[],
        failed=[],
    )
    root = resolve_import_root(payload.folder_path, policy)

    base_used = storage.metrics().used_bytes
    published: list[int] = [0]

    def used_provider() -> int:
        return base_used + published[0]

    batch_storage = LocalQuotaStorageAdapter(
        storage.root,
        quota_bytes=storage.quota_bytes,
        reserve_bytes=storage.reserve_bytes,
        used_bytes_provider=used_provider,
    )
    active_limits = limits or ImportLimits()

    def process(candidate: _Candidate) -> bool:
        """Importa un archivo; devuelve ``True`` si el lote debe detenerse."""
        digest = hashlib.sha256()
        detected: DetectedDocument | None = None
        classified: ReceiptData | None = None
        pages: list[OcrPage] = []

        def staged_chunks() -> Iterator[bytes]:
            for piece in _read_confined(candidate.path, _READ_CHUNK_BYTES):
                digest.update(piece)
                yield piece

        def validate(temp_path: Path) -> None:
            """Valida, hace OCR y clasifica antes de publicar (PRE-04)."""

            nonlocal detected, classified, pages
            detected = validate_staged_upload(temp_path, candidate.name)
            content = temp_path.read_bytes()
            try:
                extracted, classified = extract_and_classify(ocr, content, detected.media_type)
                pages = list(extracted)
            except ReceiptRejection as error:
                code = (
                    FolderImportReason.NOT_A_RECEIPT
                    if error.code == "NOT_A_RECEIPT"
                    else FolderImportReason.UNREADABLE_RECEIPT
                )
                raise FolderReceiptRejection(code) from error
            except Exception as error:
                raise FolderReceiptRejection(FolderImportReason.UNREADABLE_RECEIPT) from error

        object_key = uuid4().hex
        try:
            stored = batch_storage.store_stream(
                staged_chunks(),
                "application/octet-stream",
                object_key,
                max_bytes=MAX_DOCUMENT_BYTES,
                validate_staged=validate,
            )
        except StorageQuotaExceeded:
            response.failed.append(_item(candidate.name, FolderImportReason.QUOTA_EXCEEDED))
            return True
        except DiskReserveProtected:
            response.failed.append(_item(candidate.name, FolderImportReason.DISK_RESERVE_PROTECTED))
            return True
        except StorageObjectTooLarge:
            response.failed.append(_item(candidate.name, FolderImportReason.FILE_TOO_LARGE))
            return False
        except FolderReceiptRejection as error:
            response.failed.append(_item(candidate.name, error.code))
            return False
        except DocumentValidationError as error:
            reason = {
                "FILE_TOO_LARGE": FolderImportReason.FILE_TOO_LARGE,
                "INVALID_UPLOAD": FolderImportReason.INVALID_UPLOAD,
            }.get(error.code, FolderImportReason.UNSUPPORTED_MEDIA_TYPE)
            response.failed.append(_item(candidate.name, reason))
            return False
        except (StoragePathError, OSError, ValueError):
            response.failed.append(_item(candidate.name, FolderImportReason.INVALID_UPLOAD))
            return False

        detected_document = detected
        receipt_data = classified
        if detected_document is None or receipt_data is None:
            response.failed.append(_item(candidate.name, FolderImportReason.INVALID_UPLOAD))
            return False

        document_id = str(uuid4())
        review_status = "draft" if payload.as_draft else "confirmed"
        document = Document(
            id=document_id,
            profile_id=receipt_data.receipt_type,
            uploaded_by=user.id,
            title=(Path(candidate.name).stem or candidate.name)[:300],
            original_filename=candidate.name,
            mime_type=detected_document.media_type,
            detected_format=detected_document.detected_format,
            size_bytes=stored.size_bytes,
            sha256=digest.hexdigest(),
            storage_rel_path=stored.object_key,
            document_date=receipt_data.issue_date,
            review_status=review_status,
            ocr_status="ready",
            ocr_engine=(
                "RapidOCR ONNX CPU" if getattr(ocr, "ocr_used", False) else "PyMuPDF/UTF-8"
            ),
            page_count=len(pages) if pages else detected_document.page_count,
        )
        try:
            session.add(document)
            session.flush()
            persist_receipt(
                session,
                document,
                receipt_data,
                user_id=user.id,
                title=(Path(candidate.name).stem or candidate.name)[:300],
            )
            for page in pages:
                session.add(
                    DocumentPage(
                        id=str(uuid4()),
                        document_id=document_id,
                        page_number=page.page_number,
                        extracted_text=page.text,
                    )
                )
                for chunk_index, (content, char_start, char_end) in enumerate(
                    chunk_page_text(page.text)
                ):
                    session.add(
                        DocumentChunk(
                            id=str(uuid4()),
                            document_id=document_id,
                            page_number=page.page_number,
                            chunk_index=chunk_index,
                            content=content,
                            char_start=char_start,
                            char_end=char_end,
                        )
                    )
            session.commit()
            session.refresh(document)
            response.imported_items.append(
                FolderImportSuccessItem(
                    document_id=document_id,
                    name=candidate.name,
                    receipt_type=receipt_data.receipt_type,
                    receipt_number=receipt_data.receipt_number,
                    validation_warnings=list(receipt_data.validation_warnings_json),
                )
            )
        except Exception:
            session.rollback()
            try:
                batch_storage.delete(stored.object_key)
            except (OSError, StoragePathError):
                pass
            response.failed.append(_item(candidate.name, FolderImportReason.PERSISTENCE_FAILED))
            return False

        published[0] += stored.size_bytes
        response.imported += 1
        response.imported_documents.append(document_id)
        return False

    budget = BatchBudget(active_limits, now=now or time.monotonic)
    for candidate in enumerate_candidates(
        root=root,
        recursive=payload.recursive,
        response=response,
        budget=budget,
        limits=active_limits,
    ):
        try:
            budget.check_time()
        except ImportLimitExceeded as error:
            response.failed.append(_item(candidate.name, error.code))
            break
        if process(candidate):
            break
    return response


__all__ = [
    "BATCH_TIMEOUT_SECONDS",
    "MAX_IMPORT_BATCH_BYTES",
    "MAX_IMPORT_DEPTH",
    "MAX_IMPORT_FILES",
    "BatchBudget",
    "FolderImportInputError",
    "ImportLimits",
    "ImportLimitExceeded",
    "enumerate_candidates",
    "run_folder_import",
]
