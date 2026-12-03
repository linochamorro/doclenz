"""Pruebas de integración HTTP de `POST /api/v1/search` (CA-03)."""

from __future__ import annotations

from typing import Any

from conftest import F03ApiContext


def _body(
    query: str,
    *,
    mode: str = "hybrid",
    page: int = 1,
    page_size: int = 20,
    **extra: Any,
) -> dict[str, Any]:
    return {"query": query, "mode": mode, "page": page, "page_size": page_size, **extra}


def test_unauthenticated_search_is_rejected(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post("/api/v1/search", json=_body("Suiza"))

    assert response.status_code == 401


def test_search_dto_matches_planned_contract(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search", headers=f03_api.auth(), json=_body("Suiza")
    )

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"items", "total", "page", "page_size"}
    assert payload["total"] >= 1
    item = payload["items"][0]
    assert set(item) == {
        "document_id",
        "title",
        "page",
        "chunk_index",
        "snippet",
        "score",
        "citation",
        "receipt",
        "can_delete",
    }
    assert isinstance(item["score"], float)
    assert item["page"] >= 1
    assert "pág." in item["citation"]
    assert item["snippet"]
    assert item["receipt"] is not None


def test_user_role_can_search(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search", headers=f03_api.auth("user-test"), json=_body("Suiza")
    )

    assert response.status_code == 200
    assert response.json()["total"] >= 1


def test_profile_and_date_range_filters_combine(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search",
        headers=f03_api.auth(),
        json=_body(
            "Suiza",
            profile_id="invoice",
            date_from="2026-01-01",
            date_to="2026-01-31",
        ),
    )

    assert response.status_code == 200
    assert {item["document_id"] for item in response.json()["items"]} == {"doc-a"}


def test_date_eq_filter(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search",
        headers=f03_api.auth(),
        json=_body("Suiza", profile_id="contract", date_eq="2026-01-10"),
    )

    assert response.status_code == 200
    assert {item["document_id"] for item in response.json()["items"]} == {"doc-c"}


def test_exact_phrase_suiza_labs(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search",
        headers=f03_api.auth(),
        json=_body("factura", mode="lexical", phrase="Suiza Labs"),
    )

    assert response.status_code == 200
    items = response.json()["items"]
    assert items
    assert {item["document_id"] for item in items} == {"doc-a"}
    assert all("suiza labs" in item["snippet"].casefold() for item in items)


def test_unmatched_phrase_returns_no_results(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search",
        headers=f03_api.auth(),
        json=_body("factura", mode="lexical", phrase="Suiza Madrid"),
    )

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 0


def test_lexical_mode_limits_results_to_text_matches(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search", headers=f03_api.auth(), json=_body("alquiler", mode="lexical")
    )

    assert response.status_code == 200
    assert {item["document_id"] for item in response.json()["items"]} == {"doc-b"}


def test_semantic_mode_returns_vector_rankings(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search",
        headers=f03_api.auth(),
        json=_body("acuerdo legal contrato", mode="semantic"),
    )

    assert response.status_code == 200
    items = response.json()["items"]
    assert items
    assert items[0]["document_id"] == "doc-c"


def test_hybrid_pagination_is_exhaustive_without_top3_truncation(
    f03_api: F03ApiContext,
) -> None:
    collected: list[dict[str, Any]] = []
    total: int | None = None
    for page_number in (1, 2, 3, 4, 5, 6):
        response = f03_api.client.post(
            "/api/v1/search",
            headers=f03_api.auth(),
            json=_body("Suiza", page=page_number, page_size=2),
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["page"] == page_number
        assert payload["page_size"] == 2
        if total is None:
            total = payload["total"]
        assert payload["total"] == total
        assert len(payload["items"]) <= 2
        collected.extend(payload["items"])
        if len(collected) >= total:
            break

    assert total is not None and total > 3
    assert len(collected) == total
    assert len({item["document_id"] for item in collected}) > 3


def test_hybrid_ranking_is_deterministic(f03_api: F03ApiContext) -> None:
    request = _body("Suiza", page_size=20)
    first = f03_api.client.post("/api/v1/search", headers=f03_api.auth(), json=request)
    second = f03_api.client.post("/api/v1/search", headers=f03_api.auth(), json=request)

    assert first.status_code == second.status_code == 200
    assert [
        (item["document_id"], item["page"], item["score"]) for item in first.json()["items"]
    ] == [(item["document_id"], item["page"], item["score"]) for item in second.json()["items"]]


def test_null_embedding_adapter_degrades_cleanly_to_lexical(
    f03_api_lexical: F03ApiContext,
) -> None:
    hybrid = f03_api_lexical.client.post(
        "/api/v1/search", headers=f03_api_lexical.auth(), json=_body("Suiza")
    )
    semantic = f03_api_lexical.client.post(
        "/api/v1/search",
        headers=f03_api_lexical.auth(),
        json=_body("Suiza", mode="semantic"),
    )

    assert hybrid.status_code == semantic.status_code == 200
    assert hybrid.json()["total"] >= 1
    assert semantic.json()["items"] == hybrid.json()["items"]


def test_semantic_disabled_in_settings_degrades_to_lexical(f03_api: F03ApiContext) -> None:
    f03_api.set_semantic_enabled(False)
    response = f03_api.client.post(
        "/api/v1/search", headers=f03_api.auth(), json=_body("Suiza", mode="semantic")
    )

    assert response.status_code == 200
    assert response.json()["total"] >= 1


def test_invalid_date_is_rejected(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search", headers=f03_api.auth(), json=_body("Suiza", date_eq="not-a-date")
    )

    assert response.status_code == 422


def test_phrase_is_combined_with_query(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search",
        headers=f03_api.auth(),
        json=_body("Suiza", mode="lexical", phrase="proyecto"),
    )

    assert response.status_code == 200
    items = response.json()["items"]
    assert items
    assert all("proyecto" in item["snippet"].casefold() for item in items)
    assert "doc-e" in {item["document_id"] for item in items}


def test_no_matches_returns_empty_page(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search",
        headers=f03_api.auth(),
        json=_body("xyzzy inexistente", mode="lexical"),
    )

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "page": 1, "page_size": 20}


def test_real_fastembed_embeddings_work_end_to_end(
    f03_api_real_embeddings: F03ApiContext,
) -> None:
    context = f03_api_real_embeddings
    response = context.client.post(
        "/api/v1/search", headers=context.auth(), json=_body("Suiza Labs", mode="semantic")
    )

    assert response.status_code == 200
    items = response.json()["items"]
    assert items
    assert all(item["score"] > 0 for item in items)
