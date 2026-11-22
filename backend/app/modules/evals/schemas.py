"""DTOs Pydantic 1:1 con `v1-planned-types.ts` (bloque Evals de F04)."""

from __future__ import annotations

from pydantic import BaseModel


class EvalsMetrics(BaseModel):
    """Seis métricas agregadas, idénticas al DTO ``EvalsMetrics`` planificado."""

    ocr_cer: float
    ocr_wer: float
    extraction_accuracy: float
    recall_at_k: float
    mrr: float
    citation_accuracy: float


class EvalsRun(BaseModel):
    """Corrida persistida; ``finished_at`` es el ``completed_at`` de la BD."""

    id: str
    status: str
    created_at: str
    started_at: str | None
    finished_at: str | None
    summary: EvalsMetrics | None


class EvalsRunCreate(BaseModel):
    """Solicitud de corrida; ``profile_id`` y ``suite`` son opcionales."""

    profile_id: str | None = None
    suite: str | None = None


class EvalsRunList(BaseModel):
    """Listado paginado por el total real de corridas."""

    items: list[EvalsRun]
    total: int


__all__ = ["EvalsMetrics", "EvalsRun", "EvalsRunCreate", "EvalsRunList"]
