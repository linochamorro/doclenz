"""Pruebas unitarias de las primitivas de métricas (CA-06)."""

from __future__ import annotations

from dataclasses import replace

from app.domain.citations import AuthoritativeChunk, build_citation
from app.domain.evals import (
    EvalCase,
    character_error_rate,
    citation_accuracy,
    mrr,
    normalize_ocr_text,
    precision_recall,
    recall_at_k,
    word_error_rate,
)


def test_character_error_rate_is_zero_for_identical_text() -> None:
    assert character_error_rate("Factura Suiza Labs", "Factura Suiza Labs") == 0.0


def test_character_error_rate_counts_edit_distance() -> None:
    rate = character_error_rate("abcd", "abxd")

    assert rate == 0.25


def test_word_error_rate_counts_substituted_words() -> None:
    rate = word_error_rate("el total es mil", "el total son mil")

    assert rate == 0.25


def test_word_error_rate_handles_empty_reference() -> None:
    assert word_error_rate("", "texto extra") == 1.0
    assert word_error_rate("", "") == 0.0


def test_normalize_ocr_text_collapses_case_and_whitespace() -> None:
    assert normalize_ocr_text("  Factura   DE Suiza\nLabs  ") == "factura de suiza labs"


def test_precision_recall_is_perfect_when_fields_match() -> None:
    fields = (("document_date", "2026-01-10"), ("total", "1234,50 EUR"))

    result = precision_recall(fields, fields)

    assert (result.precision, result.recall, result.f1) == (1.0, 1.0, 1.0)


def test_precision_recall_tracks_false_positives_and_false_negatives() -> None:
    predicted = (("date", "2026-01-10"), ("total", "999,00 EUR"))
    expected = (("date", "2026-01-10"), ("nif", "B-12345678"))

    result = precision_recall(predicted, expected)

    assert result.precision == 0.5
    assert result.recall == 0.5
    assert result.f1 == 0.5


def test_recall_at_k_only_counts_relevant_documents_in_top_k() -> None:
    ranked = ["a", "b", "c", "d", "e"]

    assert recall_at_k(ranked, ("b", "e"), 3) == 1 / 2
    assert recall_at_k(ranked, ("b", "e"), 5) == 1.0


def test_mrr_uses_the_first_relevant_rank() -> None:
    ranked = ["a", "b", "c", "d"]

    assert mrr(ranked, ("c", "d")) == 1 / 3
    assert mrr(ranked, ("z",)) == 0.0


def test_citation_accuracy_uses_the_domain_validator() -> None:
    real = AuthoritativeChunk(
        document_id="doc-a",
        document_title="Factura",
        page_number=1,
        chunk_index=0,
        char_start=0,
        char_end=19,
        content="Factura de Suiza Labs",
    )
    authoritative = {(real.document_id, 1, 0): real}
    valid = build_citation(real, 0.9)
    tampered = replace(valid, snippet="fragmento inventado")

    result = citation_accuracy([valid, tampered], authoritative)

    assert result == 0.5


def test_aggregate_metrics_averages_each_family() -> None:
    from app.domain.evals import EvalsMetrics, aggregate_metrics

    cases = [
        EvalCase("ocr:1", "ocr", {"cer": 0.0, "wer": 0.0}),
        EvalCase("ocr:2", "ocr", {"cer": 0.2, "wer": 0.4}),
        EvalCase("ex:1", "extraction", {"precision": 1.0, "recall": 0.5, "f1": 2 / 3}),
        EvalCase("ret:1", "retrieval", {"recall_at_k": 0.5, "mrr": 1.0}),
        EvalCase("cit:1", "citation", {"accuracy": 0.75}),
    ]

    summary = aggregate_metrics(cases)

    assert summary == EvalsMetrics(
        ocr_cer=0.1,
        ocr_wer=0.2,
        extraction_accuracy=2 / 3,
        recall_at_k=0.5,
        mrr=1.0,
        citation_accuracy=0.75,
    )
    assert set(summary.as_dict()) == {
        "ocr_cer",
        "ocr_wer",
        "extraction_accuracy",
        "recall_at_k",
        "mrr",
        "citation_accuracy",
    }
