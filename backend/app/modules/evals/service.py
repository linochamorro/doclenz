"""Ejecución y persistencia real de una corrida de Evals."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from app.adapters.db.models import EvalCaseResult, EvalRun
from app.modules.evals.dataset import build_default_dataset
from app.modules.evals.harness import run_harness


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
    """

    del profile_id
    dataset = build_default_dataset()
    result = run_harness(dataset)
    now = datetime.now(UTC)
    run = EvalRun(
        id=str(uuid4()),
        dataset_name=suite or dataset.name,
        status="completed",
        metrics_json=result.summary.as_dict(),
        started_at=now,
        completed_at=now,
        created_by=created_by,
    )
    session.add(run)
    # `eval_runs.created_at` tiene server_default con RETURNING; sin este flush
    # SQLAlchemy inserta los casos (postfetch) antes que la corrida y falla la FK.
    session.flush()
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
