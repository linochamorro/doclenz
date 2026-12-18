"""IMP24-T01 (CA-02): `POST api/v1/search?exact=true` sensible a tildes."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from app.adapters.db.models import (
    Document,
    DocumentChunk,
    Receipt,
    ReceiptItem,
)
from conftest import DeterministicEmbeddingAdapter, F03ApiContext


def _seed_receipt(
    context: F03ApiContext,
    document_id: str,
    *,
    profile_id: str = "factura",
    receipt_type: str = "factura",
    title: str = "Comprobante sintetico",
    issuer_name: str | None = "EMISOR GENERICO",
    issue_date: date | None = date(2026, 1, 10),
    document_date: date | None = None,
    total_amount: Decimal | None = Decimal("10.00"),
    review_status: str = "confirmed",
    fields: dict[str, Any] | None = None,
    items: Sequence[str] = (),
    content: str | None = None,
) -> None:
    adapter = DeterministicEmbeddingAdapter()
    chunk_content = content or f"Texto OCR sintetico de {document_id}"
    vector = adapter.embed([chunk_content])[0]
    with context.sessions.begin() as session:
        session.add(
            Document(
                id=document_id,
                profile_id=profile_id,
                uploaded_by="admin-test",
                title=title,
                original_filename=f"{document_id}.txt",
                mime_type="text/plain",
                detected_format="txt",
                size_bytes=128,
                sha256=(f"synthetic-{document_id}" * 8)[:64],
                storage_rel_path=f"documents/{document_id}.txt",
                document_date=document_date,
                ocr_status="ready",
                ocr_engine="PyMuPDF/UTF-8",
                page_count=2,
                review_status=review_status,
            )
        )
        session.flush()
        session.add(
            Receipt(
                id=f"receipt-{document_id}",
                document_id=document_id,
                receipt_type=receipt_type,
                issue_date=issue_date,
                total_amount=total_amount,
                issuer_name=issuer_name,
                **(fields or {}),
            )
        )
        session.flush()
        for line_number, description in enumerate(items, start=1):
            session.add(
                ReceiptItem(
                    id=f"{document_id}-item-{line_number}",
                    receipt_id=f"receipt-{document_id}",
                    line_number=line_number,
                    description=description,
                )
            )
        session.add(
            DocumentChunk(
                id=f"{document_id}-chunk-1-0",
                document_id=document_id,
                page_number=1,
                chunk_index=0,
                content=chunk_content,
                char_start=0,
                char_end=len(chunk_content),
                embedding_vector=list(vector),
            )
        )


def _post(
    context: F03ApiContext,
    query: str = "",
    *,
    exact: bool | None = None,
    mode: str = "hybrid",
    headers: dict[str, str] | None = None,
    **extra: Any,
) -> Any:
    params: dict[str, str] = {}
    if exact is not None:
        params["exact"] = "true" if exact else "false"
    body: dict[str, Any] = {"query": query, "mode": mode, **extra}
    return context.client.post(
        "/api/v1/search",
        headers=context.auth() if headers is None else headers,
        params=params,
        json=body,
    )


def _seed_accent_pair(context: F03ApiContext) -> None:
    _seed_receipt(
        context,
        "doc-accented",
        issuer_name="BOTICA PRÓCERES FARMA",
        content="BOTICA PRÓCERES FARMA OCR sintetico con tilde",
    )
    _seed_receipt(
        context,
        "doc-plain",
        issuer_name="BOTICA PROCERES FARMA",
        content="BOTICA PROCERES FARMA OCR sintetico sin tilde",
    )


def test_exact_query_returns_only_accented_receipt(f03_api: F03ApiContext) -> None:
    _seed_accent_pair(f03_api)

    response = _post(f03_api, "BOTICA PRÓCERES FARMA", exact=True)

    assert response.status_code == 200, response.text
    payload = response.json()
    assert set(payload) == {"items", "total", "page", "page_size"}
    assert payload["total"] == 1
    assert payload["page"] == 1
    assert payload["page_size"] == 20
    assert len(payload["items"]) == 1
    item = payload["items"][0]
    assert item["document_id"] == "doc-accented"
    assert item["receipt"]["issuer_name"] == "BOTICA PRÓCERES FARMA"
    assert item["citation"]
    assert "pág." in item["citation"]
    assert "chars " in item["citation"]
    assert item["page"] == 1
    assert item["chunk_index"] == 0
    assert item["snippet"]


def test_exact_false_and_default_keep_current_behavior(f03_api: F03ApiContext) -> None:
    _seed_accent_pair(f03_api)

    explicit_false = _post(f03_api, "BOTICA", exact=False, mode="lexical")
    default = _post(f03_api, "BOTICA", mode="lexical")

    assert explicit_false.status_code == 200, explicit_false.text
    assert default.status_code == 200, default.text
    assert {
        item["document_id"] for item in explicit_false.json()["items"]
    } == {"doc-accented", "doc-plain"}
    assert {
        item["document_id"] for item in default.json()["items"]
    } == {"doc-accented", "doc-plain"}
    assert explicit_false.json()["total"] == default.json()["total"] == 2


def test_exact_search_requires_auth_and_accepts_user_role(f03_api: F03ApiContext) -> None:
    _seed_accent_pair(f03_api)

    unauthenticated = _post(
        f03_api, "BOTICA PRÓCERES FARMA", exact=True, headers={}
    )
    assert unauthenticated.status_code == 401

    user_response = f03_api.client.post(
        "/api/v1/search",
        params={"exact": "true"},
        headers=f03_api.auth("user-test"),
        json={"query": "BOTICA PRÓCERES FARMA", "mode": "hybrid"},
    )
    assert user_response.status_code == 200, user_response.text
    assert [item["document_id"] for item in user_response.json()["items"]] == [
        "doc-accented"
    ]


@pytest.mark.parametrize(
    ("body", "expected_code"),
    [
        ({"query": "BOTICA", "date_eq": "not-a-date"}, "INVALID_DATE"),
        ({"query": "BOTICA", "date_from": "2026-02-01", "date_to": "2026-01-01"}, "INVALID_DATE_RANGE"),
        ({"query": "BOTICA", "amount_min": "-0.01"}, "INVALID_AMOUNT"),
        ({"query": "BOTICA", "amount_min": "100", "amount_max": "10"}, "INVALID_AMOUNT_RANGE"),
    ],
)
def test_exact_search_keeps_validation_errors(
    f03_api: F03ApiContext, body: dict[str, Any], expected_code: str
) -> None:
    response = f03_api.client.post(
        "/api/v1/search",
        params={"exact": "true"},
        headers=f03_api.auth(),
        json={"mode": "hybrid", **body},
    )

    assert response.status_code == 422, response.text
    payload = response.json()
    assert payload["error"]["code"] == expected_code


def test_exact_search_combines_profile_date_and_amount_filters(
    f03_api: F03ApiContext,
) -> None:
    _seed_receipt(
        f03_api,
        "doc-exact-target",
        profile_id="factura",
        receipt_type="factura",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=date(2026, 6, 15),
        total_amount=Decimal("55.50"),
        fields={
            "issuer_ruc": "20111111111",
            "issuer_address": "AV. PRÓCERES 123",
            "customer_name": "CLIENTE SINTETICO",
            "customer_doc_number": "12345678",
            "customer_address": "CALLE SINTETICA 456",
            "series": "F001",
            "correlative": "000123",
        },
    )
    _seed_receipt(
        f03_api,
        "doc-exact-wrong-type",
        profile_id="boleta",
        receipt_type="boleta",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=date(2026, 6, 15),
        total_amount=Decimal("55.50"),
    )
    _seed_receipt(
        f03_api,
        "doc-exact-wrong-date",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=date(2026, 7, 1),
        total_amount=Decimal("55.50"),
    )
    _seed_receipt(
        f03_api,
        "doc-exact-wrong-amount",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=date(2026, 6, 15),
        total_amount=Decimal("90.00"),
    )
    _seed_receipt(
        f03_api,
        "doc-exact-draft",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=date(2026, 6, 15),
        total_amount=Decimal("55.50"),
        review_status="draft",
    )
    _seed_receipt(
        f03_api,
        "doc-exact-document-date",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=None,
        document_date=date(2026, 6, 15),
        total_amount=Decimal("55.50"),
    )

    response = _post(
        f03_api,
        "botica próceres",
        exact=True,
        profile_id="factura",
        date_from="2026-06-01",
        date_to="2026-06-30",
        amount_min="50.00",
        amount_max="60.00",
        page_size=200,
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total"] == 2
    assert {item["document_id"] for item in payload["items"]} == {
        "doc-exact-target",
        "doc-exact-document-date",
    }


def test_exact_search_paginates_and_accepts_page_size_1000(
    f03_api: F03ApiContext,
) -> None:
    for index in range(5):
        _seed_receipt(
            f03_api,
            f"doc-exact-page-{index}",
            issuer_name="BOTICA PRÓCERES FARMA",
            issue_date=date(2026, 3, index + 1),
            total_amount=Decimal("20.00"),
        )

    first = _post(f03_api, "BOTICA PRÓCERES FARMA", exact=True, page=1, page_size=2)
    second = _post(f03_api, "BOTICA PRÓCERES FARMA", exact=True, page=2, page_size=2)
    third = _post(f03_api, "BOTICA PRÓCERES FARMA", exact=True, page=3, page_size=2)
    large = _post(
        f03_api, "BOTICA PRÓCERES FARMA", exact=True, page=1, page_size=1000
    )
    too_large = _post(
        f03_api, "BOTICA PRÓCERES FARMA", exact=True, page=1, page_size=1001
    )

    assert too_large.status_code == 422
    first_payload = first.json()
    assert first.status_code == 200, first.text
    assert (first_payload["total"], first_payload["page"], first_payload["page_size"]) == (
        5,
        1,
        2,
    )
    assert [item["document_id"] for item in first_payload["items"]] == [
        "doc-exact-page-4",
        "doc-exact-page-3",
    ]
    assert [item["document_id"] for item in second.json()["items"]] == [
        "doc-exact-page-2",
        "doc-exact-page-1",
    ]
    assert [item["document_id"] for item in third.json()["items"]] == [
        "doc-exact-page-0"
    ]
    large_payload = large.json()
    assert large.status_code == 200, large.text
    assert large_payload["page_size"] == 1000
    assert large_payload["total"] == 5
    assert len(large_payload["items"]) == 5
    assert len({item["document_id"] for item in large_payload["items"]}) == 5


def test_exact_search_phrase_is_literal_and_accent_sensitive(
    f03_api: F03ApiContext,
) -> None:
    _seed_accent_pair(f03_api)

    accented = _post(f03_api, "BOTICA", exact=True, phrase="PRÓCERES")
    plain = _post(f03_api, "BOTICA", exact=True, phrase="PROCERES")

    assert accented.status_code == 200, accented.text
    assert plain.status_code == 200, plain.text
    assert [item["document_id"] for item in accented.json()["items"]] == [
        "doc-accented"
    ]
    assert [item["document_id"] for item in plain.json()["items"]] == ["doc-plain"]


def test_exact_search_skips_embeddings_and_never_mixes_semantic(
    f03_api: F03ApiContext,
) -> None:
    _seed_accent_pair(f03_api)

    class _SpyAdapter:
        def __init__(self) -> None:
            self.calls = 0

        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            self.calls += 1
            raise AssertionError("exact search must not call embeddings")

        def available(self) -> bool:
            return True

        @property
        def dimension(self) -> int:
            return 384

    spy = _SpyAdapter()
    f03_api.client.app.state.search_embedding_adapter = spy

    for mode in ("hybrid", "semantic"):
        response = _post(
            f03_api, "BOTICA PRÓCERES FARMA", exact=True, mode=mode
        )
        assert response.status_code == 200, response.text
        assert [item["document_id"] for item in response.json()["items"]] == [
            "doc-accented"
        ]
    assert spy.calls == 0


def test_exact_search_blank_query_keeps_filter_only_behavior(
    f03_api: F03ApiContext,
) -> None:
    _seed_receipt(
        f03_api,
        "doc-exact-filtered",
        issuer_name="EMISOR UNO",
        issue_date=date(2026, 6, 15),
        total_amount=Decimal("55.50"),
    )

    filtered = _post(
        f03_api,
        "",
        exact=True,
        profile_id="factura",
        date_eq="2026-06-15",
        amount_min="50",
        amount_max="60",
        page_size=200,
    )
    no_filters = _post(f03_api, "", exact=True)
    whitespace = _post(f03_api, "   ", exact=True)

    assert filtered.status_code == 200, filtered.text
    assert [item["document_id"] for item in filtered.json()["items"]] == [
        "doc-exact-filtered"
    ]
    assert no_filters.status_code == 200, no_filters.text
    assert no_filters.json()["total"] == 0
    assert whitespace.status_code == 200, whitespace.text
    assert whitespace.json()["total"] == 0


def test_exact_search_matches_item_description_and_title_via_api(
    f03_api: F03ApiContext,
) -> None:
    _seed_receipt(
        f03_api,
        "doc-exact-item",
        title="Comprobante neutro",
        items=("SERVICIO PRÓXIMOS MANTENIMIENTO",),
    )
    _seed_receipt(
        f03_api,
        "doc-exact-title",
        title="FACTURA PRÓCERES ESPECIAL",
    )

    by_item = _post(f03_api, "servicio próximos", exact=True)
    by_title = _post(f03_api, "factura próceres", exact=True)

    assert by_item.status_code == 200, by_item.text
    assert [item["document_id"] for item in by_item.json()["items"]] == [
        "doc-exact-item"
    ]
    matched = by_item.json()["items"][0]["receipt"]["matched_items"]
    assert [entry["description"] for entry in matched] == [
        "SERVICIO PRÓXIMOS MANTENIMIENTO"
    ]
    assert by_title.status_code == 200, by_title.text
    assert [item["document_id"] for item in by_title.json()["items"]] == [
        "doc-exact-title"
    ]
