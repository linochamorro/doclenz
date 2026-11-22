"""Adaptador opcional para la API Chat Completions de OpenAI."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from app.adapters.llm.base import BaseHttpLlmAdapter, _text_from_path, build_user_prompt
from app.ports import RetrievedPassage


class OpenAiAdapter(BaseHttpLlmAdapter):
    """Implementación de `LlmProviderPort` para OpenAI."""

    provider = "openai"
    default_base_url = "https://api.openai.com/v1/chat/completions"
    model = "gpt-4o-mini"

    def _build_payload(self, prompt: str, passages: Sequence[RetrievedPassage]) -> dict[str, Any]:
        return {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": build_user_prompt(prompt, passages),
                }
            ],
        }

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}

    def _extract_text(self, payload: Mapping[str, Any]) -> str:
        return _text_from_path(payload, ("choices", 0, "message", "content"))


__all__ = ["OpenAiAdapter"]
