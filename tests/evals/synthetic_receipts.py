"""Generadores en memoria de fixtures binarios sintéticos de Evals.

Sin ficheros en disco, sin rutas del host y sin datos reales: el ticket térmico
se renderiza a PNG y los demás layouts a PDF con capa de texto para verificar
el orden de lectura visual.
"""

from __future__ import annotations

import io

import pymupdf
from PIL import Image, ImageDraw, ImageFont

from app.modules.evals.dataset import (
    A4_SUNAT_SOL,
    OSE_EFACT,
    RETAIL_BH37,
    THERMAL_POS,
)


def _ascii_lines(text: str) -> list[str]:
    return [line.encode("ascii", "replace").decode("ascii") for line in text.splitlines()]


def render_thermal_png(text: str = THERMAL_POS) -> bytes:
    """Ticket térmico sintético en PNG (con ruido visual de líneas cortas)."""

    lines = _ascii_lines(text)
    image = Image.new("RGB", (900, 60 + 18 * len(lines)), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=14)
    for index, line in enumerate(lines):
        draw.text((24, 20 + index * 18), line, fill="black", font=font)
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def render_layout_pdf(text: str) -> bytes:
    """PDF sintético con capa de texto y líneas en posiciones visuales fijas."""

    # WinAnsi/PDF soporta tildes y ñ: conservarlos para verificar la extracción.
    lines = [line.encode("latin-1", "replace").decode("latin-1") for line in text.splitlines()]
    document = pymupdf.open()
    page = document.new_page(width=595, height=842)
    for index, line in enumerate(lines):
        page.insert_text((40, 36 + index * 15), line, fontsize=9)
    payload = document.tobytes()
    document.close()
    return payload


SYNTHETIC_BINARY_FIXTURES = {
    "thermal": render_thermal_png(THERMAL_POS),
    "ose": render_layout_pdf(OSE_EFACT),
    "retail": render_layout_pdf(RETAIL_BH37),
    "a4": render_layout_pdf(A4_SUNAT_SOL),
}


__all__ = ["SYNTHETIC_BINARY_FIXTURES", "render_layout_pdf", "render_thermal_png"]
