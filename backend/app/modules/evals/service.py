"""Ejecución y persistencia real de una corrida de Evals."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.adapters.db.models import EvalCaseResult, EvalRun
from app.modules.evals.dataset import build_default_dataset
from app.modules.evals.harness import run_harness
from app.modules.evals.ids import MAX_EVAL_RUN_ID_ATTEMPTS, next_eval_run_id


def execute_eval_run(
    *,
    session: Session,
    created_by: str,
    profile_id: str | None = None,
    suite: str | None = None,
) -> EvalRun:
    """Calcula las cuatro familias y persiste resumen y casos en BD.

    ``profile_id`` se acepta por contrato; el corpus sintético es multiperfil y
    la corrida evalúa todas las familias, por lo que no filtra los casos.

    El id es ``AAAAMMDD-XX`` (fecha UTC + correlativo diario). Ante una colisión
    de clave primaria por corridas simultáneas se revierte y se recalcula con un
    límite acotado de intentos.
    """

    del profile_id
    dataset = build_default_dataset()
    result = run_harness(dataset)
    now = datetime.now(UTC)

    run: EvalRun | None = None
    for attempt in range(1, MAX_EVAL_RUN_ID_ATTEMPTS + 1):
        candidate = EvalRun(
            id=next_eval_run_id(session, now=now),
            dataset_name=suite or dataset.name,
            status="completed",
            metrics_json=result.summary.as_dict(),
            started_at=now,
            completed_at=now,
            created_by=created_by,
        )
        session.add(candidate)
        # `eval_runs.created_at` tiene server_default con RETURNING; sin este flush
        # SQLAlchemy inserta los casos (postfetch) antes que la corrida y falla la FK.
        try:
            session.flush()
        except IntegrityError:
            session.rollback()
            if attempt == MAX_EVAL_RUN_ID_ATTEMPTS:
                raise
            continue
        run = candidate
        break
    assert run is not None

    for case in result.cases:
        session.add(
            EvalCaseResult(
                id=str(uuid4()),
                eval_run_id=run.id,
                case_id=case.case_id,
                metrics_json=dict(case.metrics),
            )
        )
    session.commit()
    session.refresh(run)
    return run


__all__ = ["execute_eval_run"]
