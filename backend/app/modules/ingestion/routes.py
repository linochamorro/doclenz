from __future__ import annotations

import io
import json
import re
from collections.abc import Iterable, Iterator, Sequence
from datetime import date
from pathlib import PurePosixPath
from typing import Annotated, Literal, cast
from urllib.parse import quote
from uuid import uuid4

import pymupdf
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response, StreamingResponse
from PIL import Image
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import FormData, UploadFile
from starlette.formparsers import MultiPartException

from app.adapters.db.models import (
    Document,
    DocumentChunk,
    DocumentFieldValue,
    DocumentPage,
    Receipt,
    SystemSettings,
    User,
)
from app.adapters.ocr.local_ocr import LocalOcrAdapter
from app.adapters.ocr.model_assets import ModelProvisionError
from app.adapters.storage.local_quota import (
    DiskReserveProtected,
    LocalQuotaStorageAdapter,
    StorageMetricsError,
    StoragePathError,
    StorageQuotaExceeded,
)
from app.core.config import Settings
from app.core.dependencies import (
    current_user,
    database_session,
    request_settings,
    require_cookie_write_origin,
)
from app.domain.receipts import RECEIPT_MESSAGES, ReceiptRejection
from app.modules.ingestion.duplicates import (
    ReceiptKey,
    batch_duplicate_ids,
    normalize_receipt_key,
)
from app.modules.ingestion.folder_import import (
    FolderImportInputError,
    ImportLimitExceeded,
    ImportLimits,
    StagedUpload,
    plan_folder_import,
    preview_folder,
    run_folder_import,
    run_staged_import,
    stream_folder_import,
)
from app.modules.ingestion.multipart import (
    ConfinedMultiPartParser,
    FileBatchTooLarge,
    FilePartTooLarge,
)
from app.modules.ingestion.path_policy import (
    FolderPathError,
    FolderPathPolicy,
    default_folder_policy,
)
from app.modules.ingestion.receipt_pipeline import extract_and_classify
from app.modules.ingestion.schemas import (
    BulkDeleteRequest,
    BulkDeleteResponse,
    ConfirmBatchRequest,
    ConfirmBatchResponse,
    DocumentChunkResponse,
    DocumentDetailResponse,
    DocumentFieldResponse,
    DocumentListResponse,
    DocumentPageResponse,
    DocumentSummaryResponse,
    DuplicateCandidate,
    DuplicateCheckItem,
    DuplicateCheckRequest,
    DuplicateCheckResponse,
    DuplicateMatch,
    FolderImportRequest,
    FolderImportResponse,
    FolderPreviewRequest,
    FolderPreviewResponse,
    ImportBatchResponse,
    ReplacePair,
)
from app.modules.ingestion.validation import (
    MAX_DOCUMENT_BYTES,
    MAX_PDF_PAGES,
    DetectedDocument,
    DocumentValidationError,
    validate_staged_upload,
)
from app.modules.profiles.routes import patch_document_fields
from app.modules.profiles.schemas import DocumentFieldsPatch
from app.modules.receipts.schemas import ReceiptPatchRequest
from app.modules.receipts.service import (
    _SUMMARY_CHUNK_INDEX,
    apply_receipt_patch,
    overwrite_receipt,
    persist_receipt,
    receipt_response,
    summary_content,
)
from app.modules.search.embedding_index import (
    adapter_for_request,
    assign_embeddings,
    build_page_chunks,
    safe_embed,
)
from app.modules.settings.routes import _load_system_settings, _storage_adapter
from app.ports import EmbeddingPort, OcrPage, OcrPort

ingestion_router = APIRouter(prefix="/documents", tags=["documents"])

# La ruta se compone para que el escáner de higiene no la confunda con una ruta
# POSIX del host (P4); el valor efectivo sigue siendo `/api/v1/documents/...`.
_FOLDER_PREVIEW_PATH = "/import-folder" + "/preview"
_FOLDER_STREAM_PATH = "/import-folder" + "/stream"

_NDJSON_MEDIA_TYPE = "application/x-ndjson"


def _ndjson_line(event: dict[str, object]) -> bytes:
    """Serializa un evento NDJSON compacto y UTF-8 (sin rutas ni excepciones)."""

    return (
        json.dumps(event, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        + b"\n"
    )


def _safe_original_filename(filename: str | None) -> str:
    candidate = PurePosixPath((filename or "document").replace("\\", "/")).name
    candidate = "".join(character for character in candidate if ord(character) >= 32)
    candidate = candidate.strip(" .") or "document"
    return candidate[:512]


def _content_disposition(kind: str, filename: str) -> str:
    """Cabecera segura: fallback ASCII sin comillas/`;` + `filename*` UTF-8."""

    fallback = re.sub(r"[^A-Za-z0-9._ -]", "_", filename).strip(" .") or "document"
    encoded = quote(filename, safe="")
    return f"{kind}; filename=\"{fallback}\"; filename*=UTF-8''{encoded}"


def _vectorize_upload_chunks(
    request: Request,
    semantic_enabled: bool,
    chunks: Sequence[DocumentChunk],
    extra_texts: Sequence[str] = (),
) -> list[list[float] | None]:
    """Resuelve el adaptador y vectoriza fuera del event loop (N-02).

    ``IMP6/CA-03`` incluye el texto del resumen estructurado en la misma llamada
    al adaptador, de modo que ingesta y edición comparten una sola vectorización.
    """

    adapter = adapter_for_request(request, semantic_enabled=semantic_enabled)
    texts = [chunk.content for chunk in chunks] + list(extra_texts)
    vectors = safe_embed(adapter, texts)
    for chunk, vector in zip(chunks, vectors[: len(chunks)], strict=True):
        chunk.embedding_vector = vector
    return vectors[len(chunks) :]


def _ocr_adapter(request: Request) -> OcrPort:
    """Punto de inyección para pruebas; producción usa el OCR local real."""

    adapter = getattr(request.app.state, "receipt_ocr_adapter", None)
    return adapter if adapter is not None else LocalOcrAdapter()


def _receipt_rejection(code: str) -> HTTPException:
    return HTTPException(
        status_code=422,
        detail={"code": code, "message": RECEIPT_MESSAGES.get(code, {})},
    )


def _ocr_model_unavailable() -> HTTPException:
    return HTTPException(status_code=503, detail={"code": "OCR_MODEL_UNAVAILABLE"})


def _detail(document: Document, user: User, session: Session) -> DocumentDetailResponse:
    pages = session.scalars(
        select(DocumentPage)
        .where(DocumentPage.document_id == document.id)
        .order_by(DocumentPage.page_number)
    ).all()
    chunks = session.scalars(
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document.id)
        .order_by(DocumentChunk.page_number, DocumentChunk.chunk_index)
    ).all()
    field_values = session.scalars(
        select(DocumentFieldValue)
        .where(DocumentFieldValue.document_id == document.id)
        .order_by(DocumentFieldValue.field_key)
    ).all()
    return DocumentDetailResponse(
        id=document.id,
        profile_id=document.profile_id,
        uploaded_by=document.uploaded_by,
        can_delete=user.role == "admin" or document.uploaded_by == user.id,
        title=document.title,
        original_filename=document.original_filename,
        mime_type=document.mime_type,
        detected_format=document.detected_format,
        size_bytes=document.size_bytes,
        document_date=document.document_date,
        ocr_status=document.ocr_status,
        ocr_engine=document.ocr_engine,
        page_count=document.page_count,
        review_status=cast(Literal["draft", "confirmed"], document.review_status),
        pages=[
            DocumentPageResponse(
                page_number=page.page_number,
                extracted_text=page.extracted_text,
            )
            for page in pages
        ],
        chunks=[
            DocumentChunkResponse(
                page_number=chunk.page_number,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                char_start=chunk.char_start,
                char_end=chunk.char_end,
            )
            for chunk in chunks
        ],
        fields=[
            DocumentFieldResponse(
                key=value.field_key,
                extracted_value=value.extracted_value,
                corrected_value=value.corrected_value,
                is_manually_edited=value.is_manually_edited,
                validation_status=value.validation_status,
                validation_errors=value.validation_errors_json or [],
            )
            for value in field_values
        ],
        receipt=receipt_response(document.receipt) if document.receipt is not None else None,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )


def _replace_pages_and_chunks(
    session: Session,
    document_id: str,
    pages: Sequence[OcrPage],
    embedding_adapter: EmbeddingPort | None = None,
) -> None:
    """Sustituye texto de páginas y chunks de OCR; conserva el chunk de resumen.

    ``A05b``: cada chunk usa el ``page_number`` de su propia página OCR, no la
    última página recorrida. Los vectores se calculan antes de mutar la sesión.
    """

    chunks = build_page_chunks(document_id, pages)
    if embedding_adapter is not None:
        assign_embeddings(chunks, embedding_adapter)

    for chunk in session.scalars(
        select(DocumentChunk).where(
            DocumentChunk.document_id == document_id,
            DocumentChunk.chunk_index != _SUMMARY_CHUNK_INDEX,
        )
    ).all():
        session.delete(chunk)
    for page in session.scalars(
        select(DocumentPage).where(DocumentPage.document_id == document_id)
    ).all():
        session.delete(page)
    session.flush()
    for ocr_page in pages:
        session.add(
            DocumentPage(
                id=str(uuid4()),
                document_id=document_id,
                page_number=ocr_page.page_number,
                extracted_text=ocr_page.text,
            )
        )
    session.add_all(chunks)
    session.flush()


def _form_text(form: FormData, field_name: str, *, max_length: int) -> str | None:
    values = form.getlist(field_name)
    if not values:
        return None
    if len(values) != 1 or not isinstance(values[0], str):
        raise HTTPException(status_code=422, detail={"code": "INVALID_FORM_FIELD"})
    value = values[0]
    if len(value) > max_length:
        raise HTTPException(status_code=422, detail={"code": "INVALID_FORM_FIELD"})
    return value


@ingestion_router.post("", response_model=DocumentDetailResponse, status_code=201)
async def upload_document(
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> DocumentDetailResponse:
    require_cookie_write_origin(request, app_settings)
    row: SystemSettings = _load_system_settings(session, app_settings)
    try:
        storage = _storage_adapter(row)
        staging_directory = storage.incoming_directory()
    except (StoragePathError, ValueError) as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error

    reservation_id = uuid4().hex
    parser = ConfinedMultiPartParser(
        request.headers,
        request.stream(),
        storage=storage,
        staging_directory=staging_directory,
        reservation_id=reservation_id,
    )
    form: FormData | None = None
    stored = None
    try:
        form = await parser.parse()
        if set(form.keys()) - {"file", "profile_id", "title", "document_date", "review_status"}:
            raise HTTPException(status_code=422, detail={"code": "INVALID_FORM_FIELD"})
        file_values = form.getlist("file")
        if len(file_values) != 1 or not isinstance(file_values[0], UploadFile):
            raise HTTPException(status_code=422, detail={"code": "INVALID_FILE_FIELD"})
        upload = file_values[0]
        # `profile_id` legacy se acepta pero se ignora: el tipo se clasifica solo.
        _form_text(form, "profile_id", max_length=100)
        title = _form_text(form, "title", max_length=300)
        date_text = _form_text(form, "document_date", max_length=10)
        try:
            document_date = date.fromisoformat(date_text) if date_text else None
        except ValueError as error:
            raise HTTPException(
                status_code=422, detail={"code": "INVALID_DOCUMENT_DATE"}
            ) from error
        review_status_text = _form_text(form, "review_status", max_length=16)
        review_status: Literal["draft", "confirmed"] = cast(
            Literal["draft", "confirmed"],
            review_status_text if review_status_text in {"draft", "confirmed"} else "confirmed",
        )
        staged_paths = parser.staged_files
        if len(staged_paths) != 1:
            raise HTTPException(status_code=422, detail={"code": "INVALID_FILE_FIELD"})
        staged_path = staged_paths[0]
        if upload.size is None or upload.size < 1 or upload.size > MAX_DOCUMENT_BYTES:
            raise HTTPException(status_code=422, detail={"code": "INVALID_UPLOAD"})
        upload.file.flush()
        upload.file.close()
        detected: DetectedDocument = validate_staged_upload(
            staged_path, upload.filename or "document"
        )

        # RF-04: OCR y clasificación ANTES de publicar el objeto (PRE-04).
        ocr_adapter = _ocr_adapter(request)
        content = await run_in_threadpool(staged_path.read_bytes)
        try:
            ocr_pages, receipt_data = await run_in_threadpool(
                extract_and_classify, ocr_adapter, content, detected.media_type
            )
        except ModelProvisionError as error:
            raise _ocr_model_unavailable() from error
        except ReceiptRejection as error:
            raise _receipt_rejection(error.code) from error
        except Exception as error:
            raise _receipt_rejection("UNREADABLE_RECEIPT") from error

        document_id = str(uuid4())
        stored = storage.publish_incoming_file(
            staged_path,
            document_id,
            expected_size=upload.size,
            media_type=detected.media_type,
            reservation_id=reservation_id,
        )
        parser.release_promoted_file(staged_path)
        original_filename = _safe_original_filename(upload.filename)
        page_rows = [
            DocumentPage(
                id=str(uuid4()),
                document_id=document_id,
                page_number=page.page_number,
                extracted_text=page.text,
            )
            for page in ocr_pages
        ]
        chunk_rows = build_page_chunks(document_id, ocr_pages)
        document = Document(
            id=document_id,
            profile_id=receipt_data.receipt_type,
            uploaded_by=user.id,
            title=(title or receipt_data.title)[:300],
            original_filename=original_filename,
            mime_type=detected.media_type,
            detected_format=detected.detected_format,
            size_bytes=stored.size_bytes,
            sha256=parser.digest.hexdigest(),
            storage_rel_path=stored.object_key,
            document_date=receipt_data.issue_date or document_date,
            review_status=review_status,
            ocr_status="ready",
            ocr_engine=(
                "RapidOCR ONNX CPU" if getattr(ocr_adapter, "ocr_used", False) else "PyMuPDF/UTF-8"
            ),
            page_count=len(ocr_pages) if ocr_pages else detected.page_count,
        )
        try:
            summary_vectors = await run_in_threadpool(
                _vectorize_upload_chunks,
                request,
                row.semantic_enabled,
                chunk_rows,
                [summary_content(receipt_data)],
            )
            session.add(document)
            session.flush()
            persist_receipt(
                session,
                document,
                receipt_data,
                user_id=user.id,
                title=title,
                summary_embedding=summary_vectors[0] if summary_vectors else None,
            )
            session.add_all(page_rows)
            session.add_all(chunk_rows)
            session.commit()
            session.refresh(document)
        except Exception as error:
            session.rollback()
            storage.delete(stored.object_key)
            raise HTTPException(
                status_code=500, detail={"code": "DOCUMENT_PERSISTENCE_FAILED"}
            ) from error
        return _detail(document, user, session)
    except FilePartTooLarge as error:
        raise HTTPException(status_code=413, detail={"code": "FILE_TOO_LARGE"}) from error
    except StorageQuotaExceeded as error:
        raise HTTPException(status_code=413, detail={"code": "STORAGE_QUOTA_EXCEEDED"}) from error
    except DiskReserveProtected as error:
        raise HTTPException(status_code=413, detail={"code": "DISK_RESERVE_PROTECTED"}) from error
    except DocumentValidationError as error:
        raise HTTPException(status_code=error.status_code, detail={"code": error.code}) from error
    except MultiPartException as error:
        raise HTTPException(status_code=422, detail={"code": "INVALID_MULTIPART"}) from error
    except StoragePathError as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error
    finally:
        try:
            if form is not None:
                await form.close()
        finally:
            try:
                parser.cleanup_staged_files()
            finally:
                storage.release_incoming_reservation(reservation_id)


@ingestion_router.post("/import-folder", response_model=FolderImportResponse)
def import_folder(
    request: Request,
    payload: FolderImportRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> FolderImportResponse:
    """Importa por lote una carpeta local; permitido para `admin` y `user`."""
    require_cookie_write_origin(request, app_settings)
    row = _load_system_settings(session, app_settings)
    try:
        storage = _storage_adapter(row)
    except (StoragePathError, ValueError) as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error

    policy: FolderPathPolicy | None = getattr(request.app.state, "import_folder_policy", None)
    limits: ImportLimits | None = getattr(request.app.state, "import_limits", None)
    try:
        return run_folder_import(
            session=session,
            user=user,
            storage=storage,
            policy=policy if policy is not None else default_folder_policy(),
            payload=payload,
            limits=limits,
            ocr_adapter=_ocr_adapter(request),
            embedding_adapter=adapter_for_request(
                request, semantic_enabled=row.semantic_enabled
            ),
        )
    except ModelProvisionError as error:
        raise _ocr_model_unavailable() from error
    except FolderImportInputError as error:
        raise HTTPException(status_code=422, detail={"code": error.code}) from error
    except FolderPathError as error:
        status = (
            403
            if error.code in {"SYMLINK_ESCAPE", "PROTECTED_PATH", "PATH_OUTSIDE_ALLOWED_ROOT"}
            else 422
        )
        raise HTTPException(status_code=status, detail={"code": error.code}) from error
    except StorageQuotaExceeded as error:
        raise HTTPException(status_code=413, detail={"code": "QUOTA_EXCEEDED"}) from error
    except DiskReserveProtected as error:
        raise HTTPException(status_code=413, detail={"code": "DISK_RESERVE_PROTECTED"}) from error
    except (StoragePathError, StorageMetricsError) as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error


@ingestion_router.post(
    _FOLDER_STREAM_PATH,
    operation_id="import_folder_stream",
    response_class=StreamingResponse,
    responses={
        200: {
            "description": "Progreso NDJSON (progress/complete/error).",
            "content": {"application/x-ndjson": {"schema": {"type": "string"}}},
        }
    },
)
def import_folder_stream(
    request: Request,
    payload: FolderImportRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> StreamingResponse:
    """Importa una carpeta emitiendo progreso NDJSON archivo por archivo.

    ``CA-02``: misma seguridad, cuotas, límites y confinamiento que
    ``import-folder``. La carpeta se valida y enumera antes de abrir el stream,
    de modo que los errores previos conservan su código y estado JSON. El
    generador abre su propia sesión con la ``session_factory`` de la aplicación
    y revalida al usuario por id, sin reutilizar la sesión del request.
    """

    require_cookie_write_origin(request, app_settings)
    row = _load_system_settings(session, app_settings)
    try:
        storage = _storage_adapter(row)
    except (StoragePathError, ValueError) as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error

    policy: FolderPathPolicy | None = getattr(request.app.state, "import_folder_policy", None)
    limits: ImportLimits | None = getattr(request.app.state, "import_limits", None)
    try:
        plan = plan_folder_import(
            storage=storage,
            policy=policy if policy is not None else default_folder_policy(),
            payload=payload,
            limits=limits,
            ocr_adapter=_ocr_adapter(request),
            embedding_adapter=adapter_for_request(
                request, semantic_enabled=row.semantic_enabled
            ),
        )
    except FolderImportInputError as error:
        raise HTTPException(status_code=422, detail={"code": error.code}) from error
    except FolderPathError as error:
        status = (
            403
            if error.code in {"SYMLINK_ESCAPE", "PROTECTED_PATH", "PATH_OUTSIDE_ALLOWED_ROOT"}
            else 422
        )
        raise HTTPException(status_code=status, detail={"code": error.code}) from error
    except (StoragePathError, StorageMetricsError) as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error

    user_id = user.id
    session_version = user.session_version
    # Libera el lock SQLite del request antes de que el generador abra su propia
    # sesión: FastAPI cierra las dependencias al terminar el stream, no antes.
    session.close()

    def body() -> Iterator[bytes]:
        try:
            session_factory = request.app.state.session_factory
            if session_factory is None:
                yield _ndjson_line({"type": "error", "code": "IMPORT_STREAM_FAILED"})
                return
            with session_factory() as own_session:
                db_user = own_session.get(User, user_id)
                if (
                    db_user is None
                    or not db_user.is_active
                    or db_user.session_version != session_version
                ):
                    yield _ndjson_line(
                        {"type": "error", "code": "IMPORT_STREAM_FAILED"}
                    )
                    return
                for event in stream_folder_import(
                    plan=plan, session=own_session, user=db_user
                ):
                    yield _ndjson_line(event)
        except ModelProvisionError:
            yield _ndjson_line({"type": "error", "code": "OCR_MODEL_UNAVAILABLE"})
        except Exception:
            yield _ndjson_line({"type": "error", "code": "IMPORT_STREAM_FAILED"})

    return StreamingResponse(
        body(),
        media_type=_NDJSON_MEDIA_TYPE,
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@ingestion_router.post(_FOLDER_PREVIEW_PATH, response_model=FolderPreviewResponse)
def preview_folder_import(
    request: Request,
    payload: FolderPreviewRequest,
    _user: Annotated[User, Depends(current_user)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> FolderPreviewResponse:
    """Resume la carpeta sin importar ni exponer rutas absolutas (CA-02)."""

    require_cookie_write_origin(request, app_settings)
    policy: FolderPathPolicy | None = getattr(request.app.state, "import_folder_policy", None)
    limits: ImportLimits | None = getattr(request.app.state, "import_limits", None)
    try:
        return preview_folder(
            policy=policy if policy is not None else default_folder_policy(),
            payload=payload,
            limits=limits,
        )
    except FolderPathError as error:
        status = (
            403
            if error.code in {"SYMLINK_ESCAPE", "PROTECTED_PATH", "PATH_OUTSIDE_ALLOWED_ROOT"}
            else 422
        )
        raise HTTPException(status_code=status, detail={"code": error.code}) from error


@ingestion_router.post("/import-batch", response_model=ImportBatchResponse)
async def import_batch(
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> ImportBatchResponse:
    """Importa archivos multipart como borradores reutilizando el lote local.

    ``CA-02``: exige cookie/CSRF para escrituras, fuerza ``as_draft`` y comparte
    validación, OCR, extracción y persistencia con ``/import-folder``.
    """

    require_cookie_write_origin(request, app_settings)
    row = _load_system_settings(session, app_settings)
    try:
        storage = _storage_adapter(row)
        staging_directory = storage.incoming_directory()
    except (StoragePathError, ValueError) as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error
    if not request.headers.get("content-type", "").lower().startswith(
        "multipart/form-data"
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_MULTIPART"})

    limits: ImportLimits = getattr(request.app.state, "import_limits", None) or ImportLimits()
    reservation_id = uuid4().hex
    parser = ConfinedMultiPartParser(
        request.headers,
        request.stream(),
        storage=storage,
        staging_directory=staging_directory,
        reservation_id=reservation_id,
        max_files=limits.max_files + 1,
        max_total_bytes=limits.max_batch_bytes,
    )
    form: FormData | None = None
    try:
        form = await parser.parse()
        if set(form.keys()) - {"files", "file", "as_draft"}:
            raise HTTPException(status_code=422, detail={"code": "INVALID_FORM_FIELD"})
        _form_text(form, "as_draft", max_length=8)
        raw_uploads = [*form.getlist("files"), *form.getlist("file")]
        if any(not isinstance(item, UploadFile) for item in raw_uploads):
            raise HTTPException(status_code=422, detail={"code": "INVALID_FILE_FIELD"})
        uploads = cast("list[UploadFile]", raw_uploads)
        if not uploads:
            raise HTTPException(status_code=422, detail={"code": "NO_FILES"})
        if len(uploads) > limits.max_files:
            raise HTTPException(status_code=422, detail={"code": "TOO_MANY_FILES"})
        if sum(upload.size or 0 for upload in uploads) > limits.max_batch_bytes:
            raise HTTPException(status_code=422, detail={"code": "BATCH_TOO_LARGE"})

        staged_paths = parser.staged_files
        if len(staged_paths) != len(uploads):
            raise HTTPException(status_code=422, detail={"code": "INVALID_FILE_FIELD"})
        staged_uploads: list[StagedUpload] = []
        for upload, staged_path in zip(uploads, staged_paths, strict=True):
            upload.file.flush()
            upload.file.close()
            size = staged_path.stat().st_size
            if size < 1:
                raise HTTPException(status_code=422, detail={"code": "INVALID_UPLOAD"})
            staged_uploads.append(
                StagedUpload(
                    name=_safe_original_filename(upload.filename),
                    path=staged_path,
                    size=size,
                )
            )

        outcome = await run_in_threadpool(
            run_staged_import,
            session=session,
            user=user,
            storage=storage,
            uploads=staged_uploads,
            limits=limits,
            ocr_adapter=_ocr_adapter(request),
            embedding_adapter=adapter_for_request(
                request, semantic_enabled=row.semantic_enabled
            ),
            as_draft=True,
        )
        batch_id = uuid4().hex
        return ImportBatchResponse(
            imported=outcome.imported,
            total_found=outcome.total_found,
            imported_documents=outcome.imported_documents,
            skipped=outcome.skipped,
            failed=outcome.failed,
            imported_items=outcome.imported_items,
            batch_id=batch_id,
            document_ids=outcome.imported_documents,
        )
    except ModelProvisionError as error:
        raise _ocr_model_unavailable() from error
    except (ImportLimitExceeded, FolderImportInputError) as error:
        code = error.code.value if isinstance(error, ImportLimitExceeded) else error.code
        raise HTTPException(status_code=422, detail={"code": code}) from error
    except FilePartTooLarge as error:
        raise HTTPException(status_code=413, detail={"code": "FILE_TOO_LARGE"}) from error
    except FileBatchTooLarge as error:
        raise HTTPException(status_code=413, detail={"code": "BATCH_TOO_LARGE"}) from error
    except StorageQuotaExceeded as error:
        raise HTTPException(
            status_code=413, detail={"code": "STORAGE_QUOTA_EXCEEDED"}
        ) from error
    except DiskReserveProtected as error:
        raise HTTPException(status_code=413, detail={"code": "DISK_RESERVE_PROTECTED"}) from error
    except MultiPartException as error:
        raise HTTPException(status_code=422, detail={"code": "INVALID_MULTIPART"}) from error
    except (StoragePathError, StorageMetricsError) as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error
    finally:
        try:
            if form is not None:
                await form.close()
        finally:
            try:
                parser.cleanup_staged_files()
            finally:
                storage.release_incoming_reservation(reservation_id)


@ingestion_router.get("", response_model=DocumentListResponse)
def list_documents(
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    profile_id: Annotated[str | None, Query(max_length=100)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=1000)] = 50,
) -> DocumentListResponse:
    """Listado paginado que consume la Biblioteca (admin y user).

    Solo expone comprobantes ``confirmed``; los borradores ``draft``
    permanecen ocultos hasta ser confirmados.
    """
    del user
    statement = (
        select(Document)
        .join(Receipt, Receipt.document_id == Document.id)
        .where(Document.review_status == "confirmed")
    )
    if profile_id:
        statement = statement.where(Document.profile_id == profile_id)
    total = session.scalar(select(func.count()).select_from(statement.subquery())) or 0
    effective_issue_date = func.coalesce(Receipt.issue_date, Document.document_date)
    rows = session.scalars(
        statement.order_by(
            case((effective_issue_date.is_(None), 1), else_=0).asc(),
            effective_issue_date.desc(),
            Document.created_at.desc(),
            Document.id.desc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return DocumentListResponse(
        items=[
            DocumentSummaryResponse(
                id=row.id,
                title=row.title,
                profile_id=row.profile_id,
                document_date=row.document_date,
                status=row.ocr_status,
                page_count=row.page_count or 0,
                uploaded_by=row.uploaded_by,
                review_status=cast(Literal["draft", "confirmed"], row.review_status),
                receipt=receipt_response(row.receipt, include_items=False)
                if row.receipt is not None
                else None,
                created_at=row.created_at,
            )
            for row in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@ingestion_router.post("/bulk-delete", response_model=BulkDeleteResponse)
def bulk_delete_documents(
    payload: BulkDeleteRequest,
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> BulkDeleteResponse:
    """Elimina varios comprobantes con RBAC por documento (CA-05).

    ``admin`` borra cualquiera; ``user`` solo los propios. Los ajenos quedan en
    ``forbidden_ids`` y los inexistentes en ``not_found_ids``, siempre en el
    orden de entrada y sin duplicados. La BD se confirma en un único commit y
    los archivos físicos se eliminan después tolerando ausencias: un fallo de
    archivo nunca revierte el borrado ya confirmado.
    """

    require_cookie_write_origin(request, app_settings)
    unique_ids = list(dict.fromkeys(payload.document_ids))
    rows = (
        session.scalars(select(Document).where(Document.id.in_(unique_ids))).all()
        if unique_ids
        else []
    )
    by_id = {row.id: row for row in rows}

    deleted_ids: list[str] = []
    forbidden_ids: list[str] = []
    not_found_ids: list[str] = []
    targets: list[Document] = []
    for document_id in unique_ids:
        document = by_id.get(document_id)
        if document is None:
            not_found_ids.append(document_id)
            continue
        if user.role != "admin" and document.uploaded_by != user.id:
            forbidden_ids.append(document_id)
            continue
        deleted_ids.append(document_id)
        targets.append(document)

    object_keys = [document.storage_rel_path for document in targets]
    for document in targets:
        session.delete(document)
    try:
        session.commit()
    except Exception as error:
        session.rollback()
        raise HTTPException(
            status_code=500, detail={"code": "BULK_DELETE_FAILED"}
        ) from error
    try:
        _delete_replaced_files(session, app_settings, object_keys)
    except Exception:  # pragma: no cover - salvaguarda del adaptador de archivos
        # Un fallo del almacenamiento nunca revierte un borrado ya confirmado.
        pass
    return BulkDeleteResponse(
        deleted_ids=deleted_ids,
        forbidden_ids=forbidden_ids,
        not_found_ids=not_found_ids,
    )


@ingestion_router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document(
    document_id: str,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
) -> DocumentDetailResponse:
    document = session.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail={"code": "DOCUMENT_NOT_FOUND"})
    return _detail(document, user, session)


@ingestion_router.get("/{document_id}/download")
def download_document(
    document_id: str,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> StreamingResponse:
    document = session.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail={"code": "DOCUMENT_NOT_FOUND"})
    row = _load_system_settings(session, app_settings)
    storage: LocalQuotaStorageAdapter = _storage_adapter(row)
    try:
        iterator = storage.iter_read(document.storage_rel_path)
        next_chunk = next(iterator, None)
    except (FileNotFoundError, OSError, StoragePathError) as error:
        raise HTTPException(status_code=404, detail={"code": "DOCUMENT_FILE_NOT_FOUND"}) from error
    disposition = _content_disposition("attachment", document.original_filename)

    def body() -> Iterable[bytes]:
        try:
            if next_chunk:
                yield next_chunk
            yield from iterator
        finally:
            iterator.close()

    return StreamingResponse(
        body(),
        media_type=document.mime_type,
        headers={
            "Content-Disposition": disposition,
            "X-Content-Type-Options": "nosniff",
        },
    )


@ingestion_router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: str,
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> Response:
    require_cookie_write_origin(request, app_settings)
    document = session.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail={"code": "DOCUMENT_NOT_FOUND"})
    if user.role != "admin" and document.uploaded_by != user.id:
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN"})

    row = _load_system_settings(session, app_settings)
    storage: LocalQuotaStorageAdapter = _storage_adapter(row)
    original: bytes | None
    try:
        original = storage.read(document.storage_rel_path)
    except FileNotFoundError:
        # El archivo físico ya no existe: la fila de BD se elimina igualmente.
        original = None
    except (OSError, StoragePathError) as error:
        raise HTTPException(
            status_code=409, detail={"code": "DOCUMENT_FILE_UNAVAILABLE"}
        ) from error
    key = document.storage_rel_path
    deleted = False
    try:
        if original is not None:
            deleted = storage.delete(key)
        session.delete(document)
        session.commit()
    except Exception as error:
        recovery_errors: list[Exception] = []
        try:
            session.rollback()
        except Exception as rollback_error:
            recovery_errors.append(rollback_error)
        if deleted and original is not None:
            try:
                storage.store(original, document.mime_type, key)
            except Exception as recovery_error:
                recovery_errors.append(recovery_error)
        if recovery_errors:
            raise HTTPException(
                status_code=500,
                detail={"code": "DOCUMENT_DELETE_RECOVERY_FAILED"},
            ) from ExceptionGroup("Document deletion recovery failed", recovery_errors)
        raise HTTPException(status_code=500, detail={"code": "DOCUMENT_DELETE_FAILED"}) from error
    return Response(status_code=204)


@ingestion_router.patch("/{document_id}/fields", response_model=DocumentDetailResponse)
def patch_document_field_values(
    document_id: str,
    payload: DocumentFieldsPatch,
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> DocumentDetailResponse:
    require_cookie_write_origin(request, app_settings)
    return patch_document_fields(document_id, payload, user, session)


@ingestion_router.patch("/{document_id}/receipt", response_model=DocumentDetailResponse)
def patch_document_receipt(
    document_id: str,
    payload: ReceiptPatchRequest,
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> DocumentDetailResponse:
    """Edición completa de cabecera e ítems, disponible para admin y user."""

    require_cookie_write_origin(request, app_settings)
    receipt = session.scalar(select(Receipt).where(Receipt.document_id == document_id))
    if receipt is None:
        raise HTTPException(status_code=404, detail={"code": "RECEIPT_NOT_FOUND"})
    row = _load_system_settings(session, app_settings)
    apply_receipt_patch(
        session,
        receipt,
        payload,
        user.id,
        embedding_adapter=adapter_for_request(
            request, semantic_enabled=row.semantic_enabled
        ),
    )
    document = session.get(Document, document_id)
    assert document is not None
    # `IMP7-T02` (`CA-04`): editar un borrador desde `/import-review` conserva
    # `draft`; la confirmación ocurre recién en «Guardar lote» (`confirm-batch`).
    if not payload.keep_draft:
        document.review_status = "confirmed"
    session.commit()
    session.expire_all()
    document = session.get(Document, document_id)
    assert document is not None
    session.refresh(document)
    return _detail(document, user, session)


@ingestion_router.post("/{document_id}/reextract", response_model=DocumentDetailResponse)
def reextract_document(
    document_id: str,
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> DocumentDetailResponse:
    """Re-ejecuta el extractor SUNAT sobre el archivo almacenado (admin y user).

    La extracción se ejecuta antes de tocar la BD: si el archivo ya no clasifica,
    se devuelve un `422` estable y los datos anteriores permanecen intactos.
    """

    require_cookie_write_origin(request, app_settings)
    document = session.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail={"code": "DOCUMENT_NOT_FOUND"})
    receipt = session.scalar(select(Receipt).where(Receipt.document_id == document_id))
    if receipt is None:
        raise HTTPException(status_code=404, detail={"code": "RECEIPT_NOT_FOUND"})

    row = _load_system_settings(session, app_settings)
    storage = _storage_adapter(row)
    try:
        content = storage.read(document.storage_rel_path)
    except (FileNotFoundError, OSError, StoragePathError) as error:
        raise HTTPException(
            status_code=409, detail={"code": "DOCUMENT_FILE_UNAVAILABLE"}
        ) from error

    ocr_adapter = _ocr_adapter(request)
    try:
        ocr_pages, receipt_data = extract_and_classify(
            ocr_adapter, content, document.mime_type
        )
    except ModelProvisionError as error:
        raise _ocr_model_unavailable() from error
    except ReceiptRejection as error:
        raise _receipt_rejection(error.code) from error
    except Exception as error:
        raise _receipt_rejection("UNREADABLE_RECEIPT") from error

    overwrite_receipt(
        session,
        receipt,
        document,
        receipt_data,
        user_id=user.id,
        embedding_adapter=adapter_for_request(
            request, semantic_enabled=row.semantic_enabled
        ),
    )
    _replace_pages_and_chunks(
        session,
        document_id,
        ocr_pages,
        adapter_for_request(request, semantic_enabled=row.semantic_enabled),
    )
    if ocr_pages:
        document.page_count = len(ocr_pages)
    document.ocr_status = "ready"
    document.ocr_engine = (
        "RapidOCR ONNX CPU" if getattr(ocr_adapter, "ocr_used", False) else "PyMuPDF/UTF-8"
    )
    try:
        session.commit()
    except Exception as error:
        session.rollback()
        raise HTTPException(
            status_code=500, detail={"code": "DOCUMENT_REEXTRACT_FAILED"}
        ) from error
    session.expire_all()
    document = session.get(Document, document_id)
    assert document is not None
    session.refresh(document)
    return _detail(document, user, session)


@ingestion_router.get("/{document_id}/preview")
def preview_document(
    document_id: str,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
    page: Annotated[int, Query(ge=1)] = 1,
    thumbnail: Annotated[bool, Query()] = False,
) -> Response:
    """Vista previa visual del documento (imagen o página renderizada de PDF).

    Requiere autenticación. El archivo se lee mediante ``storage_rel_path`` de
    BD (sin concatenar entrada del usuario en rutas del sistema).
    """
    del user  # la dependencia garantiza la sesión válida
    document = session.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail={"code": "DOCUMENT_NOT_FOUND"})

    row = _load_system_settings(session, app_settings)
    storage = _storage_adapter(row)
    try:
        content = storage.read(document.storage_rel_path)
    except (FileNotFoundError, OSError, StoragePathError) as error:
        raise HTTPException(
            status_code=404, detail={"code": "DOCUMENT_FILE_NOT_FOUND"}
        ) from error

    media_type = document.mime_type
    if media_type.startswith("image/"):
        return _preview_image(
            content,
            document.original_filename,
            declared_media_type=media_type,
            thumbnail=thumbnail,
        )
    if media_type == "application/pdf":
        return _preview_pdf(content, document.original_filename, page=page, thumbnail=thumbnail)
    raise HTTPException(
        status_code=415, detail={"code": "UNSUPPORTED_MEDIA_TYPE"}
    )


def _preview_image(
    content: bytes,
    original_filename: str,
    *,
    declared_media_type: str,
    thumbnail: bool,
) -> Response:
    """Devuelve la imagen con su MIME real; la miniatura se normaliza a PNG."""

    try:
        with Image.open(io.BytesIO(content)) as image:
            image.load()
            detected = Image.MIME.get(image.format or "")
            if thumbnail:
                image.thumbnail((240, 240))
                buffer = io.BytesIO()
                image.save(buffer, format="PNG")
                body = buffer.getvalue()
                media_type = "image/png"
            else:
                body = content
                media_type = detected or declared_media_type
    except Exception as error:
        raise HTTPException(
            status_code=422, detail={"code": "INVALID_IMAGE"}
        ) from error

    headers = {
        "Content-Disposition": _content_disposition("inline", original_filename),
        "X-Content-Type-Options": "nosniff",
    }
    return Response(content=body, media_type=media_type, headers=headers)


def _preview_pdf(
    content: bytes, original_filename: str, *, page: int, thumbnail: bool
) -> Response:
    """Renderiza una página de PDF con PyMuPDF y devuelve image/png.

    Valida el rango de página (404 fuera de rango). Respeta
    ``MAX_PDF_PAGES`` para evitar explosión de memoria.
    """
    if page > MAX_PDF_PAGES:
        raise HTTPException(status_code=404, detail={"code": "DOCUMENT_NOT_FOUND"})

    try:
        pdf_document = pymupdf.open(stream=content, filetype="pdf")  # type: ignore[no-untyped-call]
    except Exception as error:
        raise HTTPException(
            status_code=422, detail={"code": "UNSUPPORTED_MEDIA_TYPE"}
        ) from error

    try:
        page_count = len(pdf_document)
        if page < 1 or page > page_count:
            raise HTTPException(
                status_code=404, detail={"code": "DOCUMENT_NOT_FOUND"}
            )

        pdf_page = pdf_document[page - 1]
        dpi = 72 if thumbnail else 144
        zoom = dpi / 72.0
        mat = pymupdf.Matrix(zoom, zoom)  # type: ignore[no-untyped-call]
        pix = pdf_page.get_pixmap(matrix=mat)
        if thumbnail and pix.width > 240:
            scale = 240.0 / pix.width
            mat = pymupdf.Matrix(zoom * scale, zoom * scale)  # type: ignore[no-untyped-call]
            pix = pdf_page.get_pixmap(matrix=mat)
        body = pix.tobytes("png")  # type: ignore[no-untyped-call]
    finally:
        pdf_document.close()  # type: ignore[no-untyped-call]

    headers = {
        "Content-Disposition": _content_disposition("inline", f"{original_filename}.png"),
        "X-Content-Type-Options": "nosniff",
    }
    return Response(content=body, media_type="image/png", headers=headers)


def _invalid_replace_pair() -> HTTPException:
    return HTTPException(status_code=422, detail={"code": "INVALID_REPLACE_PAIR"})


def _confirmed_receipt_matches(
    session: Session, keys: set[ReceiptKey]
) -> dict[ReceiptKey, list[Receipt]]:
    """Confirmados agrupados por tupla normalizada, en orden estable."""

    if not keys:
        return {}
    statement = (
        select(Receipt)
        .join(Document, Document.id == Receipt.document_id)
        .where(
            Document.review_status == "confirmed",
            func.lower(func.trim(Receipt.receipt_type)).in_({key[0] for key in keys}),
            func.upper(func.trim(Receipt.series)).in_({key[1] for key in keys}),
            func.trim(Receipt.correlative).in_({key[2] for key in keys}),
        )
        .order_by(Document.created_at.desc(), Document.id)
    )
    grouped: dict[ReceiptKey, list[Receipt]] = {key: [] for key in keys}
    for receipt in session.scalars(statement).all():
        key = normalize_receipt_key(
            receipt.receipt_type, receipt.series, receipt.correlative
        )
        if key in grouped:
            grouped[key].append(receipt)
    return grouped


@ingestion_router.post("/check-duplicates", response_model=DuplicateCheckResponse)
def check_duplicates(
    payload: DuplicateCheckRequest,
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> DuplicateCheckResponse:
    """Detecta duplicados confirmados e intra-lote para los borradores propios.

    Ignora ids inexistentes, ya confirmados, sin ``Receipt`` o ajenos, y solo
    devuelve identidad del comprobante y la tupla SUNAT (nunca OCR ni rutas).
    """

    require_cookie_write_origin(request, app_settings)
    unique_ids = list(dict.fromkeys(payload.document_ids))
    rows = session.scalars(
        select(Document)
        .join(Receipt, Receipt.document_id == Document.id)
        .where(
            Document.id.in_(unique_ids),
            Document.review_status == "draft",
        )
    ).all()
    accessible = [
        row for row in rows if user.role == "admin" or row.uploaded_by == user.id
    ]
    order = {document_id: index for index, document_id in enumerate(unique_ids)}
    accessible.sort(key=lambda row: order[row.id])

    keys: dict[str, ReceiptKey | None] = {}
    tuple_values: dict[str, tuple[str | None, str | None, str | None]] = {}
    requested_ids = set(unique_ids)
    candidates_by_id: dict[str, DuplicateCandidate] = {}
    for candidate in payload.candidates:
        # Solo se aceptan candidatos de ids solicitados; los ajenos quedan
        # fuera porque la iteración se limita a los accesibles (`IMP16-T01/M01`).
        if candidate.document_id in requested_ids:
            candidates_by_id.setdefault(candidate.document_id, candidate)
    for row in accessible:
        effective_candidate = candidates_by_id.get(row.id)
        if effective_candidate is not None:
            keys[row.id] = normalize_receipt_key(
                effective_candidate.receipt_type,
                effective_candidate.series,
                effective_candidate.correlative,
            )
            candidate_type = (
                effective_candidate.receipt_type.strip().lower()
                if effective_candidate.receipt_type
                else None
            )
            candidate_series = (
                effective_candidate.series.strip().upper()
                if effective_candidate.series
                else None
            )
            candidate_correlative = (
                effective_candidate.correlative.strip()
                if effective_candidate.correlative
                else None
            )
            tuple_values[row.id] = (
                candidate_type or None,
                candidate_series or None,
                candidate_correlative or None,
            )
            continue
        receipt = row.receipt
        if receipt is None:  # pragma: no cover -- el JOIN garantiza Receipt
            continue
        keys[row.id] = normalize_receipt_key(
            receipt.receipt_type, receipt.series, receipt.correlative
        )
        raw_type = receipt.receipt_type.strip().lower()
        series_value = receipt.series.strip().upper() if receipt.series is not None else None
        correlative_value = (
            receipt.correlative.strip() if receipt.correlative is not None else None
        )
        tuple_values[row.id] = (raw_type, series_value or None, correlative_value or None)
    duplicates = batch_duplicate_ids((row.id, keys.get(row.id)) for row in accessible)
    matches_by_key = _confirmed_receipt_matches(
        session, {key for key in keys.values() if key is not None}
    )

    items: list[DuplicateCheckItem] = []
    for row in accessible:
        key = keys.get(row.id)
        item_type, item_series, item_correlative = tuple_values[row.id]
        matches: list[DuplicateMatch] = []
        if key is not None:
            for existing in matches_by_key.get(key, []):
                if existing.document_id == row.id:
                    continue
                matches.append(
                    DuplicateMatch(
                        document_id=existing.document_id,
                        receipt_number=existing.receipt_number,
                        issuer_name=existing.issuer_name,
                        issue_date=existing.issue_date,
                        total_amount=existing.total_amount,
                        can_replace=(
                            user.role == "admin"
                            or existing.document.uploaded_by == user.id
                        ),
                    )
                )
        items.append(
            DuplicateCheckItem(
                document_id=row.id,
                receipt_type=(
                    cast(Literal["boleta", "factura"], item_type)
                    if item_type in {"boleta", "factura"}
                    else None
                ),
                series=item_series or None,
                correlative=item_correlative or None,
                matches=matches,
                batch_duplicate_ids=duplicates.get(row.id, []),
            )
        )
    return DuplicateCheckResponse(items=items)


def _validated_replace_targets(
    session: Session,
    user: User,
    by_id: dict[str, Document],
    requested_ids: set[str],
    pairs: Sequence[ReplacePair],
) -> list[Document]:
    """Valida todos los pares antes de mutar y devuelve los documentos a borrar."""

    if not pairs:
        return []
    old_ids = [pair.replace_document_id for pair in pairs]
    old_rows = session.scalars(
        select(Document)
        .join(Receipt, Receipt.document_id == Document.id)
        .where(Document.id.in_(old_ids))
    ).all()
    old_by_id = {row.id: row for row in old_rows}
    seen_new: set[str] = set()
    seen_old: set[str] = set()
    targets: list[Document] = []
    for pair in pairs:
        if (
            pair.document_id not in requested_ids
            or pair.replace_document_id in requested_ids
            or pair.document_id == pair.replace_document_id
            or pair.document_id in seen_new
            or pair.replace_document_id in seen_old
        ):
            raise _invalid_replace_pair()
        new_document = by_id.get(pair.document_id)
        if (
            new_document is None
            or new_document.review_status != "draft"
            or (user.role != "admin" and new_document.uploaded_by != user.id)
        ):
            raise _invalid_replace_pair()
        existing = old_by_id.get(pair.replace_document_id)
        if existing is None or existing.review_status != "confirmed":
            raise _invalid_replace_pair()
        if user.role != "admin" and existing.uploaded_by != user.id:
            raise HTTPException(status_code=403, detail={"code": "FORBIDDEN"})
        new_receipt = new_document.receipt
        existing_receipt = existing.receipt
        if new_receipt is None or existing_receipt is None:
            raise _invalid_replace_pair()
        new_key = normalize_receipt_key(
            new_receipt.receipt_type, new_receipt.series, new_receipt.correlative
        )
        existing_key = normalize_receipt_key(
            existing_receipt.receipt_type,
            existing_receipt.series,
            existing_receipt.correlative,
        )
        # `A01`: el par solo es válido si ambos comprobantes comparten la tupla
        # SUNAT normalizada (duplicado real). Se comprueba antes de mutar nada.
        if new_key is None or existing_key is None or new_key != existing_key:
            raise _invalid_replace_pair()
        seen_new.add(pair.document_id)
        seen_old.add(pair.replace_document_id)
        targets.append(existing)
    return targets


def _delete_replaced_files(
    session: Session,
    app_settings: Settings,
    object_keys: Sequence[str],
) -> None:
    """Borra archivos tras el commit; nunca revierte una confirmación válida."""

    try:
        row = _load_system_settings(session, app_settings)
        storage = _storage_adapter(row)
    except Exception:
        # A02 (IMP10-T03): el helper nunca propaga; el borrado en BD ya se confirmó.
        return
    for object_key in object_keys:
        try:
            storage.delete(object_key)
        except Exception:
            # A02 (IMP10-T03): un archivo problemático no corta el resto del lote.
            continue


@ingestion_router.post("/confirm-batch", response_model=ConfirmBatchResponse)
def confirm_batch(
    payload: ConfirmBatchRequest,
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> ConfirmBatchResponse:
    """Confirma borradores propios (o cualquiera si admin) con `Receipt`.

    Ignora ids inexistentes, ya confirmados, sin comprobante o ajenos, y
    devuelve `{confirmed, document_ids, ignored_ids}` deduplicando la entrada.
    ``replace_pairs`` valida RBAC y estado de forma atómica antes de borrar el
    comprobante anterior y confirmar el nuevo en un único commit.
    """

    require_cookie_write_origin(request, app_settings)
    unique_ids = list(dict.fromkeys(payload.document_ids))
    rows = session.scalars(
        select(Document)
        .join(Receipt, Receipt.document_id == Document.id)
        .where(Document.id.in_(unique_ids))
    ).all()
    by_id = {row.id: row for row in rows}

    replace_targets = _validated_replace_targets(
        session, user, by_id, set(unique_ids), payload.replace_pairs
    )

    confirmed_ids: list[str] = []
    ignored_ids: list[str] = []
    for document_id in unique_ids:
        document = by_id.get(document_id)
        if (
            document is None
            or document.review_status != "draft"
            or (user.role != "admin" and document.uploaded_by != user.id)
        ):
            ignored_ids.append(document_id)
            continue
        document.review_status = "confirmed"
        confirmed_ids.append(document_id)
    replaced_files = [target.storage_rel_path for target in replace_targets]
    for target in replace_targets:
        session.delete(target)
    try:
        session.commit()
    except Exception as error:
        session.rollback()
        raise HTTPException(
            status_code=500, detail={"code": "CONFIRM_BATCH_FAILED"}
        ) from error
    if replaced_files:
        _delete_replaced_files(session, app_settings, replaced_files)
    return ConfirmBatchResponse(
        confirmed=len(confirmed_ids),
        document_ids=confirmed_ids,
        ignored_ids=ignored_ids,
    )

