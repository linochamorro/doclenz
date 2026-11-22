"""Errores normalizados de la capa de adaptadores LLM.

Los mensajes son constantes controladas: nunca incluyen claves, cuerpos del
proveedor ni rutas del host (P4 = 0). El ``code`` se propaga al DTO HTTP.
"""

from __future__ import annotations


class LlmAdapterError(ValueError):
    """Fallo de un adaptador LLM con código estable para la API."""

    def __init__(self, code: str, message: str | None = None) -> None:
        self.code = code
        super().__init__(message or code)


__all__ = ["LlmAdapterError"]
