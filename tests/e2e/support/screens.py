"""Real screenshot capture and legibility verification for CA-10."""

from __future__ import annotations

import struct
from pathlib import Path
from typing import Any

MIN_BYTES = 2_500
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        raise AssertionError("captura no es un PNG válido")
    if data[12:16] != b"IHDR":
        raise AssertionError("PNG sin cabecera IHDR")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def capture(page: Any, destination: Path, *, min_bytes: int = MIN_BYTES) -> dict[str, Any]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(destination), full_page=False, animations="disabled")
    size = destination.stat().st_size
    width, height = _png_size(destination)
    if size < min_bytes:
        raise AssertionError(f"PNG demasiado pequeño para ser legible: {size} bytes")
    if width < 640 or height < 480:
        raise AssertionError(f"PNG con dimensiones sospechosas: {width}x{height}")
    return {
        "file": destination.name,
        "bytes": size,
        "width": width,
        "height": height,
        "readable": True,
    }
