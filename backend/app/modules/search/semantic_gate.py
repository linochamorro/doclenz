"""Única lectura del toggle semántico para búsqueda, consulta e ingesta."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.db.models import SystemSettings


def semantic_enabled_for_session(session: Session) -> bool:
    """Lee `SystemSettings.semantic_enabled` sin crear la fila si no existe."""

    value = session.scalar(select(SystemSettings.semantic_enabled).limit(1))
    return True if value is None else bool(value)


__all__ = ["semantic_enabled_for_session"]
