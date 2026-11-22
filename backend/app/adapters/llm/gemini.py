"""Adaptador opcional para Gemini (Google generativelanguage API)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from app.adapters.llm.base import BaseHttpLlmAdapter, _text_from_path, build_user_prompt
from app.ports import RetrievedPassage


class GeminiAdapter(BaseHttpLlmAdapter):
    """Implementación de `LlmProviderPort` para Gemini."""

    provider = "gemini"
    default_base_url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-2.0-flash:generateContent"
    )
    model = "gemini-2.0-flash"

    def _build_payload(self, prompt: str, passages: Sequence[RetrievedPassage]) -> dict[str, Any]:
        return {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": build_user_prompt(prompt, passages)}],
                }
            ]
        }

    def _headers(self) -> dict[str, str]:
        return {"x-goog-api-key": self._api_key} if self._api_key else {}

    def _extract_text(self, payload: Mapping[str, Any]) -> str:
        return _text_from_path(payload, ("candidates", 0, "content", "parts", 0, "text"))


__all__ = ["GeminiAdapter"]
