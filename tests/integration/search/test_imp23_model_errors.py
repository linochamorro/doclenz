"""IMP23-T01: evals sin modelos OCR (503) y degradación semántica a léxico (200)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

import pytest
from app.adapters.ocr.model_assets import ModelProvisionError

if TYPE_CHECKING:
    from conftest import F03ApiContext


class _RaisingEmbeddingAdapter:
    """Adaptador que anuncia disponibilidad pero falla al vectorizar en runtime."""

    def __init__(self) -> None:
        self.calls = 0

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls += 1
        raise RuntimeError("synthetic onnx failure at hidden-cache-root")

    def available(self) -> bool:
        return True

    @property
    def dimension(self) -> int:
        return 384


def _query_body(question: str, **extra: Any) -> dict[str, Any]:
    return {
        "question": question,
        "mode": "local_extractive",
        "external_llm_consent": False,
        **extra,
    }


def test_query_degrades_to_lexical_when_embedding_adapter_raises(f03_api: F03ApiContext) -> None:
    adapter = _RaisingEmbeddingAdapter()
    f03_api.client.app.state.search_embedding_adapter = adapter

    response = f03_api.client.post(
        "/api/v1/query",
        headers=f03_api.auth(),
        json=_query_body("Suiza Labs"),
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["citations"]
    assert adapter.calls >= 1
    assert "hidden-cache-root" not in response.text


def test_search_hybrid_degrades_to_lexical_when_embedding_adapter_raises(
    f03_api: F03ApiContext,
) -> None:
    adapter = _RaisingEmbeddingAdapter()
    f03_api.client.app.state.search_embedding_adapter = adapter

    response = f03_api.client.post(
        "/api/v1/search",
        headers=f03_api.auth(),
        json={"query": "Suiza Labs", "mode": "hybrid"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["total"] >= 1
    assert "hidden-cache-root" not in response.text


def test_evals_run_without_ocr_models_returns_503_ocr_model_unavailable(
    f03_api: F03ApiContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.adapters.ocr import local_ocr

    def _missing_model(self: object, content: bytes, media_type: str) -> Sequence[object]:
        del self, content, media_type
        raise ModelProvisionError("approved PP-OCRv6 model is not provisioned at hidden-root")

    monkeypatch.setattr(local_ocr.LocalOcrAdapter, "extract_text", _missing_model)

    response = f03_api.client.post(
        "/api/v1/evals/runs",
        headers=f03_api.auth(),
        json={},
    )

    assert response.status_code == 503, response.text
    assert response.headers["content-type"].startswith("application/json")
    assert response.json() == {"error": {"code": "OCR_MODEL_UNAVAILABLE"}}
    assert "approved" not in response.text
    assert "hidden-root" not in response.text
    assert "Traceback" not in response.text
    listing = f03_api.client.get("/api/v1/evals/runs", headers=f03_api.auth())
    assert listing.status_code == 200
    assert listing.json()["total"] == 0
