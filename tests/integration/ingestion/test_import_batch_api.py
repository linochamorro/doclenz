"""IMP6/CA-02: `POST /api/v1/documents/import-batch` multipart en modo draft."""

from __future__ import annotations

import io
from pathlib import Path

import pymupdf
from PIL import Image

from app.adapters.db.models import Document
from app.modules.ingestion.folder_import import ImportLimits
from app.ports import OcrPage

_SYNTHETIC_RECEIPT = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Inversiones Ñandú S.A.C.
Fecha de emisión: 2026-05-14
Serie F001-00012345
Subtotal: 100.00
IGV: 18.00
Total: 118.00
1 UNI Servicio de consultoría 100.00 100.00
"""


class StaticOcrAdapter:
    """OCR determinista de prueba, independiente del modelo ONNX."""

    def __init__(self, text: str = _SYNTHETIC_RECEIPT) -> None:
        self.text = text
        self.ocr_used = False

    def extract_text(self, content: bytes, media_type: str) -> list[OcrPage]:
        del content, media_type
        return [OcrPage(page_number=1, text=self.text)]


def _pdf_bytes(text: str = "Suiza Labs importada por lote") -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    payload = document.tobytes()
    document.close()
    return payload


def _png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), (20, 40, 90)).save(buffer, format="PNG")
    return buffer.getvalue()


def _batch(api, *, files: list[tuple[str, bytes, str]], user: str = "admin-test", **form):
    data = {key: str(value) for key, value in form.items()}
    return api.client.post(
        "/api/v1/documents/import-batch",
        headers=api.auth(user),
        files=[("files", item) for item in files],
        data=data,
    )


def _documents(api) -> list[Document]:
    with api.sessions() as session:
        return list(session.query(Document).all())


def test_batch_imports_multiple_files_as_drafts(f02_api) -> None:
    response = _batch(
        f02_api,
        files=[
            ("factura.pdf", _pdf_bytes(), "application/pdf"),
            ("boleta.png", _png_bytes(), "image/png"),
        ],
    )

    assert response.status_code == 200
    body = response.json()
    assert body["imported"] == 2
    assert isinstance(body["batch_id"], str) and body["batch_id"]
    assert len(body["document_ids"]) == 2
    assert body["document_ids"] == body["imported_documents"]
    assert {item["name"] for item in body["imported_items"]} == {"factura.pdf", "boleta.png"}
    assert body["skipped"] == []
    assert body["failed"] == []

    documents = _documents(f02_api)
    assert len(documents) == 2
    assert {document.review_status for document in documents} == {"draft"}
    assert {document.uploaded_by for document in documents} == {"admin-test"}

    detail = f02_api.client.get(
        f"/api/v1/documents/{body['document_ids'][0]}", headers=f02_api.auth("admin-test")
    )
    assert detail.status_code == 200
    assert detail.json()["review_status"] == "draft"
    assert detail.json()["receipt"]["receipt_type"] == "factura"


def test_batch_forces_draft_even_if_client_sends_false(f02_api) -> None:
    response = _batch(
        f02_api,
        files=[("factura.pdf", _pdf_bytes(), "application/pdf")],
        as_draft="false",
    )

    assert response.status_code == 200
    assert response.json()["imported"] == 1
    assert _documents(f02_api)[0].review_status == "draft"


def test_batch_skips_unsupported_types_with_clear_reason(f02_api) -> None:
    response = _batch(
        f02_api,
        files=[
            ("nota.txt", b"hola", "text/plain"),
            ("animacion.gif", b"GIF89a", "image/gif"),
            ("programa.exe", b"MZ", "application/octet-stream"),
            ("factura.pdf", _pdf_bytes(), "application/pdf"),
        ],
    )

    assert response.status_code == 200
    body = response.json()
    assert body["imported"] == 1
    assert [(item["name"], item["reason"]) for item in body["skipped"]] == [
        ("nota.txt", "UNSUPPORTED_EXTENSION"),
        ("animacion.gif", "UNSUPPORTED_EXTENSION"),
        ("programa.exe", "UNSUPPORTED_EXTENSION"),
    ]
    for item in body["skipped"]:
        assert "/" not in item["name"]
        assert "\\" not in item["name"]


def test_batch_reports_non_receipt_and_unreadable_per_file(f02_api) -> None:
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(
        text="Estimado señor, le escribo para confirmar nuestra reunión de trabajo."
    )
    not_receipt = _batch(
        f02_api,
        files=[("carta.pdf", _pdf_bytes(), "application/pdf")],
    )
    assert not_receipt.status_code == 200
    assert not_receipt.json()["failed"][0]["reason"] == "NOT_A_RECEIPT"

    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text="   ")
    unreadable = _batch(
        f02_api,
        files=[("borrosa.png", _png_bytes(), "image/png")],
    )
    assert unreadable.status_code == 200
    assert unreadable.json()["failed"][0]["reason"] == "UNREADABLE_RECEIPT"
    assert _documents(f02_api) == []


def test_batch_flags_files_with_invalid_magic_bytes(f02_api) -> None:
    response = _batch(
        f02_api,
        files=[("falsa.pdf", b"PK\x03\x04not a pdf", "application/pdf")],
    )

    assert response.status_code == 200
    assert response.json()["imported"] == 0
    assert response.json()["failed"][0]["reason"] == "UNSUPPORTED_MEDIA_TYPE"
    assert _documents(f02_api) == []


def test_batch_without_files_is_rejected(f02_api) -> None:
    response = f02_api.client.post(
        "/api/v1/documents/import-batch",
        headers=f02_api.auth("admin-test"),
        files={"as_draft": (None, "true")},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "NO_FILES"


def test_batch_file_count_limit_is_enforced(f02_api) -> None:
    f02_api.client.app.state.import_limits = ImportLimits(max_files=2)

    response = _batch(
        f02_api,
        files=[
            ("a.pdf", _pdf_bytes(), "application/pdf"),
            ("b.pdf", _pdf_bytes(), "application/pdf"),
            ("c.pdf", _pdf_bytes(), "application/pdf"),
        ],
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "TOO_MANY_FILES"
    assert _documents(f02_api) == []


def test_batch_total_size_limit_is_enforced(f02_api) -> None:
    f02_api.client.app.state.import_limits = ImportLimits(max_batch_bytes=10)

    response = _batch(
        f02_api,
        files=[
            ("a.pdf", _pdf_bytes(), "application/pdf"),
            ("b.pdf", _pdf_bytes(), "application/pdf"),
        ],
    )

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "BATCH_TOO_LARGE"
    assert _documents(f02_api) == []


def test_batch_requires_authentication(f02_api) -> None:
    response = f02_api.client.post(
        "/api/v1/documents/import-batch",
        files=[("files", ("a.pdf", _pdf_bytes(), "application/pdf"))],
    )

    assert response.status_code == 401


def test_batch_cookie_write_requires_allowed_origin(f02_api) -> None:
    token = f02_api.auth("admin-test")["Authorization"].split(" ", 1)[1]
    files = [("files", ("a.pdf", _pdf_bytes(), "application/pdf"))]

    without_origin = f02_api.client.post(
        "/api/v1/documents/import-batch",
        files=files,
        cookies={"doclenz_session": token},
    )
    with_origin = f02_api.client.post(
        "/api/v1/documents/import-batch",
        files=files,
        headers={"Origin": "http://127.0.0.1:5173"},
        cookies={"doclenz_session": token},
    )

    assert without_origin.status_code == 403
    assert without_origin.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert with_origin.status_code == 200
    assert with_origin.json()["imported"] == 1


def test_batch_response_never_echoes_server_paths(f02_api) -> None:
    response = _batch(
        f02_api,
        files=[("falsa.pdf", b"PK\x03\x04not a pdf", "application/pdf")],
    )

    payload = response.text
    assert str(Path(f02_api.storage_root)) not in payload
    assert "Traceback" not in payload
    assert "OSError" not in payload
