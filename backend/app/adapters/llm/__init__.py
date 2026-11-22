"""Adaptadores opcionales de proveedores LLM detrás de `LlmProviderPort`."""

from __future__ import annotations

from app.adapters.llm.deepseek import DeepSeekAdapter
from app.adapters.llm.disabled import DisabledLlmAdapter
from app.adapters.llm.errors import LlmAdapterError
from app.adapters.llm.factory import make_llm_adapter
from app.adapters.llm.gemini import GeminiAdapter
from app.adapters.llm.openai_adapter import OpenAiAdapter

__all__ = [
    "DeepSeekAdapter",
    "DisabledLlmAdapter",
    "GeminiAdapter",
    "LlmAdapterError",
    "OpenAiAdapter",
    "make_llm_adapter",
]
