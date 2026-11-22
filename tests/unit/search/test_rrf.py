"""Pruebas unitarias puras de la fusión RRF determinista (CA-02)."""

from __future__ import annotations

from collections.abc import Sequence

import pytest
from app.domain.search import EnrichedSearchHit, MatchType, reciprocal_rank_fusion


def hit(
    document_id: str,
    page: int = 1,
    chunk: int = 0,
    *,
    match: MatchType = "lexical",
    score: float = 0.0,
) -> EnrichedSearchHit:
    return EnrichedSearchHit(
        document_id=document_id,
        page_number=page,
        chunk_index=chunk,
        snippet=f"fragmento-{document_id}-{page}-{chunk}",
        score=score,
        document_title=f"Titulo {document_id}",
        match_type=match,
        char_start=0,
        char_end=10,
    )


def test_rrf_single_ranking_uses_k60_and_preserves_order() -> None:
    fused = reciprocal_rank_fusion([[hit("a"), hit("b")]])

    assert [item.document_id for item in fused] == ["a", "b"]
    assert fused[0].score == pytest.approx(1 / 61)
    assert fused[1].score == pytest.approx(1 / 62)


def test_rrf_adds_scores_across_channels() -> None:
    fused = reciprocal_rank_fusion([[hit("a"), hit("b")], [hit("a", match="semantic")]])
    first = next(item for item in fused if item.document_id == "a")

    assert first.score == pytest.approx(1 / 61 + 1 / 61)


def test_rrf_tie_break_is_stable_by_document_id() -> None:
    fused = reciprocal_rank_fusion(
        [[hit("b"), hit("a")], [hit("a", match="semantic"), hit("b", match="semantic")]]
    )

    assert [item.document_id for item in fused] == ["a", "b"]


def test_rrf_tie_break_uses_page_then_chunk_index() -> None:
    by_page = reciprocal_rank_fusion(
        [[hit("a", 2, 0), hit("a", 1, 1)], [hit("a", 1, 1), hit("a", 2, 0)]]
    )
    by_chunk = reciprocal_rank_fusion(
        [[hit("a", 1, 1), hit("a", 1, 0)], [hit("a", 1, 0), hit("a", 1, 1)]]
    )

    assert [(item.page_number, item.chunk_index) for item in by_page] == [(1, 1), (2, 0)]
    assert [(item.page_number, item.chunk_index) for item in by_chunk] == [(1, 0), (1, 1)]


def test_rrf_counts_a_repeated_key_only_once_per_ranking() -> None:
    fused = reciprocal_rank_fusion([[hit("a"), hit("a"), hit("b")]])

    assert len(fused) == 2
    assert fused[0].document_id == "a"
    assert fused[0].score == pytest.approx(1 / 61)


def test_rrf_marks_cross_channel_hit_as_hybrid() -> None:
    fused = reciprocal_rank_fusion(
        [
            [hit("a", match="lexical")],
            [hit("a", match="semantic"), hit("b", match="semantic")],
        ]
    )
    by_id = {item.document_id: item for item in fused}

    assert by_id["a"].match_type == "hybrid"
    assert by_id["b"].match_type == "semantic"


def test_rrf_with_no_rankings_returns_empty_result() -> None:
    assert reciprocal_rank_fusion([]) == []
    assert reciprocal_rank_fusion([[]]) == []


def test_rrf_rejects_nonpositive_k() -> None:
    rankings: Sequence[Sequence[EnrichedSearchHit]] = [[hit("a")]]
    with pytest.raises(ValueError, match="k"):
        reciprocal_rank_fusion(rankings, k=0)
