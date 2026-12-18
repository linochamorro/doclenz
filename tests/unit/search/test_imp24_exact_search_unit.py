"""IMP24-T01 (CA-02): búsqueda exacta sensible a tildes sobre campos estructurados."""

from __future__ import annotations

import shutil
from collections.abc import Iterator, Sequence
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import (
    Base,
    Document,
    DocumentChunk,
    DocumentProfile,
    Receipt,
    ReceiptItem,
    SystemSettings,
    User,
)
from app.domain.search import SearchFilters, SearchQuery
from app.modules.search.service import (
    exact_match_needle,
    receipt_matches_needle,
    run_search,
)
from sqlalchemy.orm import Session

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _create_fts5(engine: object) -> None:
    from sqlalchemy.engine import Engine

    assert isinstance(engine, Engine)
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE VIRTUAL TABLE document_chunks_fts USING "
            "fts5(document_chunk_id UNINDEXED, content)"
        )
        connection.exec_driver_sql(
            "CREATE TRIGGER document_chunks_fts_insert AFTER INSERT ON document_chunks "
            "BEGIN INSERT INTO document_chunks_fts(document_chunk_id, content) "
            "VALUES (new.id, new.content); END"
        )
        connection.exec_driver_sql(
            "CREATE TRIGGER document_chunks_fts_update AFTER UPDATE OF content "
            "ON document_chunks BEGIN DELETE FROM document_chunks_fts "
            "WHERE document_chunk_id=old.id; INSERT INTO document_chunks_fts "
            "(document_chunk_id, content) VALUES (new.id, new.content); END"
        )
        connection.exec_driver_sql(
            "CREATE TRIGGER document_chunks_fts_delete AFTER DELETE ON document_chunks "
            "BEGIN DELETE FROM document_chunks_fts WHERE document_chunk_id=old.id; END"
        )


def _seed_reference_rows(session: Session) -> None:
    session.add_all(
        [
            DocumentProfile(
                id="factura",
                slug="factura",
                name_es="Factura",
                name_en="Invoice",
                is_system_default=True,
            ),
            DocumentProfile(
                id="boleta",
                slug="boleta",
                name_es="Boleta",
                name_en="Receipt",
                is_system_default=True,
            ),
            User(
                id="admin-test",
                username="admin-test",
                display_name="Admin Test",
                password_hash="not-used-by-request",
                role="admin",
                is_active=True,
                session_version=0,
            ),
            SystemSettings(
                id="default",
                storage_path="data/documents",
                quota_bytes=2048 * 1024**2,
                llm_enabled=False,
                llm_provider="disabled",
                semantic_enabled=True,
            ),
        ]
    )
    session.flush()


@pytest.fixture
def session() -> Iterator[Session]:
    root = PROJECT_ROOT / "tests" / ".tmp" / f"imp24-unit-{uuid4().hex}"
    root.mkdir(parents=True)
    engine = make_engine(f"sqlite:///{(root / 'unit.sqlite3').as_posix()}")
    try:
        Base.metadata.create_all(engine)
        _create_fts5(engine)
        sessions = make_session_factory(engine)
        with sessions.begin() as setup:
            _seed_reference_rows(setup)
        with sessions() as active:
            yield active
    finally:
        engine.dispose(close=True)
        shutil.rmtree(root, ignore_errors=True)
        try:
            (PROJECT_ROOT / "tests" / ".tmp").rmdir()
        except OSError:
            pass
    assert not root.exists()


def _seed_receipt(
    session: Session,
    document_id: str,
    *,
    profile_id: str = "factura",
    receipt_type: str = "factura",
    title: str = "Comprobante sintetico",
    issuer_name: str | None = "EMISOR GENERICO",
    issue_date: date | None = date(2026, 1, 10),
    document_date: date | None = None,
    total_amount: Decimal | None = Decimal("10.00"),
    created_at: datetime | None = None,
    review_status: str = "confirmed",
    fields: dict[str, Any] | None = None,
    items: Sequence[str] = (),
    chunks: Sequence[tuple[int, int, str]] = ((1, 0, "contenido sintetico"),),
) -> tuple[Document, Receipt]:
    document = Document(
        id=document_id,
        profile_id=profile_id,
        uploaded_by="admin-test",
        title=title,
        original_filename=f"{document_id}.txt",
        mime_type="text/plain",
        detected_format="txt",
        size_bytes=1,
        sha256="s" * 64,
        storage_rel_path=f"documents/{document_id}.txt",
        document_date=document_date,
        ocr_status="ready",
        page_count=1,
        review_status=review_status,
        **({"created_at": created_at} if created_at is not None else {}),
    )
    session.add(document)
    session.flush()
    receipt = Receipt(
        id=f"receipt-{document_id}",
        document_id=document_id,
        receipt_type=receipt_type,
        issue_date=issue_date,
        total_amount=total_amount,
        issuer_name=issuer_name,
        **(fields or {}),
    )
    session.add(receipt)
    session.flush()
    for page_number, chunk_index, content in chunks:
        session.add(
            DocumentChunk(
                id=f"{document_id}-chunk-{page_number}-{chunk_index}",
                document_id=document_id,
                page_number=page_number,
                chunk_index=chunk_index,
                content=content,
                char_start=0,
                char_end=len(content),
            )
        )
    for line_number, description in enumerate(items, start=1):
        session.add(
            ReceiptItem(
                id=f"{document_id}-item-{line_number}",
                receipt_id=receipt.id,
                line_number=line_number,
                description=description,
            )
        )
    session.flush()
    return document, receipt


class _ExplodingEmbeddingAdapter:
    """Adaptador espía: cualquier llamada a embeddings hace fallar la prueba."""

    def __init__(self) -> None:
        self.calls = 0

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls += 1
        raise AssertionError(f"exact search must not call embeddings: {texts!r}")

    def available(self) -> bool:
        return True

    @property
    def dimension(self) -> int:
        return 384


def _query(
    query: str,
    *,
    mode: str = "hybrid",
    page: int = 1,
    page_size: int = 20,
    **filters: Any,
) -> SearchQuery:
    return SearchQuery(
        query=query,
        mode=mode,  # type: ignore[arg-type]
        filters=SearchFilters(review_status="confirmed", **filters),
        page=page,
        page_size=page_size,
    )


def test_exact_match_needle_preserves_accents_and_casefolds() -> None:
    assert exact_match_needle("  BOTICA PRÓCERES FARMA ") == "botica próceres farma"
    assert exact_match_needle("PRÓCERES") == exact_match_needle("próceres")
    assert exact_match_needle("próximos") == exact_match_needle("PRÓXIMOS")
    assert exact_match_needle("PRÓCERES") != exact_match_needle("PROCERES")


def test_receipt_matches_needle_checks_every_structured_field_with_accents() -> None:
    accented = "BOTICA PRÓCERES FARMA"
    allowed_needle = "botica próceres farma"
    rejected_needle = "botica proceres farma"
    fields = (
        "issuer_name",
        "issuer_ruc",
        "issuer_address",
        "customer_name",
        "customer_doc_number",
        "customer_address",
        "series",
        "correlative",
    )
    for field_name in fields:
        receipt = Receipt(id=f"r-{field_name}", document_id="d", receipt_type="factura")
        setattr(receipt, field_name, accented)
        assert receipt_matches_needle(receipt, "Titulo neutro", allowed_needle), field_name
        assert not receipt_matches_needle(receipt, "Titulo neutro", rejected_needle), field_name

    title_receipt = Receipt(id="r-title", document_id="d", receipt_type="factura")
    assert receipt_matches_needle(title_receipt, accented, allowed_needle)
    assert not receipt_matches_needle(title_receipt, accented, rejected_needle)

    item_receipt = Receipt(id="r-item", document_id="d", receipt_type="factura")
    item_receipt.items = [
        ReceiptItem(id="i1", receipt_id="r-item", line_number=1, description=accented)
    ]
    assert receipt_matches_needle(item_receipt, "Titulo neutro", allowed_needle)
    assert not receipt_matches_needle(item_receipt, "Titulo neutro", rejected_needle)


def test_receipt_matches_needle_excludes_unaccented_variants_and_ignores_none() -> None:
    unaccented = Receipt(id="r1", document_id="d", receipt_type="factura")
    unaccented.issuer_name = "BOTICA PROCERES FARMA"
    unaccented.customer_name = None
    assert not receipt_matches_needle(
        unaccented, "Comprobante", exact_match_needle("BOTICA PRÓCERES FARMA")
    )

    accented_lower = Receipt(id="r2", document_id="d", receipt_type="factura")
    accented_lower.issuer_name = "Botica Próceres Farma"
    assert receipt_matches_needle(
        accented_lower, "Comprobante", exact_match_needle("BOTICA PRÓCERES FARMA")
    )

    upcoming = Receipt(id="r3", document_id="d", receipt_type="factura")
    upcoming.customer_name = "BOTICA PRÓXIMOS EVENTOS"
    assert receipt_matches_needle(
        upcoming, "Comprobante", exact_match_needle("botica próximos")
    )
    assert not receipt_matches_needle(
        upcoming, "Comprobante", exact_match_needle("BOTICA PROXIMOS")
    )

    empty = Receipt(id="r4", document_id="d", receipt_type="factura")
    assert not receipt_matches_needle(
        empty, "Comprobante", exact_match_needle("PRÓCERES")
    )


@pytest.mark.parametrize("mode", ["hybrid", "semantic", "lexical"])
def test_exact_search_returns_only_accented_receipt_and_skips_embeddings(
    session: Session, mode: str
) -> None:
    _seed_receipt(
        session,
        "doc-accented",
        issuer_name="BOTICA PRÓCERES FARMA",
        chunks=((2, 1, "OCR sintetico con tilde"),),
    )
    _seed_receipt(
        session,
        "doc-plain",
        issuer_name="BOTICA PROCERES FARMA",
        chunks=((1, 0, "OCR sintetico sin tilde"),),
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    page = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA PRÓCERES FARMA", mode=mode),
        exact=True,
    )

    assert adapter.calls == 0
    assert page.total == 1
    assert [hit.document_id for hit in page.items] == ["doc-accented"]
    hit = page.items[0]
    assert (hit.page_number, hit.chunk_index) == (2, 1)
    assert hit.snippet == "OCR sintetico con tilde"
    assert hit.score == 1.0


def test_exact_search_matches_receipt_item_description_and_title(session: Session) -> None:
    _seed_receipt(
        session,
        "doc-item",
        issuer_name="EMISOR GENERICO",
        title="Comprobante neutro",
        items=("SERVICIO PRÓXIMOS MANTENIMIENTO",),
    )
    _seed_receipt(
        session,
        "doc-title",
        issuer_name="EMISOR GENERICO",
        title="FACTURA PRÓCERES ESPECIAL",
    )
    _seed_receipt(
        session,
        "doc-neighbor",
        issuer_name="OTRA EMPRESA",
        title="Comprobante neutro",
        items=("SERVICIO PROXIMOS MANTENIMIENTO",),
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    by_item = run_search(
        session=session,
        adapter=adapter,
        query=_query("servicio próximos"),
        exact=True,
    )
    by_title = run_search(
        session=session,
        adapter=adapter,
        query=_query("factura próceres"),
        exact=True,
    )

    assert [hit.document_id for hit in by_item.items] == ["doc-item"]
    assert [hit.document_id for hit in by_title.items] == ["doc-title"]
    assert adapter.calls == 0


def test_exact_search_phrase_is_literal_and_accent_sensitive(session: Session) -> None:
    _seed_receipt(session, "doc-accented", issuer_name="BOTICA PRÓCERES FARMA")
    _seed_receipt(session, "doc-plain", issuer_name="BOTICA PROCERES FARMA")
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    accented = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA", phrase="PRÓCERES"),
        exact=True,
    )
    plain = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA", phrase="PROCERES"),
        exact=True,
    )

    assert [hit.document_id for hit in accented.items] == ["doc-accented"]
    assert [hit.document_id for hit in plain.items] == ["doc-plain"]
    assert adapter.calls == 0


def test_exact_search_combines_all_structured_filters_and_confirmed_scope(
    session: Session,
) -> None:
    _seed_receipt(
        session,
        "doc-target",
        profile_id="factura",
        receipt_type="factura",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=date(2026, 6, 15),
        total_amount=Decimal("55.50"),
    )
    _seed_receipt(
        session,
        "doc-wrong-type",
        profile_id="boleta",
        receipt_type="boleta",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=date(2026, 6, 15),
        total_amount=Decimal("55.50"),
    )
    _seed_receipt(
        session,
        "doc-wrong-date",
        issue_date=date(2026, 7, 1),
        issuer_name="BOTICA PRÓCERES FARMA",
        total_amount=Decimal("55.50"),
    )
    _seed_receipt(
        session,
        "doc-wrong-amount",
        issue_date=date(2026, 6, 15),
        issuer_name="BOTICA PRÓCERES FARMA",
        total_amount=Decimal("90.00"),
    )
    _seed_receipt(
        session,
        "doc-draft",
        issue_date=date(2026, 6, 15),
        total_amount=Decimal("55.50"),
        issuer_name="BOTICA PRÓCERES FARMA",
        review_status="draft",
    )
    _seed_receipt(
        session,
        "doc-document-date-fallback",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=None,
        document_date=date(2026, 6, 15),
        total_amount=Decimal("55.50"),
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    page = run_search(
        session=session,
        adapter=adapter,
        query=_query(
            "botica próceres",
            profile_id="factura",
            date_from=date(2026, 6, 1),
            date_to=date(2026, 6, 30),
            amount_min=Decimal("50.00"),
            amount_max=Decimal("60.00"),
        ),
        exact=True,
    )

    assert adapter.calls == 0
    assert page.total == 2
    assert {hit.document_id for hit in page.items} == {
        "doc-target",
        "doc-document-date-fallback",
    }


def test_exact_search_orders_deterministically_and_paginates(session: Session) -> None:
    same_created = datetime(2026, 1, 2, 12, 0, tzinfo=UTC)
    _seed_receipt(
        session,
        "doc-old",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=date(2026, 1, 10),
        created_at=same_created,
    )
    _seed_receipt(
        session,
        "doc-null-2",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=None,
        created_at=same_created,
    )
    _seed_receipt(
        session,
        "doc-null-1",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=None,
        created_at=same_created,
    )
    _seed_receipt(
        session,
        "doc-recent-b",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=date(2026, 3, 1),
        created_at=same_created,
    )
    _seed_receipt(
        session,
        "doc-recent-a",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=date(2026, 3, 1),
        created_at=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    ordered = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA PRÓCERES FARMA", page_size=1000),
        exact=True,
    )
    assert ordered.total == 5
    assert [hit.document_id for hit in ordered.items] == [
        "doc-recent-b",
        "doc-recent-a",
        "doc-old",
        "doc-null-2",
        "doc-null-1",
    ]

    first = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA PRÓCERES FARMA", page=1, page_size=2),
        exact=True,
    )
    second = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA PRÓCERES FARMA", page=2, page_size=2),
        exact=True,
    )
    last = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA PRÓCERES FARMA", page=3, page_size=2),
        exact=True,
    )
    assert (first.total, first.page, first.page_size) == (5, 1, 2)
    assert [hit.document_id for hit in first.items] == ["doc-recent-b", "doc-recent-a"]
    assert (second.total, second.page, second.page_size) == (5, 2, 2)
    assert [hit.document_id for hit in second.items] == ["doc-old", "doc-null-2"]
    assert [hit.document_id for hit in last.items] == ["doc-null-1"]
    assert adapter.calls == 0


def test_exact_search_skips_receipt_without_real_chunks(session: Session) -> None:
    _seed_receipt(
        session,
        "doc-with-chunk",
        issuer_name="BOTICA PRÓCERES FARMA",
        chunks=((1, 0, "chunk real"),),
    )
    _seed_receipt(
        session,
        "doc-without-chunk",
        issuer_name="BOTICA PRÓCERES FARMA",
        chunks=(),
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    page = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA PRÓCERES FARMA"),
        exact=True,
    )

    assert adapter.calls == 0
    assert page.total == 1
    assert [hit.document_id for hit in page.items] == ["doc-with-chunk"]


def test_exact_search_with_blank_query_keeps_filter_only_behavior(session: Session) -> None:
    _seed_receipt(
        session,
        "doc-filtered",
        issuer_name="EMISOR UNO",
        issue_date=date(2026, 4, 5),
        total_amount=Decimal("42.00"),
    )
    _seed_receipt(
        session,
        "doc-other-date",
        issuer_name="EMISOR DOS",
        issue_date=date(2026, 5, 5),
        total_amount=Decimal("42.00"),
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    filtered = run_search(
        session=session,
        adapter=adapter,
        query=_query(
            "   ",
            date_eq=date(2026, 4, 5),
            amount_min=Decimal("40"),
            amount_max=Decimal("45"),
        ),
        exact=True,
    )
    unfiltered = run_search(
        session=session,
        adapter=adapter,
        query=_query("   "),
        exact=True,
    )
    empty_literal = run_search(
        session=session,
        adapter=adapter,
        query=_query(""),
        exact=True,
    )

    assert [hit.document_id for hit in filtered.items] == ["doc-filtered"]
    assert unfiltered.total == 0
    assert empty_literal.total == 0
    assert adapter.calls == 0


def test_openapi_search_exposes_exact_boolean_query_parameter() -> None:
    from app.main import app

    schema = app.openapi()
    operation = schema["paths"]["/api/v1/search"]["post"]
    parameters = {param["name"]: param for param in operation.get("parameters", [])}
    assert "exact" in parameters
    exact = parameters["exact"]
    assert exact["in"] == "query"
    assert exact["required"] is False
    assert exact["schema"]["type"] == "boolean"
    assert exact["schema"]["default"] is False
    assert operation["operationId"] == "search_api_v1_search_post"
    search_request = schema["components"]["schemas"]["SearchRequest"]
    assert "exact" not in search_request.get("properties", {})


def test_exact_false_keeps_lexical_fts_behavior(session: Session) -> None:
    _seed_receipt(
        session,
        "doc-ocr-only",
        issuer_name="EMISOR SIN TEXTO",
        chunks=((1, 0, "La factura de Suiza Labs corresponde a enero."),),
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    legacy = run_search(
        session=session,
        adapter=adapter,
        query=_query("Suiza", mode="lexical"),
        exact=False,
    )
    exact = run_search(
        session=session,
        adapter=adapter,
        query=_query("Suiza", mode="lexical"),
        exact=True,
    )

    assert legacy.total == 1
    assert [hit.document_id for hit in legacy.items] == ["doc-ocr-only"]
    assert exact.total == 0
    assert adapter.calls == 0
