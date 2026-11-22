"""Adaptador inactivo: implementación por defecto cuando LLM está desactivado."""

from __future__ import annotations

from collections.abc import Sequence

from app.adapters.llm.errors import LlmAdapterError
from app.ports import LlmProviderPort, LlmResponse, RetrievedPassage


class DisabledLlmAdapter(LlmProviderPort):
    """No contacta a ningún servicio externo; siempre informa `LLM_DISABLED`."""

    def generate(
        self,
        prompt: str,
        passages: Sequence[RetrievedPassage],
        external_llm_consent: bool,
    ) -> LlmResponse:
        del prompt, passages, external_llm_consent
        raise LlmAdapterError("LLM_DISABLED", "el proveedor LLM está desactivado")


__all__ = ["DisabledLlmAdapter"]
