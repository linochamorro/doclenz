"""IMP23-T01 (CA-02): ModelProvisionError responde 503 OCR_MODEL_UNAVAILABLE."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import pymupdf
import pytest
from app.adapters.db.models import Document
from app.adapters.ocr.local_ocr import LocalOcrAdapter
from app.adapters.ocr.model_assets import (
    PPOCRV6_DICTIONARY_FILENAME,
    PPOCRV6_MODEL_FILENAME,
    ModelProvisionError,
)
from app.ports import OcrPage
from conftest import StaticOcrAdapter
from PIL import Image, ImageDraw

PROJECT_ROOT = Path(__file__).resolve().parents[3]
_OCR_MODELS_DIR = PROJECT_ROOT / "data" / "models" / "ocr"
_REAL_OCR_READY = all(
    (_OCR_MODELS_DIR / name).is_file()
    for name in (PPOCRV6_MODEL_FILENAME, PPOCRV6_DICTIONARY_FILENAME)
)


class _MissingModelOcrAdapter:
    """Simula un runtime sin modelos PP-OCRv6 aprovisionados."""

    ocr_used = False

    def extract_text(self, content: bytes, media_type: str) -> Sequence[OcrPage]:
        del content, media_type
        raise ModelProvisionError("approved PP-OCRv6 model is not provisioned at hidden-root")


class _BoomOcrAdapter:
    """Simula un fallo inesperado de OCR que sigue siendo UNREADABLE_RECEIPT."""

    ocr_used = False

    def extract_text(self, content: bytes, media_type: str) -> Sequence[OcrPage]:
        del content, media_type
        raise RuntimeError("synthetic unexpected OCR failure")


def _png_bytes() -> bytes:
    image = Image.new("RGB", (900, 260), "white")
    ImageDraw.Draw(image).text((24, 80), "BOLETA DE VENTA  B001-00000077", fill="black")
    output = __import__("io").BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def _pdf_bytes() -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "Comprobante sintético de prueba")
    payload = document.tobytes()
    document.close()
    return payload


def _documents(api) -> list[Document]:
    with api.sessions() as session:
        return list(session.query(Document).all())


def _assert_ocr_unavailable(response) -> None:
    assert response.status_code == 503, response.text
    assert response.headers["content-type"].startswith("application/json")
    assert response.json() == {"error": {"code": "OCR_MODEL_UNAVAILABLE"}}
    assert "approved" not in response.text
    assert "hidden-root" not in response.text
    assert "Traceback" not in response.text


def test_upload_image_without_ocr_models_returns_503_without_persisting(f02_api) -> None:
    f02_api.client.app.state.receipt_ocr_adapter = _MissingModelOcrAdapter()

    response = f02_api.client.post(
        "/api/v1/documents",
        headers=f02_api.auth("admin-test"),
        files={"file": ("boleta.png", _png_bytes(), "image/png")},
    )

    _assert_ocr_unavailable(response)
    assert _documents(f02_api) == []
    assert not list((f02_api.storage_root).glob("*.png"))


def test_reextract_without_ocr_models_returns_503_and_keeps_data(f02_api) -> None:
    created = f02_api.client.post(
        "/api/v1/documents",
        headers=f02_api.auth("admin-test"),
        files={"file": ("boleta.png", _png_bytes(), "image/png")},
    )
    assert created.status_code == 201, created.text
    document_id = created.json()["id"]
    f02_api.client.app.state.receipt_ocr_adapter = _MissingModelOcrAdapter()

    response = f02_api.client.post(
        f"/api/v1/documents/{document_id}/reextract",
        headers=f02_api.auth("admin-test"),
    )

    _assert_ocr_unavailable(response)
    assert [row.id for row in _documents(f02_api)] == [document_id]


def test_import_folder_without_ocr_models_returns_503(f02_api) -> None:
    (f02_api.folder_root / "boleta.png").write_bytes(_png_bytes())
    f02_api.client.app.state.receipt_ocr_adapter = _MissingModelOcrAdapter()

    response = f02_api.client.post(
        "/api/v1/documents/import-folder",
        headers=f02_api.auth("admin-test"),
        json={"folder_path": str(f02_api.folder_root)},
    )

    _assert_ocr_unavailable(response)
    assert _documents(f02_api) == []


def test_import_folder_stream_emits_model_unavailable_error_event(f02_api) -> None:
    (f02_api.folder_root / "boleta.png").write_bytes(_png_bytes())
    f02_api.client.app.state.receipt_ocr_adapter = _MissingModelOcrAdapter()

    response = f02_api.client.post(
        "/api/v1/documents/import-folder" + "/stream",
        headers=f02_api.auth("admin-test"),
        json={"folder_path": str(f02_api.folder_root)},
    )

    assert response.status_code == 200, response.text
    events = [json.loads(line) for line in response.text.splitlines() if line.strip()]
    assert {"type": "error", "code": "OCR_MODEL_UNAVAILABLE"} in events
    assert all(event.get("code") != "IMPORT_STREAM_FAILED" for event in events)
    assert "UNREADABLE_RECEIPT" not in response.text
    assert "approved" not in response.text
    assert "hidden-root" not in response.text
    assert _documents(f02_api) == []
    assert not list((f02_api.storage_root).glob("*.png"))


def test_import_batch_without_ocr_models_returns_503(f02_api) -> None:
    f02_api.client.app.state.receipt_ocr_adapter = _MissingModelOcrAdapter()

    response = f02_api.client.post(
        "/api/v1/documents/import-batch",
        headers=f02_api.auth("admin-test"),
        files={"files": ("boleta.png", _png_bytes(), "image/png")},
    )

    _assert_ocr_unavailable(response)
    assert _documents(f02_api) == []


def test_unexpected_ocr_failure_still_returns_unreadable_receipt(f02_api) -> None:
    f02_api.client.app.state.receipt_ocr_adapter = _BoomOcrAdapter()

    response = f02_api.client.post(
        "/api/v1/documents",
        headers=f02_api.auth("admin-test"),
        files={"file": ("boleta.png", _png_bytes(), "image/png")},
    )

    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "UNREADABLE_RECEIPT"


def test_import_folder_real_ocr_boleta_still_works_with_static_receipt(f02_api) -> None:
    (f02_api.folder_root / "boleta.pdf").write_bytes(_pdf_bytes())
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter()

    response = f02_api.client.post(
        "/api/v1/documents/import-folder",
        headers=f02_api.auth("admin-test"),
        json={"folder_path": str(f02_api.folder_root)},
    )

    assert response.status_code == 200, response.text
    assert response.json()["imported"] == 1


@pytest.mark.skipif(
    not _REAL_OCR_READY,
    reason="Modelos OCR locales del repo no disponibles; cubierto por prueba real en IMP23-T03",
)
def test_real_local_ocr_png_boleta_returns_201_and_classifies_boleta(f02_api) -> None:
    source = pymupdf.open()
    page = source.new_page(width=1400, height=900)
    lines = [
        "BOLETA DE VENTA ELECTRONICA",
        "RUC: 20123456786",
        "RAZON SOCIAL: Inversiones Nandu S.A.C.",
        "Fecha de emision: 2026-05-14",
        "Serie  B001-00000077",
        "Subtotal: 100.00",
        "IGV: 18.00",
        "Total: 118.00",
    ]
    for index, line in enumerate(lines):
        page.insert_text((40, 60 + index * 70), line, fontname="helv", fontsize=30)
    png = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False).tobytes("png")
    source.close()
    f02_api.client.app.state.receipt_ocr_adapter = LocalOcrAdapter()

    response = f02_api.client.post(
        "/api/v1/documents",
        headers=f02_api.auth("admin-test"),
        files={"file": ("boleta_real.png", png, "image/png")},
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["profile_id"] == "boleta"
    assert body["receipt"] is not None
    assert body["receipt"]["receipt_type"] == "boleta"
    assert body["ocr_engine"] == "RapidOCR ONNX CPU"
