"""CA-08 — Adaptadores LLM con `httpx.MockTransport` (0 llamadas reales, G-5)."""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

import httpx
import pytest
from app.adapters.llm import (
    DeepSeekAdapter,
    DisabledLlmAdapter,
    GeminiAdapter,
    LlmAdapterError,
    OpenAiAdapter,
    make_llm_adapter,
)
from app.ports import RetrievedPassage

_FULL_DOCUMENT = "CONTENIDO DEL ARCHIVO COMPLETO QUE NUNCA DEBE VIAJAR"
_LEAK_MARKER = "SENTINEL-DO-NOT-LEAK-1234567890"


def _passages() -> list[RetrievedPassage]:
    return [
        RetrievedPassage("doc-a", 1, "La factura de Suiza Labs corresponde al mes de enero."),
        RetrievedPassage("doc-b", 2, "Pago de alquiler de la oficina central."),
    ]


def _mock(
    handler: Any,
) -> tuple[httpx.MockTransport, list[httpx.Request]]:
    captured: list[httpx.Request] = []

    def capturing(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return handler(request)

    return httpx.MockTransport(capturing), captured


def _success_handler(request: httpx.Request, *, native: str) -> httpx.Response:
    del request
    payload = {
        "text": "Respuesta asistida de prueba.",
        "citations": [
            {"passage_index": 0, "snippet": _passages()[0].text, "score": 0.91},
        ],
    }
    if native == "gemini":
        body = {"candidates": [{"content": {"parts": [{"text": payload["text"]}]}}], "citations": payload["citations"]}
    else:
        body = {"choices": [{"message": {"content": payload["text"]}}], "citations": payload["citations"]}
    return httpx.Response(200, json=body)


def test_disabled_adapter_always_reports_llm_disabled() -> None:
    with pytest.raises(LlmAdapterError) as excinfo:
        DisabledLlmAdapter().generate("q", _passages(), True)

    assert excinfo.value.code == "LLM_DISABLED"


@pytest.mark.parametrize("provider", ["gemini", "openai", "deepseek"])
def test_consent_is_required_before_any_request(provider: str) -> None:
    transport, captured = _mock(lambda request: _success_handler(request, native=provider))
    adapter = make_llm_adapter(provider=provider, transport=transport, api_key="test-key")

    with pytest.raises(LlmAdapterError) as excinfo:
        adapter.generate("q", _passages(), False)

    assert excinfo.value.code == "EXTERNAL_CONSENT_REQUIRED"
    assert captured == [], "sin consentimiento no se debe abrir ninguna petición"


def test_factory_returns_disabled_by_default() -> None:
    adapter = make_llm_adapter(provider="disabled")

    assert isinstance(adapter, DisabledLlmAdapter)


def test_factory_honours_disabled_when_llm_is_off() -> None:
    adapter = make_llm_adapter(provider="gemini", enabled=False)

    assert isinstance(adapter, DisabledLlmAdapter)


def test_gemini_sends_only_retrieved_passages() -> None:
    transport, captured = _mock(lambda request: _success_handler(request, native="gemini"))
    adapter = GeminiAdapter(api_key="test-key", transport=transport)

    response = adapter.generate("¿Qué dice Suiza Labs?", _passages(), True)

    assert response.provider == "gemini"
    assert len(captured) == 1
    body = json.loads(captured[0].content)
    serialized = json.dumps(body, ensure_ascii=False)
    for passage in _passages():
        assert passage.text in serialized
    assert _FULL_DOCUMENT not in serialized
    assert "doc-c" not in serialized
    assert response.text == "Respuesta asistida de prueba."


def test_openai_sends_only_retrieved_passages() -> None:
    transport, captured = _mock(lambda request: _success_handler(request, native="openai"))
    adapter = OpenAiAdapter(api_key="test-key", transport=transport)

    response = adapter.generate("¿Qué dice Suiza Labs?", _passages(), True)

    assert response.provider == "openai"
    body = json.loads(captured[0].content)
    serialized = json.dumps(body, ensure_ascii=False)
    assert _passages()[0].text in serialized
    assert _passages()[1].text in serialized
    assert _FULL_DOCUMENT not in serialized


def test_deepseek_sends_only_retrieved_passages() -> None:
    transport, captured = _mock(lambda request: _success_handler(request, native="deepseek"))
    adapter = DeepSeekAdapter(api_key="test-key", transport=transport)

    response = adapter.generate("¿Qué dice Suiza Labs?", _passages(), True)

    assert response.provider == "deepseek"
    serialized = captured[0].content.decode("utf-8")
    assert _passages()[0].text in serialized
    assert _FULL_DOCUMENT not in serialized


def test_provider_citations_are_validated_against_passages() -> None:
    transport, _ = _mock(lambda request: _success_handler(request, native="openai"))
    adapter = OpenAiAdapter(api_key="test-key", transport=transport)

    response = adapter.generate("q", _passages(), True)

    assert len(response.citations) == 1
    citation = response.citations[0]
    assert citation.document_id == "doc-a"
    assert citation.page_number == 1
    assert citation.snippet == _passages()[0].text


def test_orphan_citations_are_filtered_out() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "respuesta"}}],
                "citations": [
                    {"passage_index": 99, "snippet": "fuera de contexto"},
                    {"passage_index": -1, "snippet": "indice negativo"},
                ],
            },
        )

    transport, _ = _mock(handler)
    adapter = OpenAiAdapter(api_key="test-key", transport=transport)

    response = adapter.generate("q", _passages(), True)

    assert response.citations == ()


def test_citation_from_another_document_is_rejected() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "respuesta"}}],
                "citations": [{"passage_index": 0, "document_id": "doc-c", "snippet": _passages()[0].text}],
            },
        )

    transport, _ = _mock(handler)
    adapter = OpenAiAdapter(api_key="test-key", transport=transport)

    response = adapter.generate("q", _passages(), True)

    assert response.citations == ()


def test_tampered_snippet_is_filtered_by_grounding() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "respuesta"}}],
                "citations": [{"passage_index": 0, "snippet": "texto inventado nunca recuperado"}],
            },
        )

    transport, _ = _mock(handler)
    adapter = OpenAiAdapter(api_key="test-key", transport=transport)

    response = adapter.generate("q", _passages(), True)

    assert response.citations == ()


def test_http_4xx_does_not_leak_the_provider_body() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(401, json={"error": {"message": _LEAK_MARKER}})

    transport, _ = _mock(handler)
    adapter = GeminiAdapter(api_key=_LEAK_MARKER, transport=transport)

    with pytest.raises(LlmAdapterError) as excinfo:
        adapter.generate("q", _passages(), True)

    assert excinfo.value.code == "LLM_HTTP_ERROR"
    assert _LEAK_MARKER not in str(excinfo.value)


def test_http_5xx_is_mapped_to_a_clear_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(503, text="upstream unavailable")

    transport, _ = _mock(handler)
    adapter = DeepSeekAdapter(api_key="test-key", transport=transport)

    with pytest.raises(LlmAdapterError) as excinfo:
        adapter.generate("q", _passages(), True)

    assert excinfo.value.code == "LLM_HTTP_ERROR"


def test_timeout_is_mapped_without_host_details() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("simulated timeout", request=request)

    transport, _ = _mock(handler)
    adapter = OpenAiAdapter(api_key="test-key", transport=transport, timeout=0.01)

    with pytest.raises(LlmAdapterError) as excinfo:
        adapter.generate("q", _passages(), True)

    assert excinfo.value.code == "LLM_TIMEOUT"


def test_malformed_response_is_rejected() -> None:
    transport, _ = _mock(lambda request: httpx.Response(200, json={"unexpected": "shape"}))
    adapter = OpenAiAdapter(api_key="test-key", transport=transport)

    with pytest.raises(LlmAdapterError) as excinfo:
        adapter.generate("q", _passages(), True)

    assert excinfo.value.code == "LLM_INVALID_RESPONSE"


def test_empty_passages_still_build_a_valid_request() -> None:
    transport, captured = _mock(lambda request: _success_handler(request, native="openai"))
    adapter = OpenAiAdapter(api_key="test-key", transport=transport)

    response = adapter.generate("q", [] , True)

    assert len(captured) == 1
    assert response.citations == ()
