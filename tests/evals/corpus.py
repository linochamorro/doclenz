"""Corpus sintético reproducible de Evals (cero datos privados reales).

Este módulo es el punto de acceso del corpus desde ``tests/evals/``. Los datos
canónicos se definen una sola vez en ``app.modules.evals.dataset`` para que la
API ``POST /api/v1/evals/runs`` ejecute exactamente el mismo conjunto que
verifican las pruebas. Aquí se exponen el corpus, su huella determinista y el
*ground truth* de las cuatro familias de métricas.

Todo el contenido es inventado: facturas, notas, recibos, contratos y citas en
ES (con tildes y ``ñ``) y EN, con identificadores sintéticos prefijados.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping

from app.modules.evals.dataset import (
    CitationSample,
    ExtractionSample,
    OcrSample,
    RetrievalSample,
    SyntheticDataset,
    build_default_dataset,
)

CORPUS: SyntheticDataset = build_default_dataset()


def build_corpus() -> SyntheticDataset:
    """Devuelve una copia fresca e idéntica del corpus sintético."""

    return build_default_dataset()


def corpus_fingerprint(dataset: SyntheticDataset | None = None) -> str:
    """Huella SHA-256 estable del corpus; detecta derivas entre corridas."""

    active = dataset or CORPUS
    payload = {
        "name": active.name,
        "documents": [
            {
                "id": item.id,
                "profile_id": item.profile_id,
                "title": item.title,
                "document_date": item.document_date,
                "chunks": item.chunks,
            }
            for item in active.documents
        ],
        "ocr": [item.text for item in active.ocr_samples],
        "extraction": [
            [item.case_id, item.profile_id, item.text, item.expected_fields]
            for item in active.extraction_samples
        ],
        "receipts": [
            [
                item.case_id,
                item.text,
                item.expected_outcome,
                item.expected_fields,
                item.expected_items,
            ]
            for item in active.receipt_samples
        ],
        "retrieval": [
            [
                item.case_id,
                item.query,
                item.query_type,
                item.mode,
                item.phrase,
                item.date_eq,
                item.date_from,
                item.date_to,
                item.relevant_document_ids,
            ]
            for item in active.retrieval_samples
        ],
        "citation": [
            [
                item.case_id,
                [(c.document_id, c.page_number, c.chunk_index, c.tamper) for c in item.candidates],
            ]
            for item in active.citation_samples
        ],
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def ocr_ground_truth(dataset: SyntheticDataset | None = None) -> tuple[str, ...]:
    """Textos canónicos renderizados a imagen para la métrica OCR."""

    active = dataset or CORPUS
    return tuple(item.text for item in active.ocr_samples)


def extraction_ground_truth(
    dataset: SyntheticDataset | None = None,
) -> Mapping[str, tuple[tuple[str, str], ...]]:
    """Campos esperados por caso de extracción, agrupados por perfil."""

    active = dataset or CORPUS
    return {item.case_id: item.expected_fields for item in active.extraction_samples}


def retrieval_ground_truth(
    dataset: SyntheticDataset | None = None,
) -> Mapping[str, tuple[str, ...]]:
    """Documentos relevantes por consulta de recuperación."""

    active = dataset or CORPUS
    return {item.case_id: item.relevant_document_ids for item in active.retrieval_samples}


def citation_expected_accuracy(
    dataset: SyntheticDataset | None = None,
) -> float:
    """Exactitud esperada de grounding: candidatos sin manipulación / total."""

    active = dataset or CORPUS
    values: list[float] = []
    for sample in active.citation_samples:
        grounded = sum(1 for candidate in sample.candidates if candidate.tamper == "none")
        values.append(grounded / len(sample.candidates))
    return sum(values) / len(values)


__all__ = [
    "CORPUS",
    "build_corpus",
    "citation_expected_accuracy",
    "corpus_fingerprint",
    "extraction_ground_truth",
    "ocr_ground_truth",
    "retrieval_ground_truth",
    "CitationSample",
    "ExtractionSample",
    "OcrSample",
    "RetrievalSample",
    "SyntheticDataset",
]
