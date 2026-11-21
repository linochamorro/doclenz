"""NumPy float32 vector operations for the local SQLite adapter."""

import numpy as np

from app.adapters.db.types import VECTOR_DIMENSIONS


def cosine_similarity(left: object, right: object) -> float:
    left_vector = np.asarray(left, dtype=np.float32)
    right_vector = np.asarray(right, dtype=np.float32)
    if left_vector.shape != (VECTOR_DIMENSIONS,) or right_vector.shape != (VECTOR_DIMENSIONS,):
        raise ValueError(f"vectors must contain {VECTOR_DIMENSIONS} values")
    if not np.isfinite(left_vector).all() or not np.isfinite(right_vector).all():
        raise ValueError("vector values must be finite")
    denominator = float(np.linalg.norm(left_vector) * np.linalg.norm(right_vector))
    if denominator == 0.0:
        return 0.0
    return float(np.dot(left_vector, right_vector) / denominator)
