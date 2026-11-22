"""Selección del adaptador LLM según la configuración activa del sistema.

Las claves se leen de variables de entorno locales (ADR-003, G-3) y nunca se
registran ni se envían a la API de consulta. El transporte es inyectable para
que las pruebas usen `httpx.MockTransport` sin llamadas reales (G-5).
"""

from __future__ import annotations

import os

import httpx

from app.adapters.llm.deepseek import DeepSeekAdapter
from app.adapters.llm.disabled import DisabledLlmAdapter
from app.adapters.llm.gemini import GeminiAdapter
from app.adapters.llm.openai_adapter import OpenAiAdapter
from app.ports import LlmProviderPort

_CREDENTIAL_ENV: dict[str, str] = {
    "gemini": "DOCLENZ_GEMINI_CREDENTIAL",
    "openai": "DOCLENZ_OPENAI_CREDENTIAL",
    "deepseek": "DOCLENZ_DEEPSEEK_CREDENTIAL",
}


def make_llm_adapter(
    *,
    provider: str,
    transport: httpx.BaseTransport | None = None,
    api_key: str | None = None,
    enabled: bool = True,
) -> LlmProviderPort:
    """Devuelve el adaptador activo o el desactivado cuando LLM está apagado."""

    if not enabled or provider not in _CREDENTIAL_ENV:
        return DisabledLlmAdapter()
    credential = api_key if api_key is not None else os.environ.get(_CREDENTIAL_ENV[provider])
    if provider == "gemini":
        return GeminiAdapter(api_key=credential, transport=transport)
    if provider == "openai":
        return OpenAiAdapter(api_key=credential, transport=transport)
    return DeepSeekAdapter(api_key=credential, transport=transport)


__all__ = ["make_llm_adapter"]
