"""Endpoints HTTP de Evals: lectura ``admin|user`` y ejecución solo ``admin``."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.adapters.db.models import EvalRun, User
from app.adapters.ocr.model_assets import ModelProvisionError
from app.core.config import Settings
from app.core.dependencies import (
    current_user,
    database_session,
    request_settings,
    require_admin,
    require_cookie_write_origin,
)
from app.modules.evals.schemas import EvalsMetrics, EvalsRunCreate, EvalsRunList
from app.modules.evals.schemas import EvalsRun as EvalsRunDto
from app.modules.evals.service import execute_eval_run

evals_router = APIRouter(prefix="/evals", tags=["evals"])


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _to_dto(row: EvalRun) -> EvalsRunDto:
    summary = None
    if row.metrics_json:
        summary = EvalsMetrics(**row.metrics_json)
    return EvalsRunDto(
        id=row.id,
        status=row.status,
        created_at=_iso(row.created_at) or "",
        started_at=_iso(row.started_at),
        finished_at=_iso(row.completed_at),
        summary=summary,
    )


@evals_router.get("/runs", response_model=EvalsRunList)
def list_runs(
    _: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
) -> EvalsRunList:
    """Lista todas las corridas; lectura permitida a ``admin`` y ``user``."""

    rows = session.scalars(
        select(EvalRun).order_by(EvalRun.created_at.desc(), EvalRun.id.asc())
    ).all()
    total = session.scalar(select(func.count()).select_from(EvalRun)) or 0
    return EvalsRunList(items=[_to_dto(row) for row in rows], total=total)


@evals_router.get("/runs/{run_id}", response_model=EvalsRunDto)
def get_run(
    run_id: str,
    _: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
) -> EvalsRunDto:
    """Detalle de una corrida; lectura permitida a ``admin`` y ``user``."""

    row = session.get(EvalRun, run_id)
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND"})
    return _to_dto(row)


@evals_router.post("/runs", response_model=EvalsRunDto, status_code=201)
def create_run(
    payload: EvalsRunCreate,
    request: Request,
    user: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> EvalsRunDto:
    """Ejecuta una corrida real; un ``user`` recibe ``403``."""

    require_cookie_write_origin(request, app_settings)
    try:
        row = execute_eval_run(
            session=session,
            created_by=user.id,
            profile_id=payload.profile_id,
            suite=payload.suite,
        )
    except ModelProvisionError as error:
        raise HTTPException(
            status_code=503, detail={"code": "OCR_MODEL_UNAVAILABLE"}
        ) from error
    return _to_dto(row)


__all__ = ["create_run", "evals_router", "get_run", "list_runs"]
