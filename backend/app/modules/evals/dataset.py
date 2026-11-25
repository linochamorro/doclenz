"""Corpus sintético de Evals de comprobantes (`synthetic-receipts-evals-v1`).

100 % ficticio: boletas y facturas peruanas sintéticas (con tildes y ``ñ``) y
casos negativos ``not-a-receipt`` / ``unreadable-blurry``. Es el único conjunto
que ejecutan tanto la API como ``tests/evals/``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from app.domain.evals import FieldPair
from app.domain.search import SearchMode

CitationTamper = Literal["none", "document", "page", "chunk", "range", "snippet"]
QueryType = Literal["lexical", "date", "semantic", "structured"]
ExpectedOutcome = Literal["boleta", "factura", "NOT_A_RECEIPT", "UNREADABLE_RECEIPT"]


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
    """Texto canónico renderizado a imagen y pasado por el OCR local."""

    case_id: str
    text: str
    language: Literal["es", "en"]


@dataclass(frozen=True)
class ExtractionSample:
    """Texto y campos esperados de un comprobante sintético."""

    case_id: str
    profile_id: str
    text: str
    expected_fields: tuple[FieldPair, ...]


@dataclass(frozen=True)
class ReceiptSample:
    """Caso positivo/negativo del clasificador-extractor determinista."""

    case_id: str
    text: str
    expected_outcome: ExpectedOutcome
    expected_fields: tuple[FieldPair, ...] = ()
    expected_items: int = 0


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
    document_id: str
    page_number: int
    chunk_index: int
    tamper: CitationTamper = "none"


@dataclass(frozen=True)
class CitationSample:
    case_id: str
    candidates: tuple[CitationCandidateSpec, ...]


@dataclass(frozen=True)
class SyntheticDataset:
    name: str
    documents: tuple[SyntheticDocument, ...]
    ocr_samples: tuple[OcrSample, ...]
    extraction_samples: tuple[ExtractionSample, ...]
    retrieval_samples: tuple[RetrievalSample, ...]
    citation_samples: tuple[CitationSample, ...]
    receipt_samples: tuple[ReceiptSample, ...] = field(default_factory=tuple)


_FACTURA = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Inversiones Ñandú S.A.C.
DIRECCIÓN: Av. Los Álamos 123, Ñuñoa
FECHA DE EMISIÓN: 14/05/2026
SERIE: F001  CORRELATIVO: 00012345
CLIENTE: DNI 87654321 Juan Pérez
SUBTOTAL: 1,000.00
IGV: 180.00
TOTAL: 1,180.00
1 UNI Servicio de consultoría ñ 100.00 100.00
2 UNI Licencia anual 500.00 1,000.00
"""

_BOLETA = """\
BOLETA DE VENTA ELECTRÓNICA
RUC: 20123456786
Emisor: Comercial La Esquina S.A.C.
Fecha de emisión: 2026-05-15
Serie B002-00000077
Cliente DNI 12345678: Ana García
Subtotal: 50.00
IGV: 9.00
Total: 59.00
1 UNI Cuaderno ágil 25.00 25.00
1 UNI Lápiz 25.00 25.00
"""

# IMP2-T01: cuatro layouts sintéticos reales, 100 % inventados y con RUCs
# válidos módulo 11. Se usan en Evals y como corpus de las pruebas unitarias.
THERMAL_POS = """\
BOLETA DE VENTA ELECTRONICA
RUC: 20123456786
Comercial La Esquina S.A.C.
Dom. Fiscal: Av. Los Alamos 123
de Surco, Lima
Fecha: 15/05/2026
Hora: 01:04 PM
Serie B049-00000123
Señor(es):
Ana García
DNI: 87654321
Producto        Cant  U.M   P.UN   Imp
Cafe con leche  2     UNI   5.00   10.00
Continuacion del item con azucar
Galletas        1     UNI   3.50   3.50
Op. Gravada          Si 11.44
IGV (18%)            Si 2.06
Total                Si 13.50
Forma de pago: Efectivo
"""

OSE_EFACT = """\
FACTURA ELECTRONICA
RUC: 20123456786
RAZON SOCIAL: Servicios Andinos S.A.C.
Domicilio Fiscal: Av. Industrial 456, Lima
Fecha de Emision: 2026-06-03
Serie: E001-00000042
Señor(es): Constructora Lima S.A.C.
Tipo de Doc: RUC
N° Documento: 20987654326
Dirección del Cliente: Jr. Las Flores 78, Miraflores
Moneda: DOLARES
Condicion: Credito
Fecha de Vencimiento: 2026-07-03
Item Cant Descripcion Val.Unit V.Bruto Dscto U.M Importe
1 2 Servicio de consultoria 50.00 100.00 0.00 UNI 100.00
2 1 Licencia de software 80.00 80.00 5.00 UNI 75.00
Op. Gravada 175.00
IGV 31.50
Total 206.50
"""

RETAIL_BH37 = """\
FACTURA ELECTRONICA
RUC: 20123456786
RAZON SOCIAL: Comercial Moderna S.A.C.
DIRECCION: Av. Principal 789, San Isidro
Fecha: 2026-07-10
Serie BH37-12345
Cliente: RUC 20987654326 Constructora Lima S.A.C.
Codigo Producto Cant U.M P.Unit Importe
7750123456789 Arroz extra 5 kg 2 UNI 12.00 24.00
7750123456790 Azucar rubia 1 kg 3 UNI 5.00 15.00
Op. Gravada 39.00
IGV 7.02
TOTAL 46.02
"""

A4_SUNAT_SOL = """\
FACTURA ELECTRONICA
RUC: 20123456786
RAZON SOCIAL: Inversiones Ñandú S.A.C.
Dom. Fiscal: Av. Los Álamos 123, Ñuñoa
Fecha de Emisión: 2026-08-14
Hora: 10:35:20
Serie E001-1472
Señor(es): Juan Pérez
Tipo de Doc: RUC
N° Documento: 20987654326
Dirección del Cliente: Jr. Miraflores 45, Lima
Tipo de Moneda: SOLES
Condición: Crédito
Fecha de Vencimiento: 2026-09-14
Cantidad Unidad Descripcion Precio Unitario Importe
1 UNI Servicio de consultoría ñ 100.00 100.00
2 UNI Licencia anual 500.00 1000.00
Op. Gravada 1100.00
I.G.V. (18%) 198.00
IMPORTE TOTAL 1298.00
"""

PAYMENT_GATEWAY_NOTICE = """\
PASARELA DE PAGO
Transaccion aprobada
Referencia de pago: 84920123
Total pagado: S/ 250.00
Fecha: 2026-08-14
"""


def build_default_dataset() -> SyntheticDataset:
    """Construye el dataset sintético determinista de comprobantes SUNAT."""

    documents = (
        SyntheticDocument(
            id="fact-001",
            profile_id="factura",
            title="Factura F001-00012345 — Inversiones Ñandú S.A.C.",
            document_date="2026-05-14",
            chunks=(
                (1, 0, "RESUMEN COMPROBANTE factura F001-00012345 Inversiones Ñandú 20123456786"),
                (1, 1, "FACTURA ELECTRÓNICA RUC 20123456786 Razón social Inversiones Ñandú S.A.C."),
                (2, 0, "Servicio de consultoría ñ y licencia anual para Juan Pérez."),
            ),
        ),
        SyntheticDocument(
            id="fact-002",
            profile_id="factura",
            title="Factura E001-00000042 — Servicios Andinos S.A.C.",
            document_date="2026-06-03",
            chunks=(
                (1, 0, "RESUMEN COMPROBANTE factura E001-00000042 Servicios Andinos 20123456786"),
                (1, 1, "Factura E001-00000042. Total 890.00 PEN. Cliente RUC 20987654321."),
            ),
        ),
        SyntheticDocument(
            id="bole-001",
            profile_id="boleta",
            title="Boleta B002-00000077 — Comercial La Esquina S.A.C.",
            document_date="2026-05-15",
            chunks=(
                (1, 0, "RESUMEN COMPROBANTE boleta B002-00000077 Comercial La Esquina 20123456786"),
                (1, 1, "BOLETA DE VENTA ELECTRÓNICA. Cuaderno ágil y lápiz para Ana García."),
            ),
        ),
        SyntheticDocument(
            id="bole-002",
            profile_id="boleta",
            title="Boleta EB01-00000123 — Librería Ñandú",
            document_date="2026-04-20",
            chunks=(
                (1, 0, "RESUMEN COMPROBANTE boleta EB01-00000123 Librería Ñandú 20123456786"),
                (1, 1, "Boleta de venta con tildes: revisión de libros y cuadernos."),
            ),
        ),
    )

    ocr_samples = (
        OcrSample("ocr-fact-es-01", _FACTURA, "es"),
        OcrSample("ocr-bole-es-01", _BOLETA, "es"),
        OcrSample(
            "ocr-fact-accents-01",
            "Consultoría ñ andú con tildes y Factura electrónica",
            "es",
        ),
        OcrSample("ocr-fact-en-01", "Invoice review and quarterly statement", "en"),
    )

    extraction_samples = (
        ExtractionSample(
            "fact-es-01",
            "factura",
            _FACTURA,
            (
                ("receipt_number", "F001-00012345"),
                ("issuer_ruc", "20123456786"),
                ("issue_date", "2026-05-14"),
                ("total_amount", "1180.00"),
            ),
        ),
        ExtractionSample(
            "bole-es-01",
            "boleta",
            _BOLETA,
            (
                ("receipt_number", "B002-00000077"),
                ("issue_date", "2026-05-15"),
                ("total_amount", "59.00"),
            ),
        ),
        ExtractionSample(
            "fact-accents-01",
            "factura",
            "Factura electrónica de Consultoría Ñandú, serie F001-00012345, total 100.00",
            (("issuer_name", "Consultoría Ñandú"), ("total_amount", "100.00")),
        ),
    )

    receipt_samples = (
        ReceiptSample(
            "receipt-fact-01",
            _FACTURA,
            "factura",
            (
                ("issuer_ruc", "20123456786"),
                ("receipt_number", "F001-00012345"),
                ("total_amount", "1180.00"),
            ),
            expected_items=2,
        ),
        ReceiptSample(
            "receipt-bole-01",
            _BOLETA,
            "boleta",
            (
                ("issuer_ruc", "20123456786"),
                ("receipt_number", "B002-00000077"),
                ("total_amount", "59.00"),
            ),
            expected_items=2,
        ),
        ReceiptSample(
            "receipt-e001-01",
            "FACTURA ELECTRÓNICA E001-00000042 RUC 20123456786 Total 10.00",
            "factura",
            (("receipt_number", "E001-00000042"),),
        ),
        ReceiptSample(
            "imp2-thermal-pos-01",
            THERMAL_POS,
            "boleta",
            (
                ("receipt_number", "B049-00000123"),
                ("issuer_ruc", "20123456786"),
                ("issue_date", "2026-05-15"),
                ("total_amount", "13.50"),
            ),
            expected_items=2,
        ),
        ReceiptSample(
            "imp2-ose-efact-01",
            OSE_EFACT,
            "factura",
            (
                ("receipt_number", "E001-00000042"),
                ("issuer_ruc", "20123456786"),
                ("issue_date", "2026-06-03"),
                ("total_amount", "206.50"),
            ),
            expected_items=2,
        ),
        ReceiptSample(
            "imp2-retail-bh37-01",
            RETAIL_BH37,
            "factura",
            (
                ("receipt_number", "BH37-12345"),
                ("issuer_ruc", "20123456786"),
                ("issue_date", "2026-07-10"),
                ("total_amount", "46.02"),
            ),
            expected_items=2,
        ),
        ReceiptSample(
            "imp2-a4-sol-01",
            A4_SUNAT_SOL,
            "factura",
            (
                ("receipt_number", "E001-1472"),
                ("issuer_ruc", "20123456786"),
                ("issue_date", "2026-08-14"),
                ("total_amount", "1298.00"),
            ),
            expected_items=2,
        ),
        ReceiptSample(
            "neg-payment-gateway-01",
            PAYMENT_GATEWAY_NOTICE,
            "NOT_A_RECEIPT",
        ),
        ReceiptSample(
            "neg-not-a-receipt-01",
            "Estimado señor: le escribo para confirmar la reunión de trabajo del proyecto.",
            "NOT_A_RECEIPT",
        ),
        ReceiptSample("neg-unreadable-01", "   \n\t ", "UNREADABLE_RECEIPT"),
    )

    retrieval_samples = (
        RetrievalSample(
            "ret-ruc-01",
            "20123456786",
            "lexical",
            "lexical",
            ("fact-001", "fact-002", "bole-001", "bole-002"),
        ),
        RetrievalSample(
            "ret-serie-01",
            "F001-00012345",
            "structured",
            "lexical",
            ("fact-001",),
            phrase="F001-00012345",
        ),
        RetrievalSample(
            "ret-producto-01",
            "cuaderno ágil",
            "structured",
            "lexical",
            ("bole-001",),
            phrase="cuaderno ágil",
        ),
        RetrievalSample(
            "ret-date-eq-01",
            "Ñandú",
            "date",
            "lexical",
            ("fact-001", "bole-002"),
            date_eq="2026-05-14",
        ),
        RetrievalSample(
            "ret-type-01",
            "Factura",
            "structured",
            "lexical",
            ("fact-001", "fact-002"),
            profile_id="factura",
        ),
    )

    citation_samples = (
        CitationSample(
            "cit-es-01",
            (
                CitationCandidateSpec("fact-001", 1, 0),
                CitationCandidateSpec("fact-001", 1, 0, "snippet"),
                CitationCandidateSpec("bole-001", 1, 1),
                CitationCandidateSpec("fact-002", 1, 0, "page"),
            ),
        ),
        CitationSample(
            "cit-product-01",
            (
                CitationCandidateSpec("bole-001", 1, 1),
                CitationCandidateSpec("fact-001", 2, 0, "range"),
                CitationCandidateSpec("bole-002", 1, 1),
            ),
        ),
    )

    return SyntheticDataset(
        name="synthetic-receipts-evals-v1",
        documents=documents,
        ocr_samples=ocr_samples,
        extraction_samples=extraction_samples,
        retrieval_samples=retrieval_samples,
        citation_samples=citation_samples,
        receipt_samples=receipt_samples,
    )


__all__ = [
    "A4_SUNAT_SOL",
    "CitationCandidateSpec",
    "CitationSample",
    "CitationTamper",
    "ExtractionSample",
    "OSE_EFACT",
    "OcrSample",
    "PAYMENT_GATEWAY_NOTICE",
    "QueryType",
    "RETAIL_BH37",
    "ReceiptSample",
    "RetrievalSample",
    "SyntheticDataset",
    "SyntheticDocument",
    "THERMAL_POS",
    "build_default_dataset",
]
