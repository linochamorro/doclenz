"""Corpus sintético canónico de Evals (sin datos privados reales).

Es el único conjunto de datos que se ejecuta tanto desde ``POST
/api/v1/evals/runs`` como desde las pruebas en ``tests/evals/``. Todos los
identificadores están prefijados y el contenido es inventado; se incluyen
tildes y ``ñ`` en español y texto en inglés para ejercitar el OCR real.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.domain.evals import FieldPair
from app.domain.search import SearchMode

CitationTamper = Literal["none", "document", "page", "chunk", "range", "snippet"]
QueryType = Literal["lexical", "date", "semantic"]


@dataclass(frozen=True)
class SyntheticDocument:
    """Documento sintético con fragmentos y fecha ISO."""

    id: str
    profile_id: str
    title: str
    document_date: str
    chunks: tuple[tuple[int, int, str], ...]


@dataclass(frozen=True)
class OcrSample:
    """Texto canonical que se renderiza a imagen y se pasa por el OCR local."""

    case_id: str
    text: str
    language: Literal["es", "en"]


@dataclass(frozen=True)
class ExtractionSample:
    """Texto y campos esperados de un documento para medir precisión/recall."""

    case_id: str
    profile_id: str
    text: str
    expected_fields: tuple[FieldPair, ...]


@dataclass(frozen=True)
class RetrievalSample:
    """Consulta, tipo y documentos relevantes para Recall@K y MRR."""

    case_id: str
    query: str
    query_type: QueryType
    mode: SearchMode
    relevant_document_ids: tuple[str, ...]
    phrase: str | None = None
    date_eq: str | None = None
    date_from: str | None = None
    date_to: str | None = None
    profile_id: str | None = None


@dataclass(frozen=True)
class CitationCandidateSpec:
    """Cita candidata construida desde un chunk real, opcionalmente manipulada."""

    document_id: str
    page_number: int
    chunk_index: int
    tamper: CitationTamper = "none"


@dataclass(frozen=True)
class CitationSample:
    """Conjunto de candidatos de un caso de grounding de citas."""

    case_id: str
    candidates: tuple[CitationCandidateSpec, ...]


@dataclass(frozen=True)
class SyntheticDataset:
    """Dataset completo con *ground truth* de las cuatro familias."""

    name: str
    documents: tuple[SyntheticDocument, ...]
    ocr_samples: tuple[OcrSample, ...]
    extraction_samples: tuple[ExtractionSample, ...]
    retrieval_samples: tuple[RetrievalSample, ...]
    citation_samples: tuple[CitationSample, ...]


def build_default_dataset() -> SyntheticDataset:
    """Construye el dataset sintético determinista ``synthetic-evals-v1``."""

    documents = (
        SyntheticDocument(
            id="inv-001",
            profile_id="invoice",
            title="Factura Suiza Labs",
            document_date="2026-01-10",
            chunks=(
                (1, 0, "Factura de Suiza Labs correspondiente al mes de enero de 2026."),
                (1, 1, "El total de la factura es 1234,50 EUR y el NIF es B-12345678."),
                (2, 0, "Servicios de consultoría técnica prestados por Suiza Labs."),
            ),
        ),
        SyntheticDocument(
            id="inv-002",
            profile_id="invoice",
            title="Factura de suministros",
            document_date="2026-03-05",
            chunks=((1, 0, "Factura de suministros de la oficina central. Importe 890,00 EUR."),),
        ),
        SyntheticDocument(
            id="note-001",
            profile_id="note",
            title="Nota interna proyecto Ñandú",
            document_date="2026-01-10",
            chunks=(
                (1, 0, "Nota interna sobre el proyecto Ñandú y su documentación."),
                (1, 1, "El equipo revisó los avances en la reunión de enero."),
            ),
        ),
        SyntheticDocument(
            id="note-002",
            profile_id="note",
            title="Meeting notes",
            document_date="2026-02-12",
            chunks=(
                (1, 0, "Meeting notes about the Suiza Labs integration and quarterly review."),
            ),
        ),
        SyntheticDocument(
            id="rec-001",
            profile_id="receipt",
            title="Recibo de servicios",
            document_date="2026-02-20",
            chunks=((1, 0, "Recibo de servicios básicos del local. Importe 150,75 EUR."),),
        ),
        SyntheticDocument(
            id="legal-001",
            profile_id="legal",
            title="Contrato Suiza Labs",
            document_date="2026-01-10",
            chunks=(
                (1, 0, "Acuerdo legal con Suiza Labs firmado en enero de 2026."),
                (2, 1, "La contraparte entregará la documentación antes del 31 de enero."),
            ),
        ),
        SyntheticDocument(
            id="legal-002",
            profile_id="legal",
            title="Service Agreement",
            document_date="2026-03-15",
            chunks=((1, 0, "The service agreement with Suiza Labs was signed in March 2026."),),
        ),
        SyntheticDocument(
            id="app-001",
            profile_id="appointment",
            title="Cita médica",
            document_date="2026-04-02",
            chunks=((1, 0, "Cita médica con el doctor García el 2 de abril de 2026 a las 10:30."),),
        ),
    )

    ocr_samples = (
        OcrSample("ocr-es-01", "Factura de Suiza Labs", "es"),
        OcrSample("ocr-es-02", "Servicios de consultoría técnica", "es"),
        OcrSample("ocr-es-03", "El niño comió jamón en la cita médica", "es"),
        OcrSample("ocr-en-01", "Meeting notes and quarterly review", "en"),
    )

    extraction_samples = (
        ExtractionSample(
            "inv-es-01",
            "invoice",
            "Factura de Suiza Labs. Fecha: 2026-01-10. Total: 1.234,50 EUR. NIF: B-12345678.",
            (
                ("document_date", "2026-01-10"),
                ("total", "1234,50 EUR"),
                ("nif", "B-12345678"),
            ),
        ),
        ExtractionSample(
            "inv-en-01",
            "invoice",
            "Invoice for Suiza Labs. Date: 2026-02-20. Total: 890.00 CHF.",
            (("document_date", "2026-02-20"), ("total", "890.00 CHF")),
        ),
        ExtractionSample(
            "note-es-01",
            "note",
            "Nota interna. Proyecto Ñandú. Fecha: 2026-01-10.",
            (("document_date", "2026-01-10"), ("topic", "Ñandú")),
        ),
        ExtractionSample(
            "rec-es-01",
            "receipt",
            "Recibo de servicios. Fecha: 2026-02-20. Importe: 150,75 EUR.",
            (("document_date", "2026-02-20"), ("total", "150,75 EUR")),
        ),
        ExtractionSample(
            "legal-es-01",
            "legal",
            "Acuerdo legal con Suiza Labs firmado en enero. Fecha: 2026-01-10.",
            (("document_date", "2026-01-10"), ("counterparty", "Suiza Labs")),
        ),
        ExtractionSample(
            "legal-en-01",
            "legal",
            "Service agreement with Suiza Labs. Date: 2026-03-15. Governing law: Switzerland.",
            (
                ("document_date", "2026-03-15"),
                ("counterparty", "Suiza Labs"),
                ("jurisdiction", "Switzerland"),
            ),
        ),
        ExtractionSample(
            "app-es-01",
            "appointment",
            "Cita médica con el doctor García. Fecha: 2026-04-02. Hora: 10:30.",
            (
                ("document_date", "2026-04-02"),
                ("time", "10:30"),
                ("doctor", "García"),
            ),
        ),
    )

    retrieval_samples = (
        RetrievalSample(
            case_id="ret-lex-01",
            query="Suiza Labs",
            query_type="lexical",
            mode="lexical",
            relevant_document_ids=("inv-001", "note-002", "legal-001", "legal-002"),
            phrase="Suiza Labs",
        ),
        RetrievalSample(
            case_id="ret-date-eq-01",
            query="enero",
            query_type="date",
            mode="lexical",
            relevant_document_ids=("inv-001", "note-001", "legal-001"),
            date_eq="2026-01-10",
        ),
        RetrievalSample(
            case_id="ret-date-range-01",
            query="documentación",
            query_type="date",
            mode="lexical",
            relevant_document_ids=("note-001", "legal-001"),
            date_from="2026-01-01",
            date_to="2026-01-31",
        ),
        RetrievalSample(
            case_id="ret-sem-es-01",
            query="consultoría técnica",
            query_type="semantic",
            mode="semantic",
            relevant_document_ids=("inv-001",),
        ),
        RetrievalSample(
            case_id="ret-sem-en-01",
            query="quarterly review",
            query_type="semantic",
            mode="semantic",
            relevant_document_ids=("note-002",),
        ),
    )

    citation_samples = (
        CitationSample(
            case_id="cit-es-01",
            candidates=(
                CitationCandidateSpec("inv-001", 1, 0),
                CitationCandidateSpec("inv-001", 1, 0, "snippet"),
                CitationCandidateSpec("note-001", 1, 1),
                CitationCandidateSpec("legal-001", 2, 1),
                CitationCandidateSpec("inv-002", 1, 0, "page"),
            ),
        ),
        CitationSample(
            case_id="cit-en-01",
            candidates=(
                CitationCandidateSpec("rec-001", 1, 0),
                CitationCandidateSpec("app-001", 1, 0, "range"),
                CitationCandidateSpec("note-002", 1, 0),
            ),
        ),
    )

    return SyntheticDataset(
        name="synthetic-evals-v1",
        documents=documents,
        ocr_samples=ocr_samples,
        extraction_samples=extraction_samples,
        retrieval_samples=retrieval_samples,
        citation_samples=citation_samples,
    )


__all__ = [
    "CitationCandidateSpec",
    "CitationSample",
    "CitationTamper",
    "ExtractionSample",
    "OcrSample",
    "QueryType",
    "RetrievalSample",
    "SyntheticDataset",
    "SyntheticDocument",
    "build_default_dataset",
]
