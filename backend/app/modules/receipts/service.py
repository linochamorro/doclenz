"""Persistencia, edición, resumen e indexación de comprobantes SUNAT."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.adapters.db.models import (
    Document,
    DocumentChunk,
    Receipt,
    ReceiptItem,
    User,
)
from app.domain.chunks import SUMMARY_CHUNK_INDEX
from app.domain.receipts import ReceiptData, ReceiptItemData, recompute_warnings
from app.modules.receipts.schemas import (
    BulkUpdateRequest,
    BulkUpdateResponse,
    CurrencyTotal,
    ReceiptItemInput,
    ReceiptItemResponse,
    ReceiptPatchRequest,
    ReceiptResponse,
    ReceiptSummaryResponse,
    RecentReceipt,
)
from app.modules.search.embedding_index import assign_embeddings
from app.ports import EmbeddingPort

_SUMMARY_CHUNK_INDEX = SUMMARY_CHUNK_INDEX
_RECENT_LIMIT = 10


def _decimal(value: Decimal | None) -> Decimal | None:
    return value


def receipt_response(receipt: Receipt, *, include_items: bool = True) -> ReceiptResponse:
    items: Sequence[ReceiptItem] = receipt.items if include_items else ()
    return ReceiptResponse(
        id=receipt.id,
        receipt_type=receipt.receipt_type,  # type: ignore[arg-type]
        series=receipt.series,
        correlative=receipt.correlative,
        receipt_number=receipt.receipt_number,
        issue_date=receipt.issue_date,
        issue_time=receipt.issue_time,
        due_date=receipt.due_date,
        currency=receipt.currency,
        payment_method=receipt.payment_method,
        issuer_ruc=receipt.issuer_ruc,
        issuer_name=receipt.issuer_name,
        issuer_address=receipt.issuer_address,
        customer_doc_type=receipt.customer_doc_type,
        customer_doc_number=receipt.customer_doc_number,
        customer_name=receipt.customer_name,
        customer_address=receipt.customer_address,
        subtotal=_decimal(receipt.subtotal),
        tax_igv=_decimal(receipt.tax_igv),
        discount_amount=_decimal(receipt.discount_amount),
        other_charges=_decimal(receipt.other_charges),
        total_amount=_decimal(receipt.total_amount),
        extraction_confidence=receipt.extraction_confidence,
        validation_warnings_json=list(receipt.validation_warnings_json or []),
        is_manually_edited=receipt.is_manually_edited,
        updated_by=receipt.updated_by,
        items=[
            ReceiptItemResponse(
                line_number=item.line_number,
                quantity=item.quantity,
                unit=item.unit,
                description=item.description,
                unit_price=item.unit_price,
                line_total=item.line_total,
            )
            for item in items
        ],
    )


def _summary_content(data: ReceiptData) -> str:
    parts = [
        "RESUMEN COMPROBANTE",
        data.receipt_type,
        data.receipt_number or "",
        data.issuer_name or "",
        data.issuer_ruc or "",
        data.customer_name or "",
        data.customer_doc_number or "",
        data.issue_date.isoformat() if data.issue_date else "",
        str(data.total_amount or ""),
        data.currency,
    ]
    parts.extend(item.description for item in data.items)
    return " | ".join(part for part in parts if part)


def summary_content(data: ReceiptData) -> str:
    """Texto indexable del resumen estructurado (público para la ingesta)."""

    return _summary_content(data)


def _index_summary_chunk(
    session: Session,
    document_id: str,
    content: str,
    existing: DocumentChunk | None,
    embedding_adapter: EmbeddingPort | None = None,
    summary_embedding: list[float] | None = None,
) -> None:
    """Escribe el chunk resumen en un registro ya resuelto (evita consultas N+1)."""

    if existing is not None:
        existing.content = content
        existing.char_start = 0
        existing.char_end = len(content)
        if summary_embedding is not None:
            existing.embedding_vector = summary_embedding
        elif embedding_adapter is not None:
            assign_embeddings([existing], embedding_adapter)
        return
    chunk = DocumentChunk(
        id=str(uuid4()),
        document_id=document_id,
        page_number=1,
        chunk_index=_SUMMARY_CHUNK_INDEX,
        content=content,
        char_start=0,
        char_end=len(content),
    )
    if summary_embedding is not None:
        chunk.embedding_vector = summary_embedding
    elif embedding_adapter is not None:
        assign_embeddings([chunk], embedding_adapter)
    session.add(chunk)


def _upsert_summary_chunk(
    session: Session,
    document_id: str,
    data: ReceiptData,
    embedding_adapter: EmbeddingPort | None = None,
    summary_embedding: list[float] | None = None,
) -> None:
    """Indexa el resumen en un chunk real con offsets revalidables (PRE-08).

    ``IMP6/CA-03``: el resumen también se vectoriza y se re-vectoriza al editar
    la cabecera para que léxico, semántico e híbrido encuentren los datos
    confirmados/editados. La cita sigue apuntando a un chunk OCR real.
    """

    content = _summary_content(data)
    existing = session.scalar(
        select(DocumentChunk).where(
            DocumentChunk.document_id == document_id,
            DocumentChunk.chunk_index == _SUMMARY_CHUNK_INDEX,
        )
    )
    _index_summary_chunk(
        session,
        document_id,
        content,
        existing,
        embedding_adapter,
        summary_embedding,
    )


def persist_receipt(
    session: Session,
    document: Document,
    data: ReceiptData,
    *,
    user_id: str,
    title: str | None = None,
    embedding_adapter: EmbeddingPort | None = None,
    summary_embedding: list[float] | None = None,
) -> Receipt:
    """Crea la cabecera, los ítems y el chunk indexable dentro de la transacción."""

    receipt = Receipt(
        id=str(uuid4()),
        document_id=document.id,
        receipt_type=data.receipt_type,
        series=data.series,
        correlative=data.correlative,
        receipt_number=data.receipt_number,
        issue_date=data.issue_date,
        issue_time=data.issue_time,
        due_date=data.due_date,
        currency=data.currency,
        payment_method=data.payment_method,
        issuer_ruc=data.issuer_ruc,
        issuer_name=data.issuer_name,
        issuer_address=data.issuer_address,
        customer_doc_type=data.customer_doc_type,
        customer_doc_number=data.customer_doc_number,
        customer_name=data.customer_name,
        customer_address=data.customer_address,
        subtotal=data.subtotal,
        tax_igv=data.tax_igv,
        discount_amount=data.discount_amount,
        other_charges=data.other_charges,
        total_amount=data.total_amount,
        extraction_confidence=data.extraction_confidence,
        validation_warnings_json=list(data.validation_warnings_json),
        is_manually_edited=False,
        updated_by=user_id,
    )
    session.add(receipt)
    session.flush()
    for item in data.items:
        session.add(_item_row(receipt.id, item))
    document.profile_id = data.receipt_type
    document.title = (title or data.title)[:300]
    document.document_date = data.issue_date
    _upsert_summary_chunk(
        session, document.id, data, embedding_adapter, summary_embedding
    )
    session.flush()
    return receipt


def overwrite_receipt(
    session: Session,
    receipt: Receipt,
    document: Document,
    data: ReceiptData,
    *,
    user_id: str,
    embedding_adapter: EmbeddingPort | None = None,
) -> Receipt:
    """Repuebla cabecera, ítems, título y chunk desde una re-extracción.

    No borra la fila de `receipts` (evita huérfanos y mantiene su `id`); los
    ítems se reemplazan dentro de la misma transacción. La auditoría se fija
    en servidor y `is_manually_edited` vuelve a `False` (IMP2-T01/CA-03).
    """

    for field in (
        "receipt_type",
        "series",
        "correlative",
        "issue_date",
        "issue_time",
        "due_date",
        "currency",
        "payment_method",
        "issuer_ruc",
        "issuer_name",
        "issuer_address",
        "customer_doc_type",
        "customer_doc_number",
        "customer_name",
        "customer_address",
        "subtotal",
        "tax_igv",
        "discount_amount",
        "other_charges",
        "total_amount",
    ):
        setattr(receipt, field, getattr(data, field))
    receipt.receipt_number = (
        f"{data.series}-{data.correlative}" if data.series and data.correlative else None
    )
    receipt.extraction_confidence = data.extraction_confidence
    receipt.validation_warnings_json = list(data.validation_warnings_json)
    receipt.is_manually_edited = False
    receipt.updated_by = user_id
    receipt.updated_at = func.now()
    receipt.items.clear()
    session.flush()
    for item in data.items:
        session.add(_item_row(receipt.id, item))
    document.profile_id = data.receipt_type
    document.title = data.title[:300]
    document.document_date = data.issue_date
    document.updated_at = func.now()
    _upsert_summary_chunk(session, document.id, data, embedding_adapter)
    session.flush()
    return receipt


def _item_row(receipt_id: str, item: ReceiptItemInput | ReceiptItemData) -> ReceiptItem:
    return ReceiptItem(
        id=str(uuid4()),
        receipt_id=receipt_id,
        line_number=item.line_number,
        quantity=item.quantity,
        unit=item.unit,
        description=item.description,
        unit_price=item.unit_price,
        line_total=item.line_total,
    )


def _as_receipt_data(receipt: Receipt, items: Sequence[ReceiptItemInput]) -> ReceiptData:
    return ReceiptData(
        receipt_type=receipt.receipt_type,  # type: ignore[arg-type]
        series=receipt.series,
        correlative=receipt.correlative,
        receipt_number=receipt.receipt_number,
        issue_date=receipt.issue_date,
        issue_time=receipt.issue_time,
        due_date=receipt.due_date,
        currency=receipt.currency,
        payment_method=receipt.payment_method,
        issuer_ruc=receipt.issuer_ruc,
        issuer_name=receipt.issuer_name,
        issuer_address=receipt.issuer_address,
        customer_doc_type=receipt.customer_doc_type,
        customer_doc_number=receipt.customer_doc_number,
        customer_name=receipt.customer_name,
        customer_address=receipt.customer_address,
        subtotal=receipt.subtotal,
        tax_igv=receipt.tax_igv,
        discount_amount=receipt.discount_amount,
        other_charges=receipt.other_charges,
        total_amount=receipt.total_amount,
        items=tuple(
            ReceiptItemData(
                line_number=item.line_number,
                quantity=item.quantity,
                unit=item.unit,
                description=item.description,
                unit_price=item.unit_price,
                line_total=item.line_total,
            )
            for item in items
        ),
    )


def _receipt_data_from_receipt(receipt: Receipt) -> ReceiptData:
    """Reconstruye el DTO de dominio desde la fila persistida actual."""

    return ReceiptData(
        receipt_type=receipt.receipt_type,  # type: ignore[arg-type]
        series=receipt.series,
        correlative=receipt.correlative,
        receipt_number=receipt.receipt_number,
        issue_date=receipt.issue_date,
        issue_time=receipt.issue_time,
        due_date=receipt.due_date,
        currency=receipt.currency,
        payment_method=receipt.payment_method,
        issuer_ruc=receipt.issuer_ruc,
        issuer_name=receipt.issuer_name,
        issuer_address=receipt.issuer_address,
        customer_doc_type=receipt.customer_doc_type,
        customer_doc_number=receipt.customer_doc_number,
        customer_name=receipt.customer_name,
        customer_address=receipt.customer_address,
        subtotal=receipt.subtotal,
        tax_igv=receipt.tax_igv,
        discount_amount=receipt.discount_amount,
        other_charges=receipt.other_charges,
        total_amount=receipt.total_amount,
        items=tuple(
            ReceiptItemData(
                line_number=item.line_number,
                quantity=item.quantity,
                unit=item.unit,
                description=item.description,
                unit_price=item.unit_price,
                line_total=item.line_total,
            )
            for item in receipt.items
        ),
        extraction_confidence=receipt.extraction_confidence or 0.0,
        validation_warnings_json=tuple(receipt.validation_warnings_json or ()),
    )


def apply_receipt_patch(
    session: Session,
    receipt: Receipt,
    payload: ReceiptPatchRequest,
    user_id: str,
    embedding_adapter: EmbeddingPort | None = None,
) -> Receipt:
    """Aplica una edición humana fijando auditoría y warnings en servidor."""

    numbers = [item.line_number for item in payload.items]
    if len(numbers) != len(set(numbers)):
        raise HTTPException(status_code=422, detail={"code": "DUPLICATE_ITEM_LINE_NUMBER"})

    for field in (
        "receipt_type",
        "series",
        "correlative",
        "issue_date",
        "issue_time",
        "due_date",
        "currency",
        "payment_method",
        "issuer_ruc",
        "issuer_name",
        "issuer_address",
        "customer_doc_type",
        "customer_doc_number",
        "customer_name",
        "customer_address",
        "subtotal",
        "tax_igv",
        "discount_amount",
        "other_charges",
        "total_amount",
    ):
        setattr(receipt, field, getattr(payload, field))
    receipt.receipt_number = (
        f"{payload.series}-{payload.correlative}"
        if payload.series and payload.correlative
        else None
    )

    receipt.items.clear()
    session.flush()
    for item in payload.items:
        session.add(_item_row(receipt.id, item))
    session.flush()

    updated = _as_receipt_data(receipt, payload.items)
    receipt.validation_warnings_json = list(recompute_warnings(updated))
    receipt.is_manually_edited = True
    receipt.updated_by = user_id
    receipt.updated_at = func.now()

    document = session.get(Document, receipt.document_id)
    if document is not None:
        # POST-01: el tipo editado es la fuente de verdad de los filtros de
        # Biblioteca y búsqueda; sincronizarlo evita deriva con `receipts`.
        document.profile_id = payload.receipt_type
        document.document_date = payload.issue_date
        kind = "Factura" if payload.receipt_type == "factura" else "Boleta"
        number = receipt.receipt_number or ""
        issuer = payload.issuer_name or "Emisor no identificado"
        document.title = f"{kind} {number} — {issuer}"[:300]
        document.updated_at = func.now()
        _upsert_summary_chunk(session, document.id, updated, embedding_adapter)
    session.flush()
    return receipt


def bulk_update_receipts(
    session: Session,
    *,
    user: User,
    payload: BulkUpdateRequest,
    embedding_adapter: EmbeddingPort | None = None,
) -> BulkUpdateResponse:
    """Propaga campos comunes con RBAC por documento y un único commit.

    Solo se actualizan los campos explícitamente presentes en ``fields``. Se
    excluyen montos, ítems, serie, correlativo, tipo y fechas por contrato. Ante
    cualquier error de persistencia se revierte todo el lote.
    """

    unique_ids = list(dict.fromkeys(payload.document_ids))
    rows = (
        session.scalars(
            select(Document)
            .join(Receipt, Receipt.document_id == Document.id)
            .where(Document.id.in_(unique_ids))
            .options(
                selectinload(Document.receipt).selectinload(Receipt.items)
            )
        ).all()
        if unique_ids
        else []
    )
    by_id = {row.id: row for row in rows}
    summary_chunks = (
        session.scalars(
            select(DocumentChunk).where(
                DocumentChunk.document_id.in_(unique_ids),
                DocumentChunk.chunk_index == _SUMMARY_CHUNK_INDEX,
            )
        ).all()
        if unique_ids
        else []
    )
    summary_chunk_by_document = {
        chunk.document_id: chunk for chunk in summary_chunks
    }
    fields = payload.fields.model_dump(exclude_unset=True)

    updated_ids: list[str] = []
    forbidden_ids: list[str] = []
    not_found_ids: list[str] = []
    try:
        for document_id in unique_ids:
            document = by_id.get(document_id)
            if document is None:
                not_found_ids.append(document_id)
                continue
            if user.role != "admin" and document.uploaded_by != user.id:
                forbidden_ids.append(document_id)
                continue
            receipt = document.receipt
            if receipt is None:  # pragma: no cover -- el JOIN garantiza Receipt
                not_found_ids.append(document_id)
                continue

            for field, value in fields.items():
                setattr(receipt, field, value)
            receipt.is_manually_edited = True
            receipt.updated_by = user.id
            receipt.updated_at = func.now()

            updated_data = _receipt_data_from_receipt(receipt)
            receipt.validation_warnings_json = list(recompute_warnings(updated_data))
            kind = "Factura" if receipt.receipt_type == "factura" else "Boleta"
            number = receipt.receipt_number or ""
            issuer = receipt.issuer_name or "Emisor no identificado"
            document.title = f"{kind} {number} — {issuer}"[:300]
            document.updated_at = func.now()
            _index_summary_chunk(
                session,
                document.id,
                _summary_content(updated_data),
                summary_chunk_by_document.get(document.id),
                embedding_adapter,
            )
            updated_ids.append(document_id)
        session.commit()
    except Exception as error:
        session.rollback()
        raise HTTPException(
            status_code=500, detail={"code": "BULK_UPDATE_FAILED"}
        ) from error
    return BulkUpdateResponse(
        updated_ids=updated_ids,
        forbidden_ids=forbidden_ids,
        not_found_ids=not_found_ids,
    )


def build_summary(session: Session) -> ReceiptSummaryResponse:
    """Agregados acotados para la vista de Inicio (sin OCR, chunks ni ítems)."""

    counts: dict[str, int] = {}
    for receipt_type, count in session.execute(
        select(Receipt.receipt_type, func.count())
        .join(Document, Document.id == Receipt.document_id)
        .where(Document.review_status == "confirmed")
        .group_by(Receipt.receipt_type)
    ).all():
        counts[str(receipt_type)] = int(count)
    totals = session.execute(
        select(Receipt.currency, func.sum(Receipt.total_amount))
        .join(Document, Document.id == Receipt.document_id)
        .where(Document.review_status == "confirmed")
        .group_by(Receipt.currency)
    ).all()
    recent = session.scalars(
        select(Receipt)
        .join(Document, Document.id == Receipt.document_id)
        .where(Document.review_status == "confirmed")
        .order_by(Document.created_at.desc(), Receipt.id)
        .limit(_RECENT_LIMIT)
    ).all()
    return ReceiptSummaryResponse(
        total_count=int(counts.get("boleta", 0)) + int(counts.get("factura", 0)),
        boleta_count=int(counts.get("boleta", 0)),
        factura_count=int(counts.get("factura", 0)),
        totals_by_currency=[
            CurrencyTotal(currency=str(currency), total=Decimal(str(total or 0)))
            for currency, total in totals
        ],
        recent=[
            RecentReceipt(
                id=item.id,
                document_id=item.document_id,
                receipt_type=item.receipt_type,  # type: ignore[arg-type]
                receipt_number=item.receipt_number,
                issuer_name=item.issuer_name,
                issuer_ruc=item.issuer_ruc,
                issue_date=item.issue_date,
                total_amount=item.total_amount,
                currency=item.currency,
            )
            for item in recent
        ],
        generated_at=datetime.now(),
    )


__all__ = [
    "_SUMMARY_CHUNK_INDEX",
    "apply_receipt_patch",
    "build_summary",
    "bulk_update_receipts",
    "overwrite_receipt",
    "persist_receipt",
    "receipt_response",
    "summary_content",
]
