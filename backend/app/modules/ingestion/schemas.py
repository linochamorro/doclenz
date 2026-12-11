from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.ingestion.path_policy import MAX_FOLDER_PATH_LENGTH
from app.modules.receipts.schemas import ReceiptResponse, ReceiptType


class DocumentPageResponse(BaseModel):
    page_number: int
    extracted_text: str | None = None


class DocumentChunkResponse(BaseModel):
    page_number: int
    chunk_index: int
    content: str
    char_start: int
    char_end: int


class DocumentFieldResponse(BaseModel):
    key: str
    extracted_value: Any = None
    corrected_value: Any = None
    is_manually_edited: bool = False
    validation_status: str = "pending"
    validation_errors: list[str] = Field(default_factory=list)


class DocumentSummaryResponse(BaseModel):
    id: str
    title: str
    profile_id: str
    document_date: date | None = None
    status: str
    page_count: int = 0
    uploaded_by: str
    review_status: Literal["draft", "confirmed"] = "confirmed"
    receipt: ReceiptResponse | None = None
    created_at: datetime | None = None


class DocumentListResponse(BaseModel):
    items: list[DocumentSummaryResponse]
    total: int
    page: int
    page_size: int


class DocumentDetailResponse(BaseModel):
    id: str
    profile_id: str
    uploaded_by: str
    can_delete: bool
    title: str
    original_filename: str
    mime_type: str
    detected_format: str
    size_bytes: int
    document_date: date | None = None
    ocr_status: str
    ocr_engine: str | None = None
    page_count: int | None = None
    review_status: Literal["draft", "confirmed"] = "confirmed"
    pages: list[DocumentPageResponse]
    chunks: list[DocumentChunkResponse]
    fields: list[DocumentFieldResponse]
    receipt: ReceiptResponse | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class FolderImportReason(StrEnum):
    """Códigos estables del resumen de importación por lote (PRE-07)."""

    UNSUPPORTED_EXTENSION = "UNSUPPORTED_EXTENSION"
    DEPTH_EXCEEDED = "DEPTH_EXCEEDED"
    NOT_A_REGULAR_FILE = "NOT_A_REGULAR_FILE"
    FOLDER_UNREADABLE = "FOLDER_UNREADABLE"
    UNREADABLE_FILE = "UNREADABLE_FILE"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    UNSUPPORTED_MEDIA_TYPE = "UNSUPPORTED_MEDIA_TYPE"
    INVALID_UPLOAD = "INVALID_UPLOAD"
    PATH_OUTSIDE_ROOT = "PATH_OUTSIDE_ROOT"
    SYMLINK_ESCAPE = "SYMLINK_ESCAPE"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"
    DISK_RESERVE_PROTECTED = "DISK_RESERVE_PROTECTED"
    OCR_FAILED = "OCR_FAILED"
    PERSISTENCE_FAILED = "PERSISTENCE_FAILED"
    TOO_MANY_FILES = "TOO_MANY_FILES"
    BATCH_TOO_LARGE = "BATCH_TOO_LARGE"
    BATCH_TIME_BUDGET_EXCEEDED = "BATCH_TIME_BUDGET_EXCEEDED"
    NOT_A_RECEIPT = "NOT_A_RECEIPT"
    UNREADABLE_RECEIPT = "UNREADABLE_RECEIPT"


class FolderImportRequest(BaseModel):
    """DTO de entrada: sin campos de identidad (anti mass-assignment, PRE-06)."""

    model_config = ConfigDict(extra="forbid")

    folder_path: str = Field(min_length=1, max_length=MAX_FOLDER_PATH_LENGTH)
    profile_id: str | None = Field(default=None, max_length=100)
    recursive: bool = False
    as_draft: bool = False


class FolderImportItem(BaseModel):
    """Entrada del resumen: solo basename y código estable, nunca ruta ni str(exc)."""

    name: str
    reason: FolderImportReason
    detail: str | None = None


class FolderImportSuccessItem(BaseModel):
    """Ítem importado con éxito: identidad del documento y resultado de extracción."""

    document_id: str
    name: str
    receipt_type: ReceiptType
    receipt_number: str | None = None
    validation_warnings: list[str] = Field(default_factory=list)


class FolderImportResponse(BaseModel):
    imported: int
    total_found: int
    imported_documents: list[str]
    skipped: list[FolderImportItem]
    failed: list[FolderImportItem]
    imported_items: list[FolderImportSuccessItem] = Field(default_factory=list)


class ImportBatchResponse(FolderImportResponse):
    """Resumen de ``POST /api/v1/documents/import-batch`` para /import-review.

    Conserva los campos de ``FolderImportResponse`` y añade la identidad del lote
    para que la revisión pueda reconciliarse tras una recarga.
    """

    batch_id: str
    document_ids: list[str] = Field(default_factory=list)


class DuplicateCandidate(BaseModel):
    """Tupla SUNAT editada en el visor antes de guardar (`IMP16-T01/M01`).

    Permite comprobar el borrador con los valores que el usuario ve, sin
    exigir un ``PATCH`` previo. Los tres componentes son opcionales para que
    una tupla incompleta simplemente no detecte duplicados.
    """

    model_config = ConfigDict(extra="forbid")

    document_id: str
    receipt_type: Literal["boleta", "factura"] | None = None
    series: str | None = None
    correlative: str | None = None


class DuplicateCheckRequest(BaseModel):
    """Ids de borradores a comprobar; el servidor deduplica preservando orden.

    ``candidates`` es retrocompatible: los clientes que no lo envían conservan
    la comprobación contra la tupla persistida.
    """

    document_ids: list[str] = Field(min_length=1, max_length=200)
    candidates: list[DuplicateCandidate] = Field(default_factory=list, max_length=200)


class DuplicateMatch(BaseModel):
    """Comprobante confirmado que comparte la tupla tipo/serie/correlativo."""

    document_id: str
    receipt_number: str | None = None
    issuer_name: str | None = None
    issue_date: date | None = None
    total_amount: Decimal | None = None
    can_replace: bool


class DuplicateCheckItem(BaseModel):
    """Resultado por borrador solicitado (orden de entrada, sin datos OCR)."""

    document_id: str
    receipt_type: ReceiptType | None = None
    series: str | None = None
    correlative: str | None = None
    matches: list[DuplicateMatch] = Field(default_factory=list)
    batch_duplicate_ids: list[str] = Field(default_factory=list)


class DuplicateCheckResponse(BaseModel):
    items: list[DuplicateCheckItem] = Field(default_factory=list)


class ReplacePair(BaseModel):
    """Par explícito: confirmar ``document_id`` y borrar ``replace_document_id``."""

    document_id: str = Field(min_length=1, max_length=64)
    replace_document_id: str = Field(min_length=1, max_length=64)


class ConfirmBatchRequest(BaseModel):
    document_ids: list[str] = Field(min_length=1, max_length=200)
    replace_pairs: list[ReplacePair] = Field(default_factory=list, max_length=200)


class ConfirmBatchResponse(BaseModel):
    confirmed: int
    document_ids: list[str]
    ignored_ids: list[str]


class BulkDeleteRequest(BaseModel):
    """Ids a eliminar en lote (1..1000); el servidor deduplica preservando orden."""

    model_config = ConfigDict(extra="forbid")

    document_ids: list[str] = Field(min_length=1, max_length=1000)


class BulkDeleteResponse(BaseModel):
    """Resumen RBAC del borrado en lote, ordenado por entrada."""

    deleted_ids: list[str] = Field(default_factory=list)
    forbidden_ids: list[str] = Field(default_factory=list)
    not_found_ids: list[str] = Field(default_factory=list)


class FolderPreviewRequest(BaseModel):
    """Inspección previa de carpeta: mismas reglas que ``import-folder``."""

    model_config = ConfigDict(extra="forbid")

    folder_path: str = Field(min_length=1, max_length=MAX_FOLDER_PATH_LENGTH)
    recursive: bool = False


class FolderPreviewIssue(BaseModel):
    """Archivo o carpeta ignorada, solo con basename saneado y código estable."""

    name: str
    reason: FolderImportReason


class FolderPreviewResponse(BaseModel):
    """Resumen sin rutas absolutas ni contenido OCR."""

    folder_name: str
    supported_count: int
    ignored_count: int
    files: list[str] = Field(default_factory=list)
    issues: list[FolderPreviewIssue] = Field(default_factory=list)

