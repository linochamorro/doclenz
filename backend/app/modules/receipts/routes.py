"""Rutas de comprobantes: resumen autenticado, edición y exportación Excel."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.adapters.db.models import Receipt, User
from app.core.config import Settings
from app.core.dependencies import (
    current_user,
    database_session,
    request_settings,
    require_cookie_write_origin,
)
from app.modules.receipts.export import (
    XLSX_MEDIA_TYPE,
    DocumentIdSelectionError,
    build_workbook,
    normalize_document_ids,
    query_receipts,
)
from app.modules.receipts.schemas import (
    BulkUpdateRequest,
    BulkUpdateResponse,
    ExportSelectionRequest,
    ReceiptSummaryResponse,
)
from app.modules.receipts.service import build_summary, bulk_update_receipts
from app.modules.search.embedding_index import adapter_for_request
from app.modules.settings.routes import _load_system_settings

receipts_router = APIRouter(prefix="/receipts", tags=["receipts"])


@receipts_router.get("/summary", response_model=ReceiptSummaryResponse)
def receipts_summary(
    _: Annotated[object, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
) -> ReceiptSummaryResponse:
    """Resumen compartido para Inicio; exige sesión y acota los campos."""

    return build_summary(session)


def _parse_amount(value: str | None) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        amount = Decimal(value)
    except InvalidOperation as error:
        raise HTTPException(status_code=422, detail={"code": "INVALID_AMOUNT"}) from error
    if not amount.is_finite():
        raise HTTPException(status_code=422, detail={"code": "INVALID_AMOUNT"})
    if amount < 0:
        raise HTTPException(status_code=422, detail={"code": "INVALID_AMOUNT"})
    return amount


def _parse_date(value: str | None) -> date | None:
    if value is None or value == "":
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise HTTPException(status_code=422, detail={"code": "INVALID_DATE"}) from error


_EXPORT_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {
        "content": {
            XLSX_MEDIA_TYPE: {
                "schema": {"type": "string", "format": "binary"},
            }
        }
    }
}


def _xlsx_response(receipts: list[Receipt]) -> Response:
    payload = build_workbook(receipts)
    filename = f"doclenz-comprobantes-{date.today().isoformat()}.xlsx"
    return Response(
        content=payload,
        media_type=XLSX_MEDIA_TYPE,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@receipts_router.get(
    "/export.xlsx",
    response_class=Response,
    responses=_EXPORT_RESPONSES,
)
def export_receipts_xlsx(
    _: Annotated[object, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    receipt_type: Annotated[
        Literal["boleta", "factura"] | None, Query()
    ] = None,
    date_from: Annotated[str | None, Query(max_length=10)] = None,
    date_to: Annotated[str | None, Query(max_length=10)] = None,
    amount_min: Annotated[str | None, Query(max_length=32)] = None,
    amount_max: Annotated[str | None, Query(max_length=32)] = None,
    q: Annotated[str | None, Query(max_length=200)] = None,
    document_ids: Annotated[list[str] | None, Query()] = None,
) -> Response:
    """Exporta comprobantes confirmados a `.xlsx` con filtros opcionales."""

    parsed_from = _parse_date(date_from)
    parsed_to = _parse_date(date_to)
    if parsed_from is not None and parsed_to is not None and parsed_from > parsed_to:
        raise HTTPException(status_code=422, detail={"code": "INVALID_DATE_RANGE"})
    minimum = _parse_amount(amount_min)
    maximum = _parse_amount(amount_max)
    if minimum is not None and maximum is not None and minimum > maximum:
        raise HTTPException(status_code=422, detail={"code": "INVALID_AMOUNT_RANGE"})
    try:
        selected_ids = normalize_document_ids(document_ids)
    except DocumentIdSelectionError as error:
        raise HTTPException(status_code=422, detail={"code": error.code}) from error

    receipts = query_receipts(
        session,
        receipt_type=receipt_type,
        date_from=parsed_from,
        date_to=parsed_to,
        amount_min=minimum,
        amount_max=maximum,
        q=q,
        document_ids=selected_ids,
    )
    return _xlsx_response(receipts)


@receipts_router.post(
    "/export.xlsx",
    response_class=Response,
    responses=_EXPORT_RESPONSES,
)
def export_selected_receipts_xlsx(
    request: Request,
    payload: ExportSelectionRequest,
    _: Annotated[object, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> Response:
    """Exporta por POST una selección explícita de hasta 1000 ids.

    Evita el límite de cabecera HTTP del GET cuando «Ver todos» selecciona
    cientos de comprobantes; comparte normalización y respuesta con el GET.
    """

    require_cookie_write_origin(request, app_settings)
    try:
        selected_ids = normalize_document_ids(payload.document_ids)
    except DocumentIdSelectionError as error:
        raise HTTPException(status_code=422, detail={"code": error.code}) from error
    return _xlsx_response(query_receipts(session, document_ids=selected_ids))


@receipts_router.post("/bulk-update", response_model=BulkUpdateResponse)
def bulk_update(
    request: Request,
    payload: BulkUpdateRequest,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> BulkUpdateResponse:
    """Propaga campos comunes con RBAC estricto y re-indexado por comprobante."""

    require_cookie_write_origin(request, app_settings)
    row = _load_system_settings(session, app_settings)
    return bulk_update_receipts(
        session,
        user=user,
        payload=payload,
        embedding_adapter=adapter_for_request(
            request, semantic_enabled=row.semantic_enabled
        ),
    )


__all__ = ["receipts_router"]
