"""Fixtures binarios sintéticos de los 4 layouts IMP2 (CA-02/CA-03)."""

from __future__ import annotations

from app.adapters.ocr.local_ocr import LocalOcrAdapter
from app.domain.receipts import classify_receipt
from app.modules.evals.dataset import (
    A4_SUNAT_SOL,
    OSE_EFACT,
    RETAIL_BH37,
    THERMAL_POS,
)
from synthetic_receipts import SYNTHETIC_BINARY_FIXTURES, render_thermal_png


def test_all_four_binary_fixtures_are_generated_in_memory() -> None:
    assert set(SYNTHETIC_BINARY_FIXTURES) == {"thermal", "ose", "retail", "a4"}
    assert all(len(payload) > 500 for payload in SYNTHETIC_BINARY_FIXTURES.values())


def test_thermal_png_fixture_has_valid_signature() -> None:
    assert render_thermal_png(THERMAL_POS)[:8] == b"\x89PNG\r\n\x1a\n"


def test_pdf_fixtures_have_valid_signature() -> None:
    for key in ("ose", "retail", "a4"):
        assert SYNTHETIC_BINARY_FIXTURES[key][:5] == b"%PDF-"


def test_pdf_visual_order_keeps_header_before_rows() -> None:
    text = LocalOcrAdapter().extract_text(
        SYNTHETIC_BINARY_FIXTURES["retail"], "application/pdf"
    )[0].text

    assert text.index("FACTURA ELECTRONICA") < text.index("7750123456789")
    assert text.index("Codigo Producto Cant") < text.index("Arroz extra")


def test_retail_pdf_text_classifies_with_alphanumeric_series() -> None:
    text = LocalOcrAdapter().extract_text(
        SYNTHETIC_BINARY_FIXTURES["retail"], "application/pdf"
    )[0].text

    receipt = classify_receipt(text)

    assert receipt.receipt_number == "BH37-12345"
    assert receipt.total_amount is not None and float(receipt.total_amount) == 46.02
    assert len(receipt.items) == 2


def test_ose_pdf_text_classifies_customer_second_ruc() -> None:
    text = LocalOcrAdapter().extract_text(
        SYNTHETIC_BINARY_FIXTURES["ose"], "application/pdf"
    )[0].text

    receipt = classify_receipt(text)

    assert receipt.receipt_number == "E001-00000042"
    assert receipt.customer_doc_number == "20987654326"
    assert receipt.currency == "USD"


def test_a4_pdf_text_classifies_credit_terms() -> None:
    text = LocalOcrAdapter().extract_text(
        SYNTHETIC_BINARY_FIXTURES["a4"], "application/pdf"
    )[0].text

    receipt = classify_receipt(text)

    assert receipt.receipt_number == "E001-1472"
    assert receipt.payment_method == "Crédito"
    assert len(receipt.items) == 2


def test_thermal_png_fixture_is_readable_by_the_local_ocr() -> None:
    adapter = LocalOcrAdapter()
    pages = adapter.extract_text(SYNTHETIC_BINARY_FIXTURES["thermal"], "image/png")

    joined = " ".join(pages[0].text.split())
    assert adapter.ocr_used is True
    assert len(joined) >= 12
    assert sum(character.isalnum() for character in joined) >= 12
