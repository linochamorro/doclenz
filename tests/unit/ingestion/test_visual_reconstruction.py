"""CA-01: reconstrucción visual (y, x) de OCR/PDF y fix del RUC SUNAT.

Todos los datos son sintéticos: las cajas y los textos se construyen en memoria
y los PDF se generan con PyMuPDF sin ficheros ni red.
"""

from __future__ import annotations

import io
from typing import Any

import pymupdf
import pytest
from PIL import Image

from app.adapters.ocr.local_ocr import LocalOcrAdapter, reconstruct_ocr_lines
from app.domain.receipts import classify_receipt, valid_ruc_check_digit

# RUCs sintéticos válidos módulo 11 con los pesos oficiales (5,4,3,2,7,6,5,4,3,2).
RUC_VALIDO = "20123456786"
RUC_CLIENTE = "20987654326"
RUC_REGLA_10 = "20000000010"  # remainder 1 -> diff 10 -> 0
RUC_REGLA_11 = "20000000061"  # remainder 0 -> diff 11 -> 1


def _box(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def _token(text: str, *, x0: float, y_mid: float, width: float = 60, height: float = 12) -> list[Any]:
    return [_box(x0, y_mid - height / 2, x0 + width, y_mid + height / 2), text, 0.99]


def test_reconstruct_ocr_lines_sorts_tokens_by_x_inside_a_line() -> None:
    items = [
        _token("00012345", x0=200, y_mid=100),
        _token("F001", x0=20, y_mid=100),
        _token("-", x0=90, y_mid=100),
    ]

    assert reconstruct_ocr_lines(items) == "F001 - 00012345"


def test_reconstruct_ocr_lines_orders_lines_top_to_bottom() -> None:
    items = [
        _token("TOTAL", x0=20, y_mid=200),
        _token("FACTURA", x0=20, y_mid=40),
        _token("13.50", x0=120, y_mid=200),
        _token("ELECTRONICA", x0=120, y_mid=40),
    ]

    assert reconstruct_ocr_lines(items).splitlines() == ["FACTURA ELECTRONICA", "TOTAL 13.50"]


def test_reconstruct_ocr_lines_groups_with_tolerance_proportional_to_height() -> None:
    items = [
        _token("RUC", x0=20, y_mid=100),
        _token(RUC_VALIDO, x0=80, y_mid=104),  # 4px: misma línea (tol. 7.2px)
        _token("Gravada", x0=20, y_mid=130),  # 26px: nueva línea
        _token("11.44", x0=120, y_mid=130),
    ]

    assert reconstruct_ocr_lines(items).splitlines() == [
        f"RUC {RUC_VALIDO}",
        "Gravada 11.44",
    ]


def test_reconstruct_ocr_lines_ignores_empty_or_malformed_items() -> None:
    items = [
        _token("BOLETA", x0=20, y_mid=50),
        [_box(90, 44, 150, 56), "   ", 0.7],
        ["not-a-bbox", "RUIDO", 0.1],
        "basura",
        (None, None),
        _token("DE VENTA", x0=100, y_mid=50),
    ]

    assert reconstruct_ocr_lines(items) == "BOLETA DE VENTA"


def test_reconstruct_ocr_lines_keeps_column_separator_for_wide_gaps() -> None:
    items = [
        _token("Producto", x0=20, y_mid=60),
        _token("Cant", x0=600, y_mid=60),
        _token("Imp", x0=900, y_mid=60),
    ]

    line = reconstruct_ocr_lines(items)

    assert "Producto" in line and "Cant" in line and "Imp" in line
    assert line.index("Producto") < line.index("Cant") < line.index("Imp")


def test_reconstruct_ocr_lines_returns_empty_for_no_items() -> None:
    assert reconstruct_ocr_lines([]) == ""


def test_recognize_uses_rapidocr_bbox_instead_of_only_item_text(monkeypatch) -> None:
    class _FakeEngine:
        def __init__(self, items: list[Any]) -> None:
            self.items = items

        def __call__(self, image: Image.Image) -> tuple[list[Any], dict[str, Any]]:
            return self.items, {}

    items = [
        _token("00000123", x0=210, y_mid=90),
        _token("B049", x0=20, y_mid=90),
        _token("-", x0=80, y_mid=90),
        _token("Total", x0=20, y_mid=140),
        _token("13.50", x0=120, y_mid=140),
    ]
    monkeypatch.setattr(LocalOcrAdapter, "_rapidocr", lambda self: _FakeEngine(items))
    adapter = LocalOcrAdapter()

    text = adapter._recognize(Image.new("RGB", (300, 200), "white"))

    assert text.splitlines() == ["B049 - 00000123", "Total 13.50"]
    assert adapter.ocr_used is True


def _visual_pdf() -> bytes:
    document = pymupdf.open()
    page = document.new_page(width=420, height=300)
    page.insert_text((40, 50), "PRODUCTO", fontsize=11)
    page.insert_text((250, 50), "IMPORTE", fontsize=11)
    page.insert_text((40, 100), "Servicio de consultoria", fontsize=11)
    page.insert_text((250, 100), "100.00", fontsize=11)
    page.insert_text((40, 140), "Licencia anual", fontsize=11)
    page.insert_text((250, 140), "500.00", fontsize=11)
    payload = document.tobytes()
    document.close()
    return payload


def test_pdf_uses_visual_word_order_header_before_rows() -> None:
    pages = LocalOcrAdapter().extract_text(_visual_pdf(), "application/pdf")
    text = pages[0].text

    assert text.index("PRODUCTO") < text.index("Servicio de consultoria")
    assert text.index("PRODUCTO") < text.index("Licencia anual")
    rows = [line for line in text.splitlines() if "100.00" in line or "500.00" in line]
    assert len(rows) == 2


def test_pdf_visual_words_keep_columns_in_the_same_line() -> None:
    text = LocalOcrAdapter().extract_text(_visual_pdf(), "application/pdf")[0].text

    assert any(
        "Servicio" in line and "100.00" in line and line.index("Servicio") < line.index("100.00")
        for line in text.splitlines()
    )


def test_pdf_falls_back_to_ocr_when_no_text_layer(monkeypatch) -> None:
    calls: list[int] = []

    def fake_recognize(self: LocalOcrAdapter, image: Image.Image) -> str:
        calls.append(1)
        return f"FACTURA ELECTRONICA\nRUC {RUC_VALIDO}\nTotal 100.00"

    monkeypatch.setattr(LocalOcrAdapter, "_recognize", fake_recognize)
    document = pymupdf.open()
    page = document.new_page(width=200, height=100)
    page.insert_image(page.rect, stream=_png_bytes())
    payload = document.tobytes()
    document.close()

    text = LocalOcrAdapter().extract_text(payload, "application/pdf")[0].text

    assert calls and "FACTURA" in text


def _png_bytes() -> bytes:
    stream = io.BytesIO()
    Image.new("RGB", (80, 40), "white").save(stream, format="PNG")
    return stream.getvalue()


def test_ruc_check_digit_uses_official_weights() -> None:
    assert valid_ruc_check_digit(RUC_VALIDO) is True
    assert valid_ruc_check_digit(RUC_CLIENTE) is True


def test_ruc_check_digit_rejects_the_old_weights_result() -> None:
    # Con los pesos antiguos (...9,8,7,6,5,4) este RUC parecía válido.
    assert valid_ruc_check_digit("20000000018") is False
    assert valid_ruc_check_digit("20000000010") is True


def test_ruc_check_digit_rule_ten_becomes_zero() -> None:
    assert valid_ruc_check_digit(RUC_REGLA_10) is True


def test_ruc_check_digit_rule_eleven_becomes_one() -> None:
    assert valid_ruc_check_digit(RUC_REGLA_11) is True


def test_ruc_check_digit_is_only_a_warning_in_the_extractor() -> None:
    text = (
        f"FACTURA ELECTRONICA\nRUC: {RUC_VALIDO}\nSerie F001-00012345\n"
        "Fecha: 14/05/2026\nTotal: 100.00\n"
    )
    invalid = classify_receipt(text.replace(RUC_VALIDO, "20123456780"))

    assert invalid.issuer_ruc == "20123456780"
    assert "INVALID_RUC_CHECK_DIGIT" in invalid.validation_warnings_json
    assert invalid.receipt_number == "F001-00012345"


def test_ruc_check_digit_never_blocks_a_valid_document() -> None:
    text = (
        f"BOLETA DE VENTA\nRUC: {RUC_REGLA_11}\nSerie B001-00000001\n"
        "Fecha: 14/05/2026\nTotal: 10.00\n"
    )

    receipt = classify_receipt(text)

    assert receipt.receipt_type == "boleta"
    assert "INVALID_RUC_CHECK_DIGIT" not in receipt.validation_warnings_json


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
