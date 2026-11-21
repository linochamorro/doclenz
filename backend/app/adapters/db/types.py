"""Portable SQLAlchemy types for SQLite and PostgreSQL."""

from __future__ import annotations

from typing import Any

import numpy as np
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.engine.interfaces import Dialect
from sqlalchemy.types import LargeBinary, Text, TypeDecorator

VECTOR_DIMENSIONS = 384


class EmbeddingVector(TypeDecorator[np.ndarray[Any, Any]]):
    """Float32 bytes in SQLite and native pgvector in PostgreSQL."""

    impl = LargeBinary
    cache_ok = True

    def load_dialect_impl(self, dialect: Dialect) -> Any:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(Vector(VECTOR_DIMENSIONS))
        return dialect.type_descriptor(LargeBinary())

    def process_bind_param(self, value: Any, dialect: Dialect) -> Any:
        if value is None:
            return None
        vector = np.asarray(value, dtype=np.float32)
        if vector.shape != (VECTOR_DIMENSIONS,):
            raise ValueError(f"embedding must contain {VECTOR_DIMENSIONS} float32 values")
        if not np.isfinite(vector).all():
            raise ValueError("embedding values must be finite")
        if dialect.name == "postgresql":
            return vector.tolist()
        return vector.tobytes()

    def process_result_value(self, value: Any, dialect: Dialect) -> Any:
        if value is None:
            return None
        if dialect.name == "postgresql":
            return np.asarray(value, dtype=np.float32)
        return np.frombuffer(value, dtype=np.float32).copy()


class SearchVector(TypeDecorator[str]):
    """PostgreSQL tsvector, with a text-compatible placeholder for SQLite."""

    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect: Dialect) -> Any:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(TSVECTOR())
        return dialect.type_descriptor(Text())
