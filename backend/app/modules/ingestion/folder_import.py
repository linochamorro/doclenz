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
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from uuid import uuid4

from sqlalchemy.orm import Session

from app.adapters.db.models import (
    Document,
    DocumentPage,
    User,
)
from app.adapters.ocr.local_ocr import LocalOcrAdapter
from app.adapters.ocr.model_assets import ModelProvisionError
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
    FolderPreviewIssue,
    FolderPreviewRequest,
    FolderPreviewResponse,
)
from app.modules.ingestion.validation import (
    MAX_DOCUMENT_BYTES,
    SUPPORTED_EXTENSIONS,
    DetectedDocument,
    DocumentValidationError,
    validate_staged_upload,
)
from app.modules.receipts.service import persist_receipt
from app.modules.search.embedding_index import assign_embeddings, build_page_chunks
from app.ports import EmbeddingPort, OcrPage, OcrPort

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


BATCH_EXTENSIONS = frozenset({".pdf", ".png", ".jpg", ".jpeg", ".webp"})


@dataclass(frozen=True, slots=True)
class StagedUpload:
    """Archivo ya recibido en el staging confinado del almacenamiento."""

    name: str
    path: Path
    size: int


@dataclass
class _BatchProcessor:
    """Procesa un archivo con el pipeline común de validación, OCR y persistencia."""

    session: Session
    user: User
    storage: LocalQuotaStorageAdapter
    response: FolderImportResponse
    ocr: OcrPort
    embedding_adapter: EmbeddingPort | None
    review_status: str
    published_bytes: int = 0

    def process(
        self, *, name: str, chunks: Callable[[], Iterator[bytes]]
    ) -> bool:
        """Importa un archivo; devuelve ``True`` si el lote debe detenerse."""

        digest = hashlib.sha256()
        detected: DetectedDocument | None = None
        classified: ReceiptData | None = None
        pages: list[OcrPage] = []

        def staged_chunks() -> Iterator[bytes]:
            for piece in chunks():
                digest.update(piece)
                yield piece

        def validate(temp_path: Path) -> None:
            """Valida, hace OCR y clasifica antes de publicar (PRE-04)."""

            nonlocal detected, classified, pages
            detected = validate_staged_upload(temp_path, name)
            content = temp_path.read_bytes()
            try:
                extracted, classified = extract_and_classify(
                    self.ocr, content, detected.media_type
                )
                pages = list(extracted)
            except ModelProvisionError:
                raise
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
            stored = self.storage.store_stream(
                staged_chunks(),
                "application/octet-stream",
                object_key,
                max_bytes=MAX_DOCUMENT_BYTES,
                validate_staged=validate,
            )
        except StorageQuotaExceeded:
            self.response.failed.append(_item(name, FolderImportReason.QUOTA_EXCEEDED))
            return True
        except DiskReserveProtected:
            self.response.failed.append(
                _item(name, FolderImportReason.DISK_RESERVE_PROTECTED)
            )
            return True
        except StorageObjectTooLarge:
            self.response.failed.append(_item(name, FolderImportReason.FILE_TOO_LARGE))
            return False
        except FolderReceiptRejection as error:
            self.response.failed.append(_item(name, error.code))
            return False
        except DocumentValidationError as error:
            reason = {
                "FILE_TOO_LARGE": FolderImportReason.FILE_TOO_LARGE,
                "INVALID_UPLOAD": FolderImportReason.INVALID_UPLOAD,
            }.get(error.code, FolderImportReason.UNSUPPORTED_MEDIA_TYPE)
            self.response.failed.append(_item(name, reason))
            return False
        except (StoragePathError, OSError, ValueError):
            self.response.failed.append(_item(name, FolderImportReason.INVALID_UPLOAD))
            return False

        detected_document = detected
        receipt_data = classified
        if detected_document is None or receipt_data is None:
            self.response.failed.append(_item(name, FolderImportReason.INVALID_UPLOAD))
            return False

        document_id = str(uuid4())
        title = (Path(name).stem or name)[:300]
        page_rows = [
            DocumentPage(
                id=str(uuid4()),
                document_id=document_id,
                page_number=page.page_number,
                extracted_text=page.text,
            )
            for page in pages
        ]
        chunk_rows = build_page_chunks(document_id, pages)
        if self.embedding_adapter is not None:
            assign_embeddings(chunk_rows, self.embedding_adapter)
        document = Document(
            id=document_id,
            profile_id=receipt_data.receipt_type,
            uploaded_by=self.user.id,
            title=title,
            original_filename=name,
            mime_type=detected_document.media_type,
            detected_format=detected_document.detected_format,
            size_bytes=stored.size_bytes,
            sha256=digest.hexdigest(),
            storage_rel_path=stored.object_key,
            document_date=receipt_data.issue_date,
            review_status=self.review_status,
            ocr_status="ready",
            ocr_engine=(
                "RapidOCR ONNX CPU"
                if getattr(self.ocr, "ocr_used", False)
                else "PyMuPDF/UTF-8"
            ),
            page_count=len(pages) if pages else detected_document.page_count,
        )
        try:
            self.session.add(document)
            self.session.flush()
            persist_receipt(
                self.session,
                document,
                receipt_data,
                user_id=self.user.id,
                title=title,
                embedding_adapter=self.embedding_adapter,
            )
            self.session.add_all(page_rows)
            self.session.add_all(chunk_rows)
            self.session.commit()
            self.session.refresh(document)
            self.response.imported_items.append(
                FolderImportSuccessItem(
                    document_id=document_id,
                    name=name,
                    receipt_type=receipt_data.receipt_type,
                    receipt_number=receipt_data.receipt_number,
                    validation_warnings=list(receipt_data.validation_warnings_json),
                )
            )
        except Exception:
            self.session.rollback()
            try:
                self.storage.delete(stored.object_key)
            except (OSError, StoragePathError):
                pass
            self.response.failed.append(
                _item(name, FolderImportReason.PERSISTENCE_FAILED)
            )
            return False

        self.published_bytes += stored.size_bytes
        self.response.imported += 1
        self.response.imported_documents.append(document_id)
        return False


def _batch_storage(
    storage: LocalQuotaStorageAdapter, published_bytes: Callable[[], int]
) -> LocalQuotaStorageAdapter:
    base_used = storage.metrics().used_bytes

    def used_provider() -> int:
        return base_used + published_bytes()

    return LocalQuotaStorageAdapter(
        storage.root,
        quota_bytes=storage.quota_bytes,
        reserve_bytes=storage.reserve_bytes,
        used_bytes_provider=used_provider,
    )


def _make_processor(
    *,
    session: Session,
    user: User,
    storage: LocalQuotaStorageAdapter,
    response: FolderImportResponse,
    ocr: OcrPort,
    embedding_adapter: EmbeddingPort | None,
    review_status: str,
) -> _BatchProcessor:
    """Construye un procesador de lote con cuota incremental compartida."""

    processor = _BatchProcessor(
        session=session,
        user=user,
        storage=storage,
        response=response,
        ocr=ocr,
        embedding_adapter=embedding_adapter,
        review_status=review_status,
    )
    processor.storage = _batch_storage(storage, lambda: processor.published_bytes)
    return processor


@dataclass
class FolderImportStreamPlan:
    """Estado validado antes de abrir el NDJSON, sin sesión de base de datos.

    La enumeración se materializa para conocer ``total`` y para que cualquier
    error de ruta se resuelva **antes** de enviar el primer byte del stream. La
    sesión de persistencia se abre después, dentro del generador, con la
    ``session_factory`` de la aplicación.
    """

    response: FolderImportResponse
    candidates: list[_Candidate]
    budget: BatchBudget
    storage: LocalQuotaStorageAdapter
    ocr: OcrPort
    embedding_adapter: EmbeddingPort | None
    review_status: str


def plan_folder_import(
    *,
    storage: LocalQuotaStorageAdapter,
    policy: FolderPathPolicy,
    payload: FolderImportRequest,
    limits: ImportLimits | None = None,
    now: Callable[[], float] | None = None,
    ocr_adapter: OcrPort | None = None,
    embedding_adapter: EmbeddingPort | None = None,
) -> FolderImportStreamPlan:
    """Valida, confina y enumera la carpeta antes de transmitir progreso."""

    response = FolderImportResponse(
        imported=0,
        total_found=0,
        imported_documents=[],
        skipped=[],
        failed=[],
    )
    root = resolve_import_root(payload.folder_path, policy)
    # Fuerza la lectura de métricas antes de transmitir; un fallo del adaptador
    # mantiene el `503 STORAGE_UNAVAILABLE` previo al stream.
    storage.metrics()
    active_limits = limits or ImportLimits()
    budget = BatchBudget(active_limits, now=now or time.monotonic)
    candidates = list(
        enumerate_candidates(
            root=root,
            recursive=payload.recursive,
            response=response,
            budget=budget,
            limits=active_limits,
        )
    )
    return FolderImportStreamPlan(
        response=response,
        candidates=candidates,
        budget=budget,
        storage=storage,
        ocr=ocr_adapter if ocr_adapter is not None else LocalOcrAdapter(),
        embedding_adapter=embedding_adapter,
        review_status="draft" if payload.as_draft else "confirmed",
    )


def stream_folder_import(
    *, plan: FolderImportStreamPlan, session: Session, user: User
) -> Iterator[dict[str, object]]:
    """Emite eventos NDJSON lógicos reutilizando el pipeline del lote.

    Solo expone nombres saneados (``_safe_name``) y códigos estables; nunca
    rutas del host ni texto de excepciones. La sesión recibida debe ser propia
    del generador (no la del request, que FastAPI cierra antes del stream).
    """

    processor = _make_processor(
        session=session,
        user=user,
        storage=plan.storage,
        response=plan.response,
        ocr=plan.ocr,
        embedding_adapter=plan.embedding_adapter,
        review_status=plan.review_status,
    )
    total = len(plan.candidates)
    first_name = plan.candidates[0].name if plan.candidates else ""
    yield {
        "type": "progress",
        "processed": 0,
        "total": total,
        "current_name": first_name,
    }
    for index, candidate in enumerate(plan.candidates, start=1):
        try:
            plan.budget.check_time()
        except ImportLimitExceeded as error:
            plan.response.failed.append(_item(candidate.name, error.code))
            break
        stopped = processor.process(
            name=candidate.name,
            chunks=partial(_read_confined, candidate.path, _READ_CHUNK_BYTES),
        )
        next_name = (
            plan.candidates[index].name
            if (not stopped and index < total)
            else ""
        )
        yield {
            "type": "progress",
            "processed": index,
            "total": total,
            "current_name": next_name,
        }
        if stopped:
            break
    yield {
        "type": "complete",
        "summary": plan.response.model_dump(mode="json"),
    }


def _read_path(path: Path) -> Iterator[bytes]:
    with path.open("rb") as stream:
        while chunk := stream.read(_READ_CHUNK_BYTES):
            yield chunk


def preview_folder(
    *,
    policy: FolderPathPolicy,
    payload: FolderPreviewRequest,
    limits: ImportLimits | None = None,
    now: Callable[[], float] | None = None,
) -> FolderPreviewResponse:
    """Resume una carpeta con la misma política y presupuesto que la importación.

    No lee archivos ni ejecuta OCR: solo enumera el árbol confinado y devuelve
    nombres saneados. Las rutas reales nunca salen de este módulo.
    """

    root = resolve_import_root(payload.folder_path, policy)
    response = FolderImportResponse(
        imported=0,
        total_found=0,
        imported_documents=[],
        skipped=[],
        failed=[],
    )
    active_limits = limits or ImportLimits()
    budget = BatchBudget(active_limits, now=now or time.monotonic)
    files = [
        candidate.name
        for candidate in enumerate_candidates(
            root=root,
            recursive=payload.recursive,
            response=response,
            budget=budget,
            limits=active_limits,
        )
    ]
    issues = [
        FolderPreviewIssue(name=item.name, reason=item.reason)
        for item in (*response.skipped, *response.failed)
    ]
    return FolderPreviewResponse(
        folder_name=_safe_name(root.name or "folder"),
        supported_count=len(files),
        ignored_count=len(issues),
        files=files,
        issues=issues,
    )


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
    embedding_adapter: EmbeddingPort | None = None,
) -> FolderImportResponse:
    """Importa una carpeta completa y devuelve el resumen ``continue-on-error``."""

    response = FolderImportResponse(
        imported=0,
        total_found=0,
        imported_documents=[],
        skipped=[],
        failed=[],
    )
    root = resolve_import_root(payload.folder_path, policy)
    active_limits = limits or ImportLimits()
    processor = _make_processor(
        session=session,
        user=user,
        storage=storage,
        response=response,
        ocr=ocr_adapter if ocr_adapter is not None else LocalOcrAdapter(),
        embedding_adapter=embedding_adapter,
        review_status="draft" if payload.as_draft else "confirmed",
    )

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
        if processor.process(
            name=candidate.name,
            chunks=partial(_read_confined, candidate.path, _READ_CHUNK_BYTES),
        ):
            break
    return response


def run_staged_import(
    *,
    session: Session,
    user: User,
    storage: LocalQuotaStorageAdapter,
    uploads: Sequence[StagedUpload],
    limits: ImportLimits | None = None,
    now: Callable[[], float] | None = None,
    ocr_adapter: OcrPort | None = None,
    embedding_adapter: EmbeddingPort | None = None,
    as_draft: bool = True,
) -> FolderImportResponse:
    """Procesa archivos ya recibidos por multipart con el pipeline de lote.

    Reutiliza exactamente la misma validación, OCR, extracción, persistencia y
    presupuesto que ``run_folder_import``; el modo ``draft`` es obligatorio para
    la revisión posterior en ``/import-review``.
    """

    active_limits = limits or ImportLimits()
    if len(uploads) > active_limits.max_files:
        raise ImportLimitExceeded(FolderImportReason.TOO_MANY_FILES)
    if sum(upload.size for upload in uploads) > active_limits.max_batch_bytes:
        raise ImportLimitExceeded(FolderImportReason.BATCH_TOO_LARGE)

    response = FolderImportResponse(
        imported=0,
        total_found=len(uploads),
        imported_documents=[],
        skipped=[],
        failed=[],
    )
    if not uploads:
        raise FolderImportInputError("NO_FILES")

    processor = _BatchProcessor(
        session=session,
        user=user,
        storage=storage,
        response=response,
        ocr=ocr_adapter if ocr_adapter is not None else LocalOcrAdapter(),
        embedding_adapter=embedding_adapter,
        review_status="draft" if as_draft else "confirmed",
    )
    processor.storage = _batch_storage(storage, lambda: processor.published_bytes)
    budget = BatchBudget(active_limits, now=now or time.monotonic)

    for upload in uploads:
        name = _safe_name(upload.name)
        if Path(name).suffix.casefold() not in BATCH_EXTENSIONS:
            response.skipped.append(_item(name, FolderImportReason.UNSUPPORTED_EXTENSION))
            continue
        if upload.size < 1:
            response.failed.append(_item(name, FolderImportReason.INVALID_UPLOAD))
            continue
        if upload.size > MAX_DOCUMENT_BYTES:
            response.failed.append(_item(name, FolderImportReason.FILE_TOO_LARGE))
            continue
        try:
            budget.check_time()
            budget.account(upload.size)
        except ImportLimitExceeded as error:
            response.failed.append(_item(name, error.code))
            continue
        if processor.process(
            name=name,
            chunks=partial(_read_path, upload.path),
        ):
            break
    return response


__all__ = [
    "BATCH_EXTENSIONS",
    "BATCH_TIMEOUT_SECONDS",
    "MAX_IMPORT_BATCH_BYTES",
    "MAX_IMPORT_DEPTH",
    "MAX_IMPORT_FILES",
    "BatchBudget",
    "FolderImportInputError",
    "FolderImportStreamPlan",
    "ImportLimits",
    "ImportLimitExceeded",
    "StagedUpload",
    "enumerate_candidates",
    "plan_folder_import",
    "preview_folder",
    "run_folder_import",
    "run_staged_import",
    "stream_folder_import",
]
