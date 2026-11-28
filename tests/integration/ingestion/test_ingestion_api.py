from __future__ import annotations

import hashlib
import io
import os
import tempfile
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw

from app.adapters.db.models import Document
from app.adapters.storage import local_quota
from app.adapters.storage.local_quota import MIN_QUOTA_BYTES, LocalQuotaStorageAdapter
from app.modules.ingestion import multipart
from conftest import StaticOcrAdapter


def _headers(api, user_id: str = "admin-test") -> dict[str, str]:
    return api.auth(user_id)


def _pdf_bytes(pages: int = 1) -> bytes:
    document = pymupdf.open()
    for _ in range(pages):
        document.new_page()
    payload = document.tobytes()
    document.close()
    return payload


def _padded_pdf(size_bytes: int) -> bytes:
    """PDF válido con bytes de relleno detrás de ``%%EOF`` para probar el límite."""

    payload = _pdf_bytes()
    padding = size_bytes - len(payload) - 1
    if padding < 0:
        raise ValueError("requested size is smaller than the base PDF")
    return payload + b"\n" + b"A" * padding


def _png_bytes(size: tuple[int, int] = (8, 8)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, (12, 30, 80)).save(buffer, format="PNG")
    return buffer.getvalue()


def _upload(
    api,
    *,
    name: str = "lease.pdf",
    content: bytes | None = None,
    profile: str = "invoice",
    user: str = "admin-test",
):
    return api.client.post(
        "/api/v1/documents",
        headers=_headers(api, user),
        data={"profile_id": profile, "title": "Lease"},
        files={
            "file": (
                name,
                content if content is not None else _pdf_bytes(),
                "application/octet-stream",
            )
        },
    )


def _get_document(api, document_id: str) -> Document | None:
    with api.sessions() as session:
        return session.get(Document, document_id)


def _assert_upload_staging_released(api) -> None:
    root_key = os.path.normcase(str(api.storage_root.resolve()))
    assert not local_quota._ROOT_UPLOAD_RESERVATIONS.get(root_key)
    assert not list((api.storage_root / ".incoming").glob(".doclenz-upload-*.part"))


def _iter_routes(router):
    for route in router.routes:
        nested = getattr(route, "original_router", None)
        if nested is not None:
            yield from _iter_routes(nested)
        else:
            yield route


def _first_matching_delete_endpoint(app, path: str):
    for route in _iter_routes(app):
        route_path = getattr(route, "path", None)
        if (
            route_path
            and path.endswith(route_path)
            and "DELETE" in getattr(route, "methods", set())
        ):
            return route.endpoint
    raise AssertionError("Expected public DELETE route is not registered")


def test_admin_upload_persists_original_and_document_metadata(f02_api) -> None:
    payload = _pdf_bytes(2)
    response = _upload(f02_api, content=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["detected_format"] == "pdf"
    row = _get_document(f02_api, body["id"])
    assert row is not None
    settings_response = f02_api.client.get("/api/v1/settings/system", headers=_headers(f02_api))
    assert Path(settings_response.json()["storage_path"]) == f02_api.storage_root
    assert row.sha256 == hashlib.sha256(payload).hexdigest()
    saved = (f02_api.storage_root / row.storage_rel_path).read_bytes()
    assert saved == payload, (
        f"stored={len(saved)} bytes expected={len(payload)}; "
        f"stored_prefix={saved[:24]!r} stored_suffix={saved[-48:]!r}"
    )
    assert body["size_bytes"] == len(payload)


def test_user_can_upload_shared_document(f02_api) -> None:
    response = _upload(f02_api, name="factura.pdf", user="user-test")

    assert response.status_code == 201
    assert response.json()["uploaded_by"] == "user-test"


def test_text_formats_are_rejected_with_415(f02_api) -> None:
    for extension in ("txt", "md"):
        response = _upload(
            f02_api, name=f"note.{extension}", content=b"contenido de texto\n"
        )

        assert response.status_code == 415
        assert response.json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"


def test_large_multipart_upload_stages_only_under_storage_root(f02_api, monkeypatch) -> None:
    original_factory = multipart.NamedTemporaryFile
    staged_directories: list[Path] = []

    def confined_tempfile(*args, **kwargs):
        staged_directories.append(Path(kwargs["dir"]).resolve())
        return original_factory(*args, **kwargs)

    def reject_default_tempdir() -> str:
        raise AssertionError("multipart attempted to use the process temp directory")

    monkeypatch.setattr(multipart, "NamedTemporaryFile", confined_tempfile)
    monkeypatch.setattr(tempfile, "gettempdir", reject_default_tempdir)
    payload = _padded_pdf(2 * 1024 * 1024)

    response = _upload(f02_api, name="large.pdf", content=payload)

    assert response.status_code == 201
    assert staged_directories == [(f02_api.storage_root / ".incoming").resolve()]
    _assert_upload_staging_released(f02_api)


def test_upload_reserves_quota_before_staging_and_releases_on_rejection(
    f02_api, monkeypatch
) -> None:
    from app.modules.ingestion import routes as ingestion_routes

    storage = LocalQuotaStorageAdapter(
        f02_api.storage_root,
        quota_bytes=MIN_QUOTA_BYTES,
        reserve_bytes=0,
        used_bytes_provider=lambda: MIN_QUOTA_BYTES,
    )
    monkeypatch.setattr(ingestion_routes, "_storage_adapter", lambda _row: storage)

    response = _upload(f02_api, name="note.pdf")

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "STORAGE_QUOTA_EXCEEDED"
    _assert_upload_staging_released(f02_api)


def test_upload_rejects_pdf_extension_with_png_signature(f02_api) -> None:
    response = _upload(f02_api, name="invoice.pdf", content=_png_bytes())

    assert response.status_code == 415
    assert response.json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"


def test_upload_rejects_unknown_media_type(f02_api) -> None:
    response = _upload(f02_api, name="payload.zip", content=b"PK\x03\x04unsafe")

    assert response.status_code == 415
    assert response.json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"


def test_upload_ignores_legacy_profile_and_rejects_unknown_form_field(f02_api) -> None:
    legacy = _upload(f02_api, profile="missing-profile")
    assert legacy.status_code == 201
    assert legacy.json()["profile_id"] == "factura"

    response = f02_api.client.post(
        "/api/v1/documents",
        headers=_headers(f02_api),
        data={"receipt_type": "boleta"},
        files={"file": ("factura.pdf", _pdf_bytes(), "application/pdf")},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_FORM_FIELD"


def test_upload_requires_authentication(f02_api) -> None:
    response = f02_api.client.post(
        "/api/v1/documents",
        data={"profile_id": "invoice"},
        files={"file": ("lease.pdf", _pdf_bytes(), "application/pdf")},
    )

    assert response.status_code == 401


def test_get_document_returns_detail_for_authenticated_team_member(f02_api) -> None:
    created = _upload(f02_api)
    assert created.status_code == 201

    response = f02_api.client.get(
        f"/api/v1/documents/{created.json()['id']}",
        headers=_headers(f02_api, "user-test"),
    )

    assert response.status_code == 200
    assert response.json()["id"] == created.json()["id"]
    assert response.json()["receipt"]["receipt_type"] == "factura"
    assert response.json()["receipt"]["receipt_number"] == "F001-00012345"
    assert response.json()["receipt"]["items"]


def test_download_is_attachment_and_sanitizes_filename(f02_api) -> None:
    payload = _pdf_bytes()
    created = _upload(f02_api, name="../../secret\r\n.pdf", content=payload)
    assert created.status_code == 201

    response = f02_api.client.get(
        f"/api/v1/documents/{created.json()['id']}/download", headers=_headers(f02_api)
    )

    assert response.status_code == 200
    assert response.content == payload
    assert response.headers["content-disposition"].startswith("attachment;")
    assert ".." not in response.headers["content-disposition"]
    assert "\r" not in response.headers["content-disposition"]
    assert response.headers["x-content-type-options"] == "nosniff"


def test_user_cannot_download_missing_or_unauthenticated_document(f02_api) -> None:
    response = f02_api.client.get("/api/v1/documents/missing/download")

    assert response.status_code == 401


def test_admin_deletes_any_document_and_releases_storage(f02_api, monkeypatch) -> None:
    created = _upload(f02_api, user="user-test")
    assert created.status_code == 201
    row = _get_document(f02_api, created.json()["id"])
    assert row is not None
    path = f02_api.storage_root / row.storage_rel_path
    assert path.is_file()
    from app.modules.ingestion import routes as ingestion_routes

    delete_calls: list[tuple[bool, bool, bool, bool]] = []
    original_delete = ingestion_routes.LocalQuotaStorageAdapter.delete

    def observe_delete(adapter, object_key: str) -> bool:
        result = original_delete(adapter, object_key)
        delete_calls.append(
            (
                adapter.root == f02_api.storage_root,
                object_key == row.storage_rel_path,
                result,
                (adapter.root / object_key).exists(),
            )
        )
        return result

    monkeypatch.setattr(ingestion_routes.LocalQuotaStorageAdapter, "delete", observe_delete)
    first_delete = _first_matching_delete_endpoint(
        f02_api.client.app, "/api/v1/documents/{document_id}"
    )
    assert first_delete.__module__ == ingestion_routes.__name__

    deleted = f02_api.client.delete(f"/api/v1/documents/{row.id}", headers=_headers(f02_api))

    assert deleted.status_code == 204
    assert delete_calls == [(True, True, True, False)]
    assert not path.exists()
    assert _get_document(f02_api, row.id) is None


def test_user_can_delete_own_document_and_release_storage(f02_api) -> None:
    created = _upload(f02_api, user="user-test")
    assert created.status_code == 201
    row = _get_document(f02_api, created.json()["id"])
    assert row is not None
    path = f02_api.storage_root / row.storage_rel_path

    deleted = f02_api.client.delete(
        f"/api/v1/documents/{row.id}", headers=_headers(f02_api, "user-test")
    )

    assert deleted.status_code == 204
    assert not path.exists()
    assert _get_document(f02_api, row.id) is None


def test_delete_commit_failure_restores_original_and_keeps_database_row(
    f02_api, monkeypatch
) -> None:
    from sqlalchemy.orm import Session

    payload = _pdf_bytes()
    created = _upload(f02_api, name="receipt.pdf", content=payload)
    assert created.status_code == 201
    row = _get_document(f02_api, created.json()["id"])
    assert row is not None
    path = f02_api.storage_root / row.storage_rel_path
    assert path.read_bytes() == payload
    original_commit = Session.commit

    def fail_commit_after_storage_delete(session) -> None:
        if not path.exists():
            raise RuntimeError("injected commit failure after storage delete")
        original_commit(session)

    monkeypatch.setattr(Session, "commit", fail_commit_after_storage_delete)
    f02_api.client.raise_server_exceptions = False

    response = f02_api.client.delete(f"/api/v1/documents/{row.id}", headers=_headers(f02_api))

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "DOCUMENT_DELETE_FAILED"
    assert _get_document(f02_api, row.id) is not None
    assert path.read_bytes() == payload
    storage = LocalQuotaStorageAdapter(
        f02_api.storage_root,
        quota_bytes=MIN_QUOTA_BYTES,
        reserve_bytes=0,
    )
    assert storage.metrics().used_bytes == len(payload)


def test_delete_commit_and_storage_recovery_failure_is_reported(f02_api, monkeypatch) -> None:
    from sqlalchemy.orm import Session

    created = _upload(f02_api, name="receipt.pdf", content=_pdf_bytes())
    assert created.status_code == 201
    row = _get_document(f02_api, created.json()["id"])
    assert row is not None
    path = f02_api.storage_root / row.storage_rel_path
    original_commit = Session.commit
    original_store = LocalQuotaStorageAdapter.store

    def fail_commit_after_storage_delete(session) -> None:
        if not path.exists():
            raise RuntimeError("injected commit failure after storage delete")
        original_commit(session)

    def fail_restore(adapter, content: bytes, media_type: str, object_key: str):
        if object_key == row.storage_rel_path and not path.exists():
            raise OSError("injected storage restoration failure")
        return original_store(adapter, content, media_type, object_key)

    monkeypatch.setattr(Session, "commit", fail_commit_after_storage_delete)
    monkeypatch.setattr(LocalQuotaStorageAdapter, "store", fail_restore)
    f02_api.client.raise_server_exceptions = False

    response = f02_api.client.delete(f"/api/v1/documents/{row.id}", headers=_headers(f02_api))

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "DOCUMENT_DELETE_RECOVERY_FAILED"
    assert _get_document(f02_api, row.id) is not None
    assert not path.exists()


def test_user_cannot_delete_another_users_document(f02_api) -> None:
    created = _upload(f02_api, user="admin-test")
    assert created.status_code == 201
    row = _get_document(f02_api, created.json()["id"])
    assert row is not None
    path = f02_api.storage_root / row.storage_rel_path

    denied = f02_api.client.delete(
        f"/api/v1/documents/{row.id}", headers=_headers(f02_api, "user-test")
    )

    assert denied.status_code == 403
    assert path.is_file()
    assert _get_document(f02_api, row.id) is not None


def _write_ascii_file(path: Path, size_bytes: int) -> None:
    chunk = b"A" * 1_000_000
    with path.open("wb") as stream:
        remaining = size_bytes
        while remaining:
            data = chunk[: min(remaining, len(chunk))]
            stream.write(data)
            remaining -= len(data)


def test_upload_rejects_file_over_decimal_50_mb_limit(f02_api, tmp_path: Path) -> None:
    oversized = tmp_path / "oversized.txt"
    _write_ascii_file(oversized, 50_000_001)

    with oversized.open("rb") as stream:
        response = f02_api.client.post(
            "/api/v1/documents",
            headers=_headers(f02_api),
            data={"profile_id": "invoice"},
            files={"file": ("oversized.txt", stream, "text/plain")},
        )

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "FILE_TOO_LARGE"
    _assert_upload_staging_released(f02_api)


def test_upload_accepts_file_at_decimal_50_mb_limit(f02_api, tmp_path: Path) -> None:
    maximum = tmp_path / "maximum.pdf"
    maximum.write_bytes(_padded_pdf(50_000_000))

    with maximum.open("rb") as stream:
        response = f02_api.client.post(
            "/api/v1/documents",
            headers=_headers(f02_api),
            data={"profile_id": "factura"},
            files={"file": ("maximum.pdf", stream, "application/pdf")},
        )

    assert response.status_code == 201
    assert response.json()["size_bytes"] == 50_000_000
    assert response.json()["detected_format"] == "pdf"


def test_delete_unknown_document_returns_not_found(f02_api) -> None:
    response = f02_api.client.delete("/api/v1/documents/missing", headers=_headers(f02_api))

    assert response.status_code == 404


def test_receipt_upload_persists_pages_chunks_offsets_and_fts5(f02_api) -> None:
    text = (
        "FACTURA ELECTRÓNICA\nSuiza Labs: atención a niño y revisión documental.\n"
        "RUC: 20123456786\nSerie F001-00012345\nFecha: 14/05/2026\nTotal: 118.00\n"
    ) * 3
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=text)
    response = _upload(f02_api, name="factura.pdf")

    assert response.status_code == 201
    body = response.json()
    assert body["ocr_status"] == "ready"
    assert body["pages"][0]["extracted_text"] == text
    assert len(body["chunks"]) >= 2
    for chunk in body["chunks"]:
        if chunk["chunk_index"] == 1_000_000:
            continue
        assert text[chunk["char_start"] : chunk["char_end"]] == chunk["content"]
    with f02_api.sessions() as session:
        hits = (
            session.connection()
            .exec_driver_sql(
                "SELECT content FROM document_chunks_fts WHERE document_chunks_fts MATCH ?",
                ('"Suiza"',),
            )
            .all()
        )
    assert hits
    assert any("Suiza" in hit[0] for hit in hits)


def test_health_stays_available_without_eager_ocr_model_load(f02_api) -> None:
    import subprocess
    import sys

    code = (
        "import sys; from fastapi.testclient import TestClient; "
        "from app.main import app; response = TestClient(app).get('/api/v1/health'); "
        "assert response.status_code == 200; "
        "assert 'rapidocr_onnxruntime' not in sys.modules"
    )
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(Path(__file__).resolve().parents[3] / "backend")
    completed = subprocess.run(
        [sys.executable, "-c", code],
        cwd=Path(__file__).resolve().parents[3],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr


def _ocr_png_bytes() -> bytes:
    image = Image.new("RGB", (1600, 300), "white")
    ImageDraw.Draw(image).text(
        (40, 80), "Suiza Labs: atenci\u00f3n, ni\u00f1o y factura", fill="black"
    )
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def test_scanned_image_upload_persists_ocr_text_and_fts5(f02_api) -> None:
    text = (
        "BOLETA DE VENTA ELECTRÓNICA\nSuiza Labs: atención, niño y cuaderno.\n"
        "RUC: 20123456786\nSerie B002-00000077\nFecha: 14/05/2026\nTotal: 59.00\n"
    )
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=text)
    response = _upload(f02_api, name="scan.png", content=_ocr_png_bytes())

    assert response.status_code == 201
    body = response.json()
    assert body["ocr_status"] == "ready"
    assert len(body["pages"]) == 1
    extracted = body["pages"][0]["extracted_text"]
    assert "Suiza" in extracted
    assert body["receipt"]["receipt_type"] == "boleta"
    assert body["chunks"]
    with f02_api.sessions() as session:
        rows = (
            session.connection()
            .exec_driver_sql(
                "SELECT content FROM document_chunks_fts WHERE document_chunks_fts MATCH ?",
                ('"Suiza Labs"',),
            )
            .all()
        )
    assert any("Suiza" in row[0] for row in rows)


def test_digital_multipage_pdf_upload_persists_page_text_and_chunks(f02_api) -> None:
    document = pymupdf.open()
    for value in ("Suiza Labs - pagina uno", "Pagina dos: contrato vigente"):
        page = document.new_page()
        page.insert_text((72, 72), value)
    payload = document.tobytes()
    document.close()

    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(
        text="FACTURA ELECTRÓNICA Suiza Labs RUC 20123456786 Serie F001-00012345 Total 118.00",
        pages=2,
    )
    response = _upload(f02_api, content=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["ocr_status"] == "ready"
    assert [page["page_number"] for page in body["pages"]] == [1, 2]
    assert "Suiza Labs" in body["pages"][0]["extracted_text"]
    assert len(body["chunks"]) >= 2
