"""CA-08 — Integración HTTP del modo `llm_assisted` en `POST /api/v1/query`."""

from __future__ import annotations

import json
from typing import Any

import httpx
from conftest import F03ApiContext

_FULL_DOCUMENT = "ARCHIVO ORIGINAL COMPLETO NUNCA ENVIADO"
_LEAK_MARKER = "UPSTREAM-SECRET-DO-NOT-LEAK-1234567890"


def _body(**extra: Any) -> dict[str, Any]:
    return {
        "question": "Suiza Labs",
        "mode": "llm_assisted",
        "external_llm_consent": True,
        **extra,
    }


def _ok_response(native: str, *, citations: list[dict[str, Any]] | None = None) -> httpx.Response:
    text = "Respuesta asistida verificada."
    safe_citations = citations if citations is not None else [{"passage_index": 0, "score": 0.9}]
    if native == "gemini":
        body: dict[str, Any] = {
            "candidates": [{"content": {"parts": [{"text": text}]}}],
            "citations": safe_citations,
        }
    else:
        body = {
            "choices": [{"message": {"content": text}}],
            "citations": safe_citations,
        }
    return httpx.Response(200, json=body)


def _code(response: httpx.Response) -> str:
    return response.json()["error"]["code"]


def test_llm_assisted_blocked_when_llm_disabled(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post("/api/v1/query", headers=f03_api.auth(), json=_body())

    assert response.status_code == 422
    assert _code(response) == "LLM_DISABLED"


def test_llm_assisted_blocked_without_external_consent(f03_api: F03ApiContext) -> None:
    transport = httpx.MockTransport(lambda request: _ok_response("gemini"))
    f03_api.set_llm(enabled=True, provider="gemini", transport=transport, api_key="test-key")

    response = f03_api.client.post(
        "/api/v1/query",
        headers=f03_api.auth(),
        json=_body(external_llm_consent=False),
    )

    assert response.status_code == 422
    assert _code(response) == "EXTERNAL_CONSENT_REQUIRED"


def test_llm_assisted_returns_mode_provider_and_verified_citations(
    f03_api: F03ApiContext,
) -> None:
    transport = httpx.MockTransport(lambda request: _ok_response("gemini"))
    f03_api.set_llm(enabled=True, provider="gemini", transport=transport, api_key="test-key")

    response = f03_api.client.post("/api/v1/query", headers=f03_api.auth(), json=_body())

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"answer", "mode_used", "provider", "citations"}
    assert payload["mode_used"] == "llm_assisted"
    assert payload["provider"] == "gemini"
    assert payload["answer"] == "Respuesta asistida verificada."
    assert payload["citations"]
    assert set(payload["citations"][0]) == {
        "document_id",
        "title",
        "page",
        "chunk_index",
        "snippet",
        "citation",
    }


def test_llm_assisted_sends_only_retrieved_passages(f03_api: F03ApiContext) -> None:
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return _ok_response("openai")

    f03_api.set_llm(
        enabled=True,
        provider="openai",
        transport=httpx.MockTransport(handler),
        api_key="test-key",
    )

    response = f03_api.client.post(
        "/api/v1/query",
        headers=f03_api.auth(),
        json=_body(question="alquiler de la oficina"),
    )

    assert response.status_code == 200
    assert captured
    serialized = json.dumps(json.loads(captured[0].content), ensure_ascii=False)
    assert "Pago de alquiler de la oficina central." in serialized
    assert _FULL_DOCUMENT not in serialized
    assert "La factura de Suiza Labs corresponde al mes de enero." not in serialized


def test_llm_assisted_filters_orphan_citations(f03_api: F03ApiContext) -> None:
    transport = httpx.MockTransport(
        lambda request: _ok_response(
            "gemini", citations=[{"passage_index": 99, "snippet": "citación huérfana"}]
        )
    )
    f03_api.set_llm(enabled=True, provider="gemini", transport=transport, api_key="test-key")

    response = f03_api.client.post("/api/v1/query", headers=f03_api.auth(), json=_body())

    assert response.status_code == 200
    assert response.json()["citations"] == []


def test_local_mode_is_unchanged_when_llm_is_enabled(f03_api: F03ApiContext) -> None:
    transport = httpx.MockTransport(lambda request: _ok_response("gemini"))
    f03_api.set_llm(enabled=True, provider="gemini", transport=transport, api_key="test-key")

    response = f03_api.client.post(
        "/api/v1/query",
        headers=f03_api.auth(),
        json=_body(mode="local_extractive"),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode_used"] == "local_extractive"
    assert payload["provider"] is None
    assert payload["citations"]


def test_llm_http_error_is_reported_without_upstream_details(f03_api: F03ApiContext) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(502, json={"error": {"message": _LEAK_MARKER}})

    f03_api.set_llm(
        enabled=True,
        provider="deepseek",
        transport=httpx.MockTransport(handler),
        api_key=_LEAK_MARKER,
    )

    response = f03_api.client.post("/api/v1/query", headers=f03_api.auth(), json=_body())

    assert response.status_code == 422
    assert _code(response) == "LLM_HTTP_ERROR"
    assert _LEAK_MARKER not in response.text


def test_llm_timeout_is_reported_clearly(f03_api: F03ApiContext) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("simulated", request=request)

    f03_api.set_llm(
        enabled=True,
        provider="openai",
        transport=httpx.MockTransport(handler),
        api_key="test-key",
    )

    response = f03_api.client.post("/api/v1/query", headers=f03_api.auth(), json=_body())

    assert response.status_code == 422
    assert _code(response) == "LLM_TIMEOUT"
