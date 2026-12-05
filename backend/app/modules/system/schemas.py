"""DTOs del módulo de sistema."""

from __future__ import annotations

from pydantic import BaseModel


class PickFolderResponse(BaseModel):
    """Resultado del selector nativo; ``folder_path`` solo si se eligió carpeta."""

    supported: bool
    cancelled: bool
    folder_path: str | None = None


__all__ = ["PickFolderResponse"]
