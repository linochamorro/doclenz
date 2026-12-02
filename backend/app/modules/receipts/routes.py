"""Rutas de comprobantes: resumen autenticado, edición y exportación Excel."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.dependencies import current_user, database_session
from app.modules.receipts.export import (
    XLSX_MEDIA_TYPE,
    build_workbook,
    query_receipts,
)
from app.modules.receipts.schemas import ReceiptSummaryResponse
from app.modules.receipts.service import build_summary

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


@receipts_router.get(
    "/export.xlsx",
    response_class=Response,
    responses={
        200: {
            "content": {
                XLSX_MEDIA_TYPE: {
                    "schema": {"type": "string", "format": "binary"},
                }
            }
        }
    },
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

    receipts = query_receipts(
        session,
        receipt_type=receipt_type,
        date_from=parsed_from,
        date_to=parsed_to,
        amount_min=minimum,
        amount_max=maximum,
        q=q,
    )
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


__all__ = ["receipts_router"]
