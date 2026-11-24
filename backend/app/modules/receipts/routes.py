"""Rutas de comprobantes: resumen autenticado y edición estructurada."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import current_user, database_session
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


__all__ = ["receipts_router"]
