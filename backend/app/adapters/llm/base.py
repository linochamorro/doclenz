"""Base común de los adaptadores HTTP y validación de citas del proveedor.

Garantía de privacidad: el cuerpo enviado se construye **exclusivamente** a
partir de los ``RetrievedPassage`` de la consulta actual. El prompt es la
pregunta del usuario, nunca un documento almacenado.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, ClassVar

import httpx

from app.adapters.llm.errors import LlmAdapterError
from app.domain.citations import AuthoritativeChunk, GroundedCitation, validate_grounding
from app.ports import LlmProviderPort, LlmResponse, RetrievedPassage, SearchHit

DEFAULT_TIMEOUT_SECONDS = 5.0


def _int_or(value: object, default: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return int(value)


def build_context(passages: Sequence[RetrievedPassage]) -> str:
    """Serializa únicamente los fragmentos recuperados, numerados y sin inventario."""

    if not passages:
        return "(sin fragmentos recuperados para esta consulta)"
    return "\n\n".join(
        f"[fragmento {position}] {passage.text}"
        for position, passage in enumerate(passages, start=1)
    )


def build_user_prompt(prompt: str, passages: Sequence[RetrievedPassage]) -> str:
    """Compone el texto del usuario con la pregunta y los fragmentos recuperados."""

    return (
        f"{prompt}\n\n"
        "Fragmentos recuperados de la consulta actual "
        "(no se envía ningún archivo completo ni otro documento):\n"
        f"{build_context(passages)}"
    )


def _authoritative_from_passages(
    passages: Sequence[RetrievedPassage],
) -> dict[tuple[str, int, int], AuthoritativeChunk]:
    """Verdad de grounding limitada a los fragmentos que realmente viajaron."""

    return {
        (passage.document_id, passage.page_number, position): AuthoritativeChunk(
            document_id=passage.document_id,
            document_title=passage.document_id,
            page_number=passage.page_number,
            chunk_index=position,
            char_start=0,
            char_end=len(passage.text),
            content=passage.text,
        )
        for position, passage in enumerate(passages)
    }


def validate_provider_citations(
    raw: object,
    passages: Sequence[RetrievedPassage],
) -> tuple[SearchHit, ...]:
    """Acepta solo citas que resolvieron contra un fragmento recuperado.

    Reutiliza ``validate_grounding``: cualquier identificador, página, rango o
    snippet que no corresponda al payload enviado se descarta sin exponerlo.
    """

    if not isinstance(raw, list):
        return ()
    authoritative = _authoritative_from_passages(passages)
    accepted: list[SearchHit] = []
    for item in raw:
        if not isinstance(item, Mapping):
            continue
        position = _int_or(item.get("passage_index", item.get("chunk_index")), -1)
        if position < 0 or position >= len(passages):
            continue
        passage = passages[position]
        snippet = item.get("snippet", passage.text)
        if not isinstance(snippet, str):
            continue
        candidate = GroundedCitation(
            document_id=str(item.get("document_id", passage.document_id)),
            document_title=str(item.get("document_title", passage.document_id)),
            page_number=_int_or(item.get("page_number"), passage.page_number),
            chunk_index=position,
            char_start=_int_or(item.get("char_start"), 0),
            char_end=_int_or(item.get("char_end"), len(snippet)),
            snippet=snippet,
            score=float(item.get("score", 1.0)),
        )
        result = validate_grounding(candidate, authoritative)
        if result.citation is None:
            continue
        grounded = result.citation
        accepted.append(
            SearchHit(
                document_id=grounded.document_id,
                page_number=grounded.page_number,
                chunk_index=grounded.chunk_index,
                snippet=grounded.snippet,
                score=grounded.score,
            )
        )
    return tuple(accepted)


class BaseHttpLlmAdapter(LlmProviderPort):
    """Plantilla HTTP con transporte inyectable y timeouts estrictos."""

    provider: ClassVar[str] = "base"
    default_base_url: ClassVar[str] = ""
    model: ClassVar[str] = ""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        transport: httpx.BaseTransport | None = None,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        self._api_key = api_key or ""
        self._transport = transport
        self._base_url = base_url or self.default_base_url
        self._timeout = timeout

    def generate(
        self,
        prompt: str,
        passages: Sequence[RetrievedPassage],
        external_llm_consent: bool,
    ) -> LlmResponse:
        if not external_llm_consent:
            raise LlmAdapterError(
                "EXTERNAL_CONSENT_REQUIRED", "se requiere consentimiento explícito"
            )
        body = self._build_payload(prompt, passages)
        payload = self._request(body)
        text = self._extract_text(payload)
        return LlmResponse(
            text=text,
            provider=self.provider,
            citations=validate_provider_citations(payload.get("citations"), passages),
        )

    def _build_payload(self, prompt: str, passages: Sequence[RetrievedPassage]) -> dict[str, Any]:
        raise NotImplementedError

    def _headers(self) -> dict[str, str]:
        return {}

    def _request(self, body: dict[str, Any]) -> dict[str, Any]:
        try:
            with httpx.Client(
                transport=self._transport,
                timeout=httpx.Timeout(self._timeout),
            ) as client:
                response = client.post(self._base_url, json=body, headers=self._headers())
                response.raise_for_status()
                data = response.json()
        except httpx.TimeoutException as exc:
            raise LlmAdapterError("LLM_TIMEOUT", "el proveedor no respondió a tiempo") from exc
        except httpx.HTTPStatusError as exc:
            raise LlmAdapterError(
                "LLM_HTTP_ERROR", f"el proveedor devolvió HTTP {exc.response.status_code}"
            ) from exc
        except httpx.RequestError as exc:
            raise LlmAdapterError(
                "LLM_TRANSPORT_ERROR", "no se pudo contactar al proveedor"
            ) from exc
        except ValueError as exc:
            raise LlmAdapterError(
                "LLM_INVALID_RESPONSE", "respuesta del proveedor no válida"
            ) from exc
        if not isinstance(data, dict):
            raise LlmAdapterError("LLM_INVALID_RESPONSE", "respuesta del proveedor no válida")
        return data

    def _extract_text(self, payload: Mapping[str, Any]) -> str:
        raise NotImplementedError


def _text_from_path(payload: Mapping[str, Any], keys: Sequence[str | int]) -> str:
    current: Any = payload
    for key in keys:
        if isinstance(current, Mapping):
            if key not in current:
                raise LlmAdapterError("LLM_INVALID_RESPONSE", "respuesta del proveedor no válida")
            current = current[key]
        elif (
            isinstance(current, Sequence)
            and not isinstance(current, (str, bytes))
            and isinstance(key, int)
            and 0 <= key < len(current)
        ):
            current = current[key]
        else:
            raise LlmAdapterError("LLM_INVALID_RESPONSE", "respuesta del proveedor no válida")
    if not isinstance(current, str) or not current.strip():
        raise LlmAdapterError("LLM_INVALID_RESPONSE", "respuesta del proveedor no válida")
    return current


__all__ = [
    "DEFAULT_TIMEOUT_SECONDS",
    "BaseHttpLlmAdapter",
    "build_context",
    "build_user_prompt",
    "validate_provider_citations",
]
