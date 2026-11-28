"""Harness real de Evals: OCR local, extracción, recuperación y grounding.

Ejecuta el corpus sintético contra un SQLite en memoria (sin ficheros, sin
``%TEMP%`` y sin red), reutilizando ``app.domain.search``, ``run_search`` y el
validador de ``app.domain.citations``. Solo calcula métricas; la persistencia
en ``eval_runs`` corresponde a ``app.modules.evals.service``.
"""

from __future__ import annotations

import hashlib
import io
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import date

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import (
    Base,
    Document,
    DocumentChunk,
    DocumentProfile,
    Receipt,
    SystemSettings,
    User,
)
from app.adapters.ocr.local_ocr import LocalOcrAdapter
from app.domain.citations import (
    AuthoritativeChunk,
    GroundedCitation,
    build_citation,
)
from app.domain.evals import (
    EvalCase,
    EvalsMetrics,
    FieldPair,
    aggregate_metrics,
    character_error_rate,
    citation_accuracy,
    mrr,
    normalize_ocr_text,
    precision_recall,
    recall_at_k,
    word_error_rate,
)
from app.domain.receipts import ReceiptData, ReceiptRejection, classify_receipt
from app.domain.search import SearchPage, SearchQuery
from app.modules.evals.dataset import CitationCandidateSpec, SyntheticDataset
from app.modules.search.service import build_filters, run_search
from app.ports import OcrPage

_FONT_CANDIDATES = (
    "arial.ttf",
    "segoeui.ttf",
    "calibri.ttf",
    "DejaVuSans.ttf",
    "LiberationSans-Regular.ttf",
    "NotoSans-Regular.ttf",
)
_IMAGE_SIZE = (1200, 120)
_FONT_SIZE = 42
_RECALL_K = 3
_SYNTHETIC_USER = "eval-harness-user"


class HarnessError(RuntimeError):
    """Error de ejecución del harness de Evals."""


@dataclass(frozen=True)
class HarnessResult:
    """Casos calculados, resumen agregado y prueba de uso del OCR real."""

    cases: tuple[EvalCase, ...]
    summary: EvalsMetrics
    ocr_engine_loaded: bool
    ocr_used: bool


class SyntheticEmbeddingAdapter:
    """Embeddings deterministas de 384 dimensiones para la familia semántica."""

    def __init__(self, dimensions: int = 384) -> None:
        self.dimensions = dimensions

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            vector = np.zeros(self.dimensions, dtype=np.float32)
            for token in re.findall(r"\w+", text.casefold()):
                slot = int(hashlib.sha256(token.encode("utf-8")).hexdigest()[:8], 16)
                vector[slot % self.dimensions] += 1.0
            norm = float(np.linalg.norm(vector))
            if norm:
                vector /= norm
            vectors.append([float(value) for value in vector])
        return vectors

    def available(self) -> bool:
        return True

    @property
    def dimension(self) -> int:
        return self.dimensions


def _load_font() -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(candidate, _FONT_SIZE)
        except OSError:
            continue
    return ImageFont.load_default(size=_FONT_SIZE)


def render_text_image(text: str) -> bytes:
    """Renderiza texto sintético sobre fondo blanco y devuelve un PNG en memoria."""

    image = Image.new("RGB", _IMAGE_SIZE, "white")
    ImageDraw.Draw(image).text((12, 24), text, font=_load_font(), fill="black")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _field(group: int) -> Callable[[re.Match[str]], str]:
    def extract(match: re.Match[str]) -> str:
        return match.group(group)

    return extract


_FIELD_PATTERNS: tuple[tuple[str, re.Pattern[str], Callable[[re.Match[str]], str]], ...] = (
    ("document_date", re.compile(r"\b(\d{4}-\d{2}-\d{2})\b"), _field(1)),
    (
        "total",
        re.compile(r"(?:Total|Importe)\s*:\s*([\d.,]+)\s*(EUR|USD)\b", re.IGNORECASE),
        lambda match: f"{match.group(1)} {match.group(2).upper()}",
    ),
    ("nif", re.compile(r"\b([A-Z]-\d{8})\b"), _field(1)),
    ("topic", re.compile(r"\bProyecto\s+([A-Za-zÀ-ÿ]+)\b"), _field(1)),
    (
        "counterparty",
        re.compile(r"\bcon\s+([A-Z][\wÀ-ÿ]*(?:\s+[A-Z][\wÀ-ÿ]*)?)\b"),
        _field(1),
    ),
    ("doctor", re.compile(r"\b(?:doctor|Dr\.?)\s+([A-Z][\wÀ-ÿ]+)\b"), _field(1)),
    ("time", re.compile(r"\b(\d{2}:\d{2})\b"), _field(1)),
)


def extract_fields(text: str) -> tuple[FieldPair, ...]:
    """Extracción determinista basada en patrones, sin LLM ni red."""

    result: list[FieldPair] = []
    for name, pattern, transform in _FIELD_PATTERNS:
        match = pattern.search(text)
        if match is not None:
            result.append((name, transform(match)))
    return tuple(result)


def _create_fts5(engine: Engine) -> None:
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


def seed_dataset(session: Session, dataset: SyntheticDataset) -> None:
    """Siembra el dataset en una BD aislada con chunks, FTS5 y vectores reales."""

    profiles = {document.profile_id for document in dataset.documents}
    session.add_all(
        [
            DocumentProfile(
                id=profile_id,
                slug=profile_id,
                name_es=profile_id,
                name_en=profile_id,
                is_system_default=True,
            )
            for profile_id in sorted(profiles)
        ]
    )
    session.add(
        User(
            id=_SYNTHETIC_USER,
            username=_SYNTHETIC_USER,
            display_name="Eval Harness",
            password_hash="synthetic-not-used",
            role="admin",
            is_active=True,
            session_version=0,
        )
    )
    session.add(
        SystemSettings(
            id="default",
            storage_path="data/documents",
            quota_bytes=2048 * 1024**2,
            llm_enabled=False,
            llm_provider="disabled",
            semantic_enabled=True,
        )
    )
    session.flush()

    for document in dataset.documents:
        session.add(
            Document(
                id=document.id,
                profile_id=document.profile_id,
                uploaded_by=_SYNTHETIC_USER,
                title=document.title,
                original_filename=f"{document.id}.txt",
                mime_type="text/plain",
                detected_format="txt",
                size_bytes=512,
                sha256="synthetic" * 8,
                storage_rel_path=f"documents/{document.id}.txt",
                document_date=date.fromisoformat(document.document_date),
                ocr_status="ready",
                ocr_engine="PP-OCRv6_rec_small",
                page_count=max(page for page, _, _ in document.chunks),
            )
        )
    session.flush()
    # C-02/M11: el corpus de Evals debe ser citable por `JOIN Receipt`.
    for document in dataset.documents:
        session.add(
            Receipt(
                id=f"receipt-{document.id}",
                document_id=document.id,
                receipt_type=(
                    "factura" if document.profile_id == "factura" else "boleta"
                ),
                issue_date=date.fromisoformat(document.document_date),
                issuer_name=document.title,
            )
        )
    session.flush()

    slots = [
        (document, page_number, chunk_index, content)
        for document in dataset.documents
        for page_number, chunk_index, content in document.chunks
    ]
    vectors = SyntheticEmbeddingAdapter().embed([content for _, _, _, content in slots])
    for (document, page_number, chunk_index, content), vector in zip(slots, vectors, strict=True):
        session.add(
            DocumentChunk(
                id=f"{document.id}-chunk-{page_number}-{chunk_index}",
                document_id=document.id,
                page_number=page_number,
                chunk_index=chunk_index,
                content=content,
                char_start=0,
                char_end=len(content),
                embedding_vector=list(vector) if len(vector) == 384 else None,
            )
        )
    session.commit()


def _authoritative(session: Session) -> dict[tuple[str, int, int], AuthoritativeChunk]:
    rows = session.execute(
        select(DocumentChunk, Document).join(Document, DocumentChunk.document_id == Document.id)
    ).all()
    return {
        (chunk.document_id, chunk.page_number, chunk.chunk_index): AuthoritativeChunk(
            document_id=chunk.document_id,
            document_title=document.title,
            page_number=chunk.page_number,
            chunk_index=chunk.chunk_index,
            char_start=chunk.char_start,
            char_end=chunk.char_end,
            content=chunk.content,
        )
        for chunk, document in rows
    }


def _tamper(citation: GroundedCitation, spec: CitationCandidateSpec) -> GroundedCitation:
    if spec.tamper == "document":
        return replace(citation, document_id="missing-synthetic-document")
    if spec.tamper == "page":
        return replace(citation, page_number=citation.page_number + 99)
    if spec.tamper == "chunk":
        return replace(citation, chunk_index=citation.chunk_index + 99)
    if spec.tamper == "range":
        return replace(citation, char_start=citation.char_start + 5)
    if spec.tamper == "snippet":
        return replace(citation, snippet=f"{citation.snippet} (inventado)")
    return citation


def _ocr_cases(dataset: SyntheticDataset, adapter: LocalOcrAdapter) -> list[EvalCase]:
    cases: list[EvalCase] = []
    for sample in dataset.ocr_samples:
        pages: Sequence[OcrPage] = adapter.extract_text(render_text_image(sample.text), "image/png")
        hypothesis = normalize_ocr_text(pages[0].text if pages else "")
        reference = normalize_ocr_text(sample.text)
        cer = min(1.0, character_error_rate(reference, hypothesis))
        wer = min(1.0, word_error_rate(reference, hypothesis))
        cases.append(
            EvalCase(
                case_id=f"ocr:{sample.case_id}",
                family="ocr",
                metrics={"cer": cer, "wer": wer},
                detail=sample.language,
            )
        )
    return cases


def _extraction_cases(dataset: SyntheticDataset) -> list[EvalCase]:
    cases: list[EvalCase] = []
    for sample in dataset.extraction_samples:
        metrics = precision_recall(extract_fields(sample.text), sample.expected_fields)
        cases.append(
            EvalCase(
                case_id=f"extraction:{sample.case_id}",
                family="extraction",
                metrics={
                    "precision": metrics.precision,
                    "recall": metrics.recall,
                    "f1": metrics.f1,
                },
                detail=sample.profile_id,
            )
        )
    return cases


def _receipt_cases(dataset: SyntheticDataset) -> list[EvalCase]:
    """Clasificación, rechazo y extracción de campos/ítems de comprobantes."""

    cases: list[EvalCase] = []
    for sample in dataset.receipt_samples:
        receipt: ReceiptData | None
        outcome: str
        try:
            receipt = classify_receipt(sample.text)
            outcome = receipt.receipt_type
        except ReceiptRejection as error:
            receipt = None
            outcome = error.code

        classification = 1.0 if outcome == sample.expected_outcome else 0.0
        if receipt is None or sample.expected_outcome not in {"boleta", "factura"}:
            precision, recall, f1 = classification, classification, classification
            items = 0.0
        else:
            found: list[FieldPair] = []
            for key in ("receipt_number", "issuer_ruc", "issue_date", "total_amount"):
                value = getattr(receipt, key)
                if value is not None:
                    rendered = value.isoformat() if hasattr(value, "isoformat") else str(value)
                    found.append((key, rendered))
            metrics = precision_recall(tuple(found), sample.expected_fields)
            precision, recall, f1 = metrics.precision, metrics.recall, metrics.f1
            items = (
                1.0
                if len(receipt.items) == sample.expected_items
                else 0.0
                if sample.expected_items
                else 1.0
            )
        cases.append(
            EvalCase(
                case_id=f"extraction:{sample.case_id}",
                family="extraction",
                metrics={
                    "precision": precision,
                    "recall": recall,
                    "f1": f1,
                    "classification": classification,
                    "items": items,
                },
                detail=sample.expected_outcome,
            )
        )
    return cases


def _ranked_document_ids(page: SearchPage) -> list[str]:
    """Dedupera los hits paginados conservando el orden de ranking."""

    ranked: list[str] = []
    for hit in page.items:
        if hit.document_id not in ranked:
            ranked.append(hit.document_id)
    return ranked


def _retrieval_cases(session: Session, dataset: SyntheticDataset) -> list[EvalCase]:
    adapter = SyntheticEmbeddingAdapter()
    cases: list[EvalCase] = []
    for sample in dataset.retrieval_samples:
        filters = build_filters(
            profile_id=sample.profile_id,
            date_eq=sample.date_eq,
            date_from=sample.date_from,
            date_to=sample.date_to,
            phrase=sample.phrase,
        )
        page = run_search(
            session=session,
            adapter=adapter,
            query=SearchQuery(
                query=sample.query,
                mode=sample.mode,
                filters=filters,
                page=1,
                page_size=200,
            ),
        )
        ranked = _ranked_document_ids(page)
        cases.append(
            EvalCase(
                case_id=f"retrieval:{sample.case_id}",
                family="retrieval",
                metrics={
                    "recall_at_k": recall_at_k(ranked, sample.relevant_document_ids, _RECALL_K),
                    "mrr": mrr(ranked, sample.relevant_document_ids),
                },
                detail=sample.query_type,
            )
        )
    return cases


def _citation_cases(session: Session, dataset: SyntheticDataset) -> list[EvalCase]:
    authoritative = _authoritative(session)
    cases: list[EvalCase] = []
    for sample in dataset.citation_samples:
        candidates: list[GroundedCitation] = []
        for spec in sample.candidates:
            real = authoritative.get((spec.document_id, spec.page_number, spec.chunk_index))
            if real is None:
                candidates.append(
                    GroundedCitation(
                        document_id=spec.document_id,
                        document_title="missing",
                        page_number=spec.page_number,
                        chunk_index=spec.chunk_index,
                        char_start=0,
                        char_end=1,
                        snippet="missing",
                        score=0.0,
                    )
                )
                continue
            candidates.append(_tamper(build_citation(real, 1.0), spec))
        cases.append(
            EvalCase(
                case_id=f"citation:{sample.case_id}",
                family="citation",
                metrics={"accuracy": citation_accuracy(candidates, authoritative)},
                detail=sample.case_id,
            )
        )
    return cases


def run_harness(dataset: SyntheticDataset) -> HarnessResult:
    """Ejecuta las cuatro familias y devuelve casos y resumen agregado."""

    engine = make_engine("sqlite://")
    try:
        Base.metadata.create_all(engine)
        _create_fts5(engine)
        sessions: sessionmaker[Session] = make_session_factory(engine)
        with sessions.begin() as session:
            seed_dataset(session, dataset)

        ocr_adapter = LocalOcrAdapter()
        cases: list[EvalCase] = []
        cases.extend(_ocr_cases(dataset, ocr_adapter))
        cases.extend(_extraction_cases(dataset))
        cases.extend(_receipt_cases(dataset))
        with sessions() as session:
            cases.extend(_retrieval_cases(session, dataset))
            cases.extend(_citation_cases(session, dataset))

        return HarnessResult(
            cases=tuple(cases),
            summary=aggregate_metrics(cases),
            ocr_engine_loaded=ocr_adapter.engine_loaded,
            ocr_used=ocr_adapter.ocr_used,
        )
    finally:
        engine.dispose(close=True)


__all__ = [
    "HarnessError",
    "HarnessResult",
    "SyntheticEmbeddingAdapter",
    "extract_fields",
    "render_text_image",
    "run_harness",
    "seed_dataset",
]
