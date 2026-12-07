"""IDs diarios ``AAAAMMDD-XX`` para las corridas de Evals (CA-02).

El identificador es legible para el equipo: fecha UTC del día más un entero
incremental con relleno mínimo de dos dígitos. Las corridas históricas con
formato UUID se siguen leyendo porque el id nunca se parsea al listar o
consultar.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.db.models import EvalRun

EVAL_RUN_ID_PATTERN = re.compile(r"^(?P<day>\d{8})-(?P<sequence>\d{2,})$")
MAX_EVAL_RUN_ID_ATTEMPTS = 5
"""Intentos acotados ante una colisión de clave primaria por concurrencia."""


def _utc_day(now: datetime | None) -> str:
    reference = now.astimezone(UTC) if now is not None else datetime.now(UTC)
    return reference.strftime("%Y%m%d")


def next_eval_run_id(session: Session, *, now: datetime | None = None) -> str:
    """Calcula el siguiente ``AAAAMMDD-XX`` consultando solo los ids del día."""

    day = _utc_day(now)
    prefix = f"{day}-"
    existing = session.scalars(select(EvalRun.id).where(EvalRun.id.like(f"{prefix}%"))).all()
    highest = 0
    for value in existing:
        match = EVAL_RUN_ID_PATTERN.fullmatch(value)
        if match is None or match.group("day") != day:
            continue
        highest = max(highest, int(match.group("sequence")))
    return f"{day}-{highest + 1:02d}"


__all__ = [
    "EVAL_RUN_ID_PATTERN",
    "MAX_EVAL_RUN_ID_ATTEMPTS",
    "next_eval_run_id",
]
