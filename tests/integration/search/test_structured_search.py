"""IMP6/CA-03 y CA-04: búsqueda estructurada, resumen prioritario y rango de montos."""

from __future__ import annotations

from typing import Any

import pytest
from conftest import F03ApiContext

PATCH_PAYLOAD: dict[str, Any] = {
    "receipt_type": "factura",
    "series": "F099",
    "correlative": "000777",
    "issue_date": "2026-01-10",
    "currency": "PEN",
    "issuer_ruc": "20999999999",
    "issuer_name": "EMISOR EDITADO UNICO",
    "customer_doc_type": "DNI",
    "customer_doc_number": "12345678",
    "customer_name": "CLIENTE EDITADO",
    "subtotal": "50.00",
    "tax_igv": "5.50",
    "total_amount": "55.50",
    "items": [
        {
            "line_number": 1,
            "quantity": "2",
            "unit": "NIU",
            "description": "SERVICIO EDITADO UNICO",
            "unit_price": "27.75",
            "line_total": "55.50",
        }
    ],
}


def _body(query: str, *, mode: str = "hybrid", **extra: Any) -> dict[str, Any]:
    return {"query": query, "mode": mode, "page_size": 200, **extra}


def _patch_document(context: F03ApiContext) -> None:
    response = context.client.patch(
        "/api/v1/documents/doc-a/receipt",
        headers=context.auth(),
        json=PATCH_PAYLOAD,
    )
    assert response.status_code == 200, response.text


def _search(context: F03ApiContext, query: str, **extra: Any) -> list[dict[str, Any]]:
    response = context.client.post(
        "/api/v1/search", headers=context.auth(), json=_body(query, **extra)
    )
    assert response.status_code == 200, response.text
    return list(response.json()["items"])


def test_search_result_exposes_structured_receipt_block(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search", headers=f03_api.auth(), json=_body("Suiza")
    )

    assert response.status_code == 200
    items = response.json()["items"]
    assert items
    receipt = items[0]["receipt"]
    assert receipt is not None
    assert set(receipt) == {
        "receipt_type",
        "series",
        "correlative",
        "receipt_number",
        "issue_date",
        "issuer_ruc",
        "issuer_name",
        "customer_doc_type",
        "customer_doc_number",
        "customer_name",
        "currency",
        "subtotal",
        "tax_igv",
        "total_amount",
        "matched_items",
    }


def test_edited_receipt_is_found_and_snippet_is_clean(f03_api: F03ApiContext) -> None:
    _patch_document(f03_api)

    items = _search(f03_api, "20999999999", mode="lexical")
    hits = [item for item in items if item["document_id"] == "doc-a"]
    assert len(hits) == 1
    hit = hits[0]
    assert hit["receipt"]["issuer_ruc"] == "20999999999"
    assert hit["receipt"]["issuer_name"] == "EMISOR EDITADO UNICO"
    assert "20999999999" in hit["snippet"]
    assert "EMISOR EDITADO UNICO" in hit["snippet"]
    assert "La factura de Suiza Labs" not in hit["snippet"]


def test_edited_item_is_found_and_reported_as_matched_item(f03_api: F03ApiContext) -> None:
    _patch_document(f03_api)

    items = _search(f03_api, "UNICO", mode="lexical")
    hits = [item for item in items if item["document_id"] == "doc-a"]
    assert len(hits) == 1
    matched = hits[0]["receipt"]["matched_items"]
    assert [item["description"] for item in matched] == ["SERVICIO EDITADO UNICO"]


def test_edited_amount_is_searchable_and_filters_by_range(f03_api: F03ApiContext) -> None:
    _patch_document(f03_api)

    items = _search(
        f03_api, "Suiza", mode="hybrid", amount_min="55.50", amount_max="55.50"
    )

    assert {item["document_id"] for item in items} == {"doc-a"}
    assert items[0]["receipt"]["total_amount"] == "55.50"


def test_semantic_summary_prioritizes_edited_header(f03_api: F03ApiContext) -> None:
    _patch_document(f03_api)

    items = _search(f03_api, "EMISOR EDITADO UNICO", mode="semantic")

    assert items
    assert items[0]["document_id"] == "doc-a"
    assert items[0]["receipt"]["issuer_name"] == "EMISOR EDITADO UNICO"


def test_empty_query_with_active_amount_filter_returns_matches(f03_api: F03ApiContext) -> None:
    _patch_document(f03_api)

    items = _search(f03_api, "", mode="lexical", amount_min="50", amount_max="60")

    assert {item["document_id"] for item in items} == {"doc-a"}


# IMP6-T03-A01: `review_status` es ámbito de la ruta, no un filtro de usuario.
# Una consulta vacía sin filtros reales no debe listar la biblioteca.
@pytest.mark.parametrize("mode", ["lexical", "hybrid", "semantic"])
def test_empty_query_without_filters_returns_no_results(
    f03_api: F03ApiContext, mode: str
) -> None:
    response = f03_api.client.post(
        "/api/v1/search", headers=f03_api.auth(), json=_body("", mode=mode)
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["items"] == []
    assert payload["total"] == 0


def test_whitespace_query_without_filters_returns_no_results(
    f03_api: F03ApiContext,
) -> None:
    response = f03_api.client.post(
        "/api/v1/search", headers=f03_api.auth(), json=_body("   ", mode="hybrid")
    )

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 0


def test_empty_query_with_only_date_range_returns_filtered_results(
    f03_api: F03ApiContext,
) -> None:
    items = _search(
        f03_api,
        "",
        mode="lexical",
        date_from="2026-02-01",
        date_to="2026-03-31",
    )

    assert {item["document_id"] for item in items} == {"doc-b", "doc-d"}


def test_phrase_without_query_still_searches_text(f03_api: F03ApiContext) -> None:
    items = _search(f03_api, "", mode="lexical", phrase="Suiza Labs")

    assert {item["document_id"] for item in items} == {"doc-a", "doc-c", "doc-e"}


def test_negative_amount_is_rejected_with_clear_code(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search",
        headers=f03_api.auth(),
        json=_body("Suiza", amount_min="-0.01"),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_AMOUNT"


def test_inverted_amount_range_is_rejected(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search",
        headers=f03_api.auth(),
        json=_body("Suiza", amount_min="100", amount_max="10"),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_AMOUNT_RANGE"


def test_inverted_date_range_is_rejected(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search",
        headers=f03_api.auth(),
        json=_body("Suiza", date_from="2026-02-01", date_to="2026-01-01"),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_DATE_RANGE"


def test_date_eq_still_works_alongside_amount_filters(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search",
        headers=f03_api.auth(),
        json=_body("Suiza", profile_id="contract", date_eq="2026-01-10"),
    )

    assert response.status_code == 200
    assert {item["document_id"] for item in response.json()["items"]} == {"doc-c"}
