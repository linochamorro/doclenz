"""IMP15-T01/CA-03: orientación EXIF y filas lógicas del OCR local.

Imágenes y cajas sintéticas construidas en memoria; el motor RapidOCR se
sustituye por dobles de prueba, sin ficheros externos ni red.
"""

from __future__ import annotations

import io
from datetime import date
from typing import Any

from app.adapters.ocr.local_ocr import LocalOcrAdapter, reconstruct_ocr_lines
from app.domain.receipts import classify_receipt
from PIL import Image

RUC_EMISOR = "20123456786"


def _box(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def _token(
    text: str, *, x0: float, y_mid: float, width: float = 60, height: float = 12
) -> list[Any]:
    return [_box(x0, y_mid - height / 2, x0 + width, y_mid + height / 2), text, 0.99]


def _jpeg_with_orientation(size: tuple[int, int], orientation: int | None) -> bytes:
    image = Image.new("RGB", size, "white")
    output = io.BytesIO()
    if orientation is None:
        image.save(output, format="JPEG")
    else:
        exif = Image.Exif()
        exif[274] = orientation
        image.save(output, format="JPEG", exif=exif)
    return output.getvalue()


def _capture_sizes(monkeypatch) -> list[tuple[int, int]]:
    sizes: list[tuple[int, int]] = []

    def fake_recognize(self: LocalOcrAdapter, image: Image.Image) -> str:
        sizes.append((image.width, image.height))
        self._used_ocr = True
        return ""

    monkeypatch.setattr(LocalOcrAdapter, "_recognize", fake_recognize)
    return sizes


def test_image_with_exif_rotation_is_transposed_before_ocr(monkeypatch) -> None:
    sizes = _capture_sizes(monkeypatch)
    payload = _jpeg_with_orientation((200, 120), orientation=6)

    LocalOcrAdapter().extract_text(payload, "image/jpeg")

    assert sizes == [(120, 200)]


def test_image_with_exif_180_keeps_dimensions(monkeypatch) -> None:
    sizes = _capture_sizes(monkeypatch)
    payload = _jpeg_with_orientation((200, 120), orientation=3)

    LocalOcrAdapter().extract_text(payload, "image/jpeg")

    assert sizes == [(200, 120)]


def test_image_without_exif_orientation_is_untouched(monkeypatch) -> None:
    sizes = _capture_sizes(monkeypatch)
    payload = _jpeg_with_orientation((200, 120), orientation=None)

    LocalOcrAdapter().extract_text(payload, "image/jpeg")

    assert sizes == [(200, 120)]


def test_reconstruct_keeps_two_column_pair_when_value_box_is_taller() -> None:
    items = [
        _token("Fecha de Emision:", x0=20, y_mid=100, width=180, height=12),
        _token("2026-06-03", x0=400, y_mid=108, width=120, height=30),
        _token("Moneda:", x0=20, y_mid=145, width=80, height=12),
    ]

    assert reconstruct_ocr_lines(items).splitlines() == [
        "Fecha de Emision: 2026-06-03",
        "Moneda:",
    ]


def test_reconstruct_never_merges_vertically_separated_rows() -> None:
    items = [
        _token("RUC", x0=20, y_mid=100, height=12),
        _token(RUC_EMISOR, x0=120, y_mid=100, height=12),
        _token("Total", x0=20, y_mid=140, height=12),
        _token("118.00", x0=120, y_mid=140, height=12),
    ]

    assert reconstruct_ocr_lines(items).splitlines() == [
        f"RUC {RUC_EMISOR}",
        "Total 118.00",
    ]


def test_reconstruct_orders_left_to_right_inside_a_two_column_row() -> None:
    items = [
        _token("2026-06-03", x0=420, y_mid=100, width=120, height=18),
        _token("Fecha de Emision:", x0=20, y_mid=104, width=180, height=12),
    ]

    assert reconstruct_ocr_lines(items) == "Fecha de Emision: 2026-06-03"


def test_reconstructed_a4_header_feeds_parser_with_date_and_currency() -> None:
    items = [
        _token("FACTURA ELECTRONICA", x0=20, y_mid=40, width=220),
        _token("RUC:", x0=20, y_mid=70, width=40),
        _token(RUC_EMISOR, x0=120, y_mid=70, width=110),
        _token("F. Emision:", x0=20, y_mid=100, width=130, height=12),
        _token("07/12/2026", x0=400, y_mid=108, width=120, height=30),
        _token("Moneda:", x0=20, y_mid=140, width=70, height=12),
        _token("SOL", x0=400, y_mid=148, width=40, height=30),
        _token("Serie F001-00000999", x0=20, y_mid=180, width=180),
        _token("Total:", x0=20, y_mid=210, width=50),
        _token("118.00", x0=120, y_mid=210, width=60),
    ]

    receipt = classify_receipt(reconstruct_ocr_lines(items))

    assert receipt.receipt_number == "F001-00000999"
    assert receipt.issue_date == date(2026, 12, 7)
    assert receipt.currency == "PEN"
