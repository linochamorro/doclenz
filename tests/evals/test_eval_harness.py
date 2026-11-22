"""Pruebas del harness real de métricas contra el corpus sintético (CA-06)."""

from __future__ import annotations

import math

from app.modules.evals.harness import HarnessResult, render_text_image, run_harness
from corpus import (
    CORPUS,
    build_corpus,
    citation_expected_accuracy,
    corpus_fingerprint,
)


def _case(result: HarnessResult, case_id: str) -> dict[str, float]:
    for case in result.cases:
        if case.case_id == case_id:
            return dict(case.metrics)
    raise AssertionError(f"missing eval case: {case_id}")


def test_corpus_has_four_families_five_profiles_and_both_languages() -> None:
    assert len(CORPUS.documents) >= 8
    assert len(CORPUS.ocr_samples) >= 3
    assert len(CORPUS.extraction_samples) >= 5
    assert len(CORPUS.retrieval_samples) >= 4
    assert len(CORPUS.citation_samples) >= 2

    profiles = {item.profile_id for item in CORPUS.extraction_samples}
    assert profiles == {"invoice", "note", "receipt", "legal", "appointment"}
    ocr_text = " ".join(item.text for item in CORPUS.ocr_samples)
    assert "consultor" in ocr_text and "\u00f1" in ocr_text
    assert "Meeting" in ocr_text or "review" in ocr_text


def test_corpus_is_reproducible_and_synthetic() -> None:
    assert corpus_fingerprint(build_corpus()) == corpus_fingerprint(CORPUS)
    assert all(item.id.startswith(("inv-", "note-", "rec-", "legal-", "app-")) for item in CORPUS.documents)


def test_render_text_image_produces_png_bytes() -> None:
    image = render_text_image("Factura de Suiza Labs")

    assert image[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(image) > 100


def test_ocr_family_uses_the_real_local_engine() -> None:
    result = run_harness(build_corpus())

    assert result.ocr_engine_loaded is True
    assert result.ocr_used is True
    assert any(case.case_id.startswith("ocr:") for case in result.cases)


def test_ocr_cer_and_wer_are_in_unit_interval() -> None:
    result = run_harness(build_corpus())

    for case in result.cases:
        if case.case_id.startswith("ocr:"):
            assert 0.0 <= case.metrics["cer"] <= 1.0
            assert 0.0 <= case.metrics["wer"] <= 1.0
    assert 0.0 <= result.summary.ocr_cer <= 1.0
    assert 0.0 <= result.summary.ocr_wer <= 1.0


def test_extraction_reports_precision_recall_per_profile() -> None:
    result = run_harness(build_corpus())
    extraction_cases = [case for case in result.cases if case.case_id.startswith("extraction:")]

    assert {case.case_id.split(":", 1)[1].split("-")[0] for case in extraction_cases} >= {
        "inv",
        "note",
        "rec",
        "legal",
        "app",
    }
    for case in extraction_cases:
        for key in ("precision", "recall", "f1"):
            assert 0.0 <= case.metrics[key] <= 1.0
    assert 0.0 <= result.summary.extraction_accuracy <= 1.0


def test_retrieval_covers_lexical_date_and_semantic_queries() -> None:
    result = run_harness(build_corpus())
    retrieval_cases = [case for case in result.cases if case.case_id.startswith("retrieval:")]

    assert {case.detail for case in retrieval_cases} >= {
        "lexical",
        "date",
        "semantic",
    }
    for case in retrieval_cases:
        assert 0.0 <= case.metrics["recall_at_k"] <= 1.0
        assert 0.0 <= case.metrics["mrr"] <= 1.0
    assert 0.0 <= result.summary.recall_at_k <= 1.0
    assert 0.0 <= result.summary.mrr <= 1.0


def test_citation_accuracy_matches_corpus_ground_truth() -> None:
    result = run_harness(build_corpus())
    expected = citation_expected_accuracy()

    assert math.isclose(result.summary.citation_accuracy, expected, abs_tol=1e-9)
    for case in result.cases:
        if case.case_id.startswith("citation:"):
            assert 0.0 <= case.metrics["accuracy"] <= 1.0


def test_harness_summary_is_reproducible_across_runs() -> None:
    first = run_harness(build_corpus())
    second = run_harness(build_corpus())

    assert first.summary.as_dict() == second.summary.as_dict()
    assert {case.case_id: case.metrics for case in first.cases} == {
        case.case_id: case.metrics for case in second.cases
    }


def test_extraction_and_retrieval_metrics_are_not_trivially_perfect() -> None:
    """El corpus incluye casos con pérdida real, no solo aciertos."""

    result = run_harness(build_corpus())

    assert _case(result, "extraction:inv-en-01")["recall"] < 1.0
    assert _case(result, "extraction:legal-en-01")["recall"] < 1.0
    assert result.summary.citation_accuracy < 1.0
