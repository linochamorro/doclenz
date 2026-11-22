"""Primitivas puras de métricas de Evals (OCR, extracción, recuperación y citas).

Sin FastAPI, SQLAlchemy ni adaptadores: todas las funciones trabajan sobre
valores ya calculados. Las cuatro familias se reducen a un ``EvalsMetrics``
agregado con el mismo nombre de campos que el DTO ``EvalsMetrics`` de
``v1-planned-types.ts``.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from app.domain.citations import AuthoritativeChunk, GroundedCitation, validate_grounding

EvalFamily = Literal["ocr", "extraction", "retrieval", "citation"]
FieldPair = tuple[str, str]

_WORD_TOKEN = re.compile(r"\w+", re.UNICODE)


@dataclass(frozen=True)
class ExtractionMetrics:
    """Precisión, recall y F1 de los campos extraídos de un documento."""

    precision: float
    recall: float
    f1: float


@dataclass(frozen=True)
class EvalsMetrics:
    """Resumen de seis métricas, 1:1 con el DTO ``EvalsMetrics`` planificado."""

    ocr_cer: float = 0.0
    ocr_wer: float = 0.0
    extraction_accuracy: float = 0.0
    recall_at_k: float = 0.0
    mrr: float = 0.0
    citation_accuracy: float = 0.0

    def as_dict(self) -> dict[str, float]:
        """Serialización estable para ``eval_runs.metrics_json``."""

        return {
            "ocr_cer": self.ocr_cer,
            "ocr_wer": self.ocr_wer,
            "extraction_accuracy": self.extraction_accuracy,
            "recall_at_k": self.recall_at_k,
            "mrr": self.mrr,
            "citation_accuracy": self.citation_accuracy,
        }


@dataclass(frozen=True)
class EvalCase:
    """Resultado de un caso: familia, métricas numéricas y etiqueta descriptiva."""

    case_id: str
    family: EvalFamily
    metrics: Mapping[str, float]
    detail: str = ""


def levenshtein(left: Sequence[str], right: Sequence[str]) -> int:
    """Distancia de edición mínima entre dos secuencias de símbolos."""

    previous = list(range(len(right) + 1))
    for left_index, left_item in enumerate(left, start=1):
        current = [left_index]
        for right_index, right_item in enumerate(right, start=1):
            substitution = previous[right_index - 1] + (0 if left_item == right_item else 1)
            current.append(
                min(
                    current[right_index - 1] + 1,
                    previous[right_index] + 1,
                    substitution,
                )
            )
        previous = current
    return previous[-1]


def character_error_rate(reference: str, hypothesis: str) -> float:
    """CER: ediciones por carácter, normalizado a ``[0, 1]`` o mayor."""

    if not reference:
        return 0.0 if not hypothesis else 1.0
    return levenshtein(tuple(reference), tuple(hypothesis)) / len(reference)


def word_error_rate(reference: str, hypothesis: str) -> float:
    """WER: ediciones por palabra sobre tokens ``\\w+`` en minúsculas."""

    reference_tokens = _WORD_TOKEN.findall(reference.casefold())
    hypothesis_tokens = _WORD_TOKEN.findall(hypothesis.casefold())
    if not reference_tokens:
        return 0.0 if not hypothesis_tokens else 1.0
    return levenshtein(tuple(reference_tokens), tuple(hypothesis_tokens)) / len(reference_tokens)


def normalize_ocr_text(text: str) -> str:
    """Normaliza hipótesis y referencia antes del CER/WER sin ocultar acentos."""

    return " ".join(text.casefold().split())


def _normalize_field(field: FieldPair) -> FieldPair:
    name = " ".join(field[0].casefold().split())
    value = " ".join(field[1].strip().replace(".", "").casefold().split())
    return name, value


def precision_recall(
    predicted: Sequence[FieldPair], expected: Sequence[FieldPair]
) -> ExtractionMetrics:
    """Precisión, recall y F1 comparando pares ``(campo, valor)`` normalizados."""

    predicted_set = {_normalize_field(item) for item in predicted}
    expected_set = {_normalize_field(item) for item in expected}
    true_positive = len(predicted_set & expected_set)
    precision = (
        true_positive / len(predicted_set)
        if predicted_set
        else (1.0 if not expected_set else 0.0)
    )
    recall = true_positive / len(expected_set) if expected_set else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return ExtractionMetrics(precision=precision, recall=recall, f1=f1)


def recall_at_k(ranked: Sequence[str], relevant: Sequence[str], k: int) -> float:
    """Fracción de documentos relevantes presente en los primeros ``k`` resultados."""

    if k < 1 or not relevant:
        return 0.0
    wanted = set(relevant)
    found = wanted.intersection(ranked[:k])
    return len(found) / len(wanted)


def mrr(ranked: Sequence[str], relevant: Sequence[str]) -> float:
    """Reciprocal rank del primer documento relevante (0 si no aparece)."""

    wanted = set(relevant)
    for rank, document_id in enumerate(ranked, start=1):
        if document_id in wanted:
            return 1.0 / rank
    return 0.0


def citation_accuracy(
    candidates: Sequence[GroundedCitation],
    authoritative: dict[tuple[str, int, int], AuthoritativeChunk],
) -> float:
    """Porcentaje de citas que resuelven a documento, página y subcadena reales."""

    if not candidates:
        return 0.0
    grounded = sum(validate_grounding(item, authoritative).valid for item in candidates)
    return grounded / len(candidates)


def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def aggregate_metrics(cases: Sequence[EvalCase]) -> EvalsMetrics:
    """Reduce todos los casos por familia al resumen persistible."""

    by_family: dict[EvalFamily, list[EvalCase]] = {
        "ocr": [],
        "extraction": [],
        "retrieval": [],
        "citation": [],
    }
    for case in cases:
        by_family[case.family].append(case)

    ocr = by_family["ocr"]
    extraction = by_family["extraction"]
    retrieval = by_family["retrieval"]
    citation = by_family["citation"]

    return EvalsMetrics(
        ocr_cer=_mean([case.metrics.get("cer", 0.0) for case in ocr]),
        ocr_wer=_mean([case.metrics.get("wer", 0.0) for case in ocr]),
        extraction_accuracy=_mean([case.metrics.get("f1", 0.0) for case in extraction]),
        recall_at_k=_mean([case.metrics.get("recall_at_k", 0.0) for case in retrieval]),
        mrr=_mean([case.metrics.get("mrr", 0.0) for case in retrieval]),
        citation_accuracy=_mean([case.metrics.get("accuracy", 0.0) for case in citation]),
    )


__all__ = [
    "EvalCase",
    "EvalFamily",
    "EvalsMetrics",
    "ExtractionMetrics",
    "FieldPair",
    "aggregate_metrics",
    "character_error_rate",
    "citation_accuracy",
    "levenshtein",
    "mrr",
    "normalize_ocr_text",
    "precision_recall",
    "recall_at_k",
    "word_error_rate",
]
