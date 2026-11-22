from __future__ import annotations

import io
import os
import shutil
import subprocess
from pathlib import Path

import pymupdf
import pytest
from PIL import Image

from app.adapters.db.models import Document
from app.modules.ingestion.folder_import import ImportLimits


def _make_directory_link(link: Path, target: Path) -> None:
    """Crea un symlink o, en Windows sin privilegios, una junction equivalente."""
    try:
        link.symlink_to(target, target_is_directory=True)
        return
    except OSError:
        pass
    if os.name == "nt":
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode == 0:
            return
    pytest.skip("no se pueden crear enlaces de directorio en este entorno")


def _remove_directory_link(link: Path) -> None:
    if link.is_symlink():
        link.unlink()
    elif link.is_junction():
        link.rmdir()


def _pdf_bytes(text: str = "Suiza Labs importada") -> bytes:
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


def _import(
    api,
    *,
    folder: Path | None = None,
    profile: str = "invoice",
    user: str = "admin-test",
    **extra,
):
    payload = {
        "folder_path": str(folder if folder is not None else api.folder_root),
        "profile_id": profile,
    }
    payload.update(extra)
    return api.client.post(
        "/api/v1/documents/import-folder", headers=api.auth(user), json=payload
    )


def _documents(api) -> list[Document]:
    with api.sessions() as session:
        return list(session.query(Document).all())


def test_admin_imports_mixed_folder_with_continue_on_error(f02_api) -> None:
    folder = f02_api.folder_root
    (folder / "a.txt").write_text("Suiza Labs: importación por lote", encoding="utf-8")
    (folder / "b.pdf").write_bytes(_pdf_bytes())
    (folder / "c.exe").write_bytes(b"binary payload")
    (folder / "d.pdf").write_bytes(_png_bytes())

    response = _import(f02_api, recursive=False)

    assert response.status_code == 200
    body = response.json()
    assert body["total_found"] == 4
    assert body["imported"] == 2
    assert len(body["imported_documents"]) == 2
    assert [(item["name"], item["reason"]) for item in body["skipped"]] == [
        ("c.exe", "UNSUPPORTED_EXTENSION")
    ]
    assert [(item["name"], item["reason"]) for item in body["failed"]] == [
        ("d.pdf", "UNSUPPORTED_MEDIA_TYPE")
    ]
    for item in [*body["skipped"], *body["failed"]]:
        assert "/" not in item["name"]
        assert "\\" not in item["name"]
        assert item["detail"] is None
    rows = _documents(f02_api)
    assert len(rows) == 2
    assert all(row.uploaded_by == "admin-test" for row in rows)
    with f02_api.sessions() as session:
        hits = (
            session.connection()
            .exec_driver_sql(
                "SELECT content FROM document_chunks_fts WHERE document_chunks_fts MATCH ?",
                ('"Suiza Labs"',),
            )
            .all()
        )
    assert hits


def test_user_can_import_and_owns_imported_documents(f02_api) -> None:
    (f02_api.folder_root / "note.txt").write_text("nota del usuario", encoding="utf-8")

    response = _import(f02_api, user="user-test")

    assert response.status_code == 200
    body = response.json()
    assert body["imported"] == 1
    assert _documents(f02_api)[0].uploaded_by == "user-test"
    detail = f02_api.client.get(
        f"/api/v1/documents/{body['imported_documents'][0]}", headers=f02_api.auth("user-test")
    )
    assert detail.json()["can_delete"] is True


def test_import_requires_authentication(f02_api) -> None:
    response = f02_api.client.post(
        "/api/v1/documents/import-folder",
        json={"folder_path": str(f02_api.folder_root), "profile_id": "invoice"},
    )

    assert response.status_code == 401


def test_missing_file_and_outside_allowlist_are_rejected(f02_api) -> None:
    plain = f02_api.folder_root / "file.txt"
    plain.write_bytes(b"x")

    as_file = _import(f02_api, folder=plain)
    test_root = f02_api.folder_root.parent
    outside = test_root.parent / ("outside-" + test_root.name)
    outside.mkdir()
    try:
        outside_root = _import(f02_api, folder=outside)
    finally:
        outside.rmdir()

    assert as_file.status_code == 422
    assert as_file.json()["error"]["code"] == "NOT_A_DIRECTORY"
    assert outside_root.status_code == 403
    assert outside_root.json()["error"]["code"] == "PATH_OUTSIDE_ALLOWED_ROOT"
    for response in (as_file, outside_root):
        assert str(f02_api.folder_root) not in response.text


def test_unc_device_and_protected_paths_are_rejected(f02_api) -> None:
    cases = {
        "\\\\" + "host" + "\\" + "share": "UNSUPPORTED_PATH_FORM",
        "\\\\" + "?" + "\\" + "C:" + "\\" + "data": "UNSUPPORTED_PATH_FORM",
        "C:relative": "UNSUPPORTED_PATH_FORM",
        "C:" + "\\" + "x" + ":" + "stream": "UNSUPPORTED_PATH_FORM",
        str(Path(f02_api.folder_root.anchor)): "PROTECTED_PATH",
    }

    for raw, expected_code in cases.items():
        response = _import(f02_api, folder=Path(raw))
        assert response.status_code in {403, 422}
        assert response.json()["error"]["code"] == expected_code
        assert response.text.count(":\\") == 0


def test_symlink_root_and_external_entry_are_rejected(f02_api) -> None:
    outside = f02_api.folder_root.parent / "symlink-target-folder"
    outside.mkdir()
    (outside / "secret.txt").write_bytes(b"secret")
    link = f02_api.folder_root.parent / "linked-folder"
    entry_link = f02_api.folder_root / "escape"
    try:
        _make_directory_link(link, outside)
        root_response = _import(f02_api, folder=link)
        assert root_response.status_code == 403
        assert root_response.json()["error"]["code"] == "SYMLINK_ESCAPE"

        (f02_api.folder_root / "valid.txt").write_text("ok", encoding="utf-8")
        _make_directory_link(entry_link, outside)
        entry_response = _import(f02_api)
        assert entry_response.status_code == 200
        assert entry_response.json()["imported"] == 1
        assert any(
            item["reason"] == "SYMLINK_ESCAPE" for item in entry_response.json()["failed"]
        )
    finally:
        _remove_directory_link(entry_link)
        _remove_directory_link(link)
        shutil.rmtree(outside)


def test_recursive_false_and_depth_limit_are_respected(f02_api) -> None:
    folder = f02_api.folder_root
    (folder / "top.txt").write_text("top", encoding="utf-8")
    nested = folder / "level1"
    nested.mkdir()
    (nested / "inside.txt").write_text("inside", encoding="utf-8")

    shallow = _import(f02_api)
    assert shallow.json()["imported"] == 1

    f02_api.client.app.state.import_limits = ImportLimits(max_depth=0)
    deep = _import(f02_api, recursive=True)
    assert deep.json()["imported"] == 1
    assert any(item["reason"] == "DEPTH_EXCEEDED" for item in deep.json()["skipped"])


def test_oversized_file_is_failed_without_importing(f02_api) -> None:
    oversized = f02_api.folder_root / "huge.txt"
    chunk = b"A" * 1_000_000
    with oversized.open("wb") as stream:
        remaining = 50_000_001
        while remaining:
            data = chunk[: min(remaining, len(chunk))]
            stream.write(data)
            remaining -= len(data)

    response = _import(f02_api)

    assert response.status_code == 200
    assert response.json()["imported"] == 0
    assert response.json()["failed"][0]["reason"] == "FILE_TOO_LARGE"
    assert _documents(f02_api) == []


def test_quota_exhaustion_stops_cleanly_without_orphans(f02_api, monkeypatch) -> None:
    from app.adapters.storage.local_quota import MIN_QUOTA_BYTES, LocalQuotaStorageAdapter
    from app.modules.ingestion import routes as ingestion_routes

    (f02_api.folder_root / "a.txt").write_text("a", encoding="utf-8")
    (f02_api.folder_root / "b.txt").write_text("b", encoding="utf-8")
    full = LocalQuotaStorageAdapter(
        f02_api.storage_root,
        quota_bytes=MIN_QUOTA_BYTES,
        reserve_bytes=0,
        used_bytes_provider=lambda: MIN_QUOTA_BYTES,
    )
    monkeypatch.setattr(ingestion_routes, "_storage_adapter", lambda _row: full)

    response = _import(f02_api)

    assert response.status_code == 200
    body = response.json()
    assert body["imported"] == 0
    assert body["failed"][0]["reason"] == "QUOTA_EXCEEDED"
    assert _documents(f02_api) == []
    assert not [path for path in f02_api.storage_root.iterdir() if path.is_file()]


def test_recovers_after_quota_is_released(f02_api, monkeypatch) -> None:
    from app.adapters.storage.local_quota import MIN_QUOTA_BYTES, LocalQuotaStorageAdapter
    from app.modules.ingestion import routes as ingestion_routes

    (f02_api.folder_root / "a.txt").write_text("recoverable", encoding="utf-8")
    usage = [MIN_QUOTA_BYTES]
    storage = LocalQuotaStorageAdapter(
        f02_api.storage_root,
        quota_bytes=MIN_QUOTA_BYTES,
        reserve_bytes=0,
        used_bytes_provider=lambda: usage[0],
    )
    monkeypatch.setattr(ingestion_routes, "_storage_adapter", lambda _row: storage)

    blocked = _import(f02_api)
    assert blocked.json()["failed"][0]["reason"] == "QUOTA_EXCEEDED"

    usage[0] = 0
    allowed = _import(f02_api)
    assert allowed.json()["imported"] == 1
    assert len(_documents(f02_api)) == 1


def test_request_rejects_identity_fields_and_missing_profile(f02_api) -> None:
    forged = f02_api.client.post(
        "/api/v1/documents/import-folder",
        headers=f02_api.auth("user-test"),
        json={
            "folder_path": str(f02_api.folder_root),
            "profile_id": "invoice",
            "uploaded_by": "admin-test",
        },
    )
    missing = f02_api.client.post(
        "/api/v1/documents/import-folder",
        headers=f02_api.auth("user-test"),
        json={"folder_path": str(f02_api.folder_root)},
    )

    assert forged.status_code == 422
    assert missing.status_code == 422


def test_cookie_write_requires_allowed_origin(f02_api) -> None:
    (f02_api.folder_root / "note.txt").write_text("cookie", encoding="utf-8")
    token = f02_api.auth("admin-test")["Authorization"].split(" ", 1)[1]
    payload = {"folder_path": str(f02_api.folder_root), "profile_id": "invoice"}

    without_origin = f02_api.client.post(
        "/api/v1/documents/import-folder", json=payload, cookies={"doclenz_session": token}
    )
    with_origin = f02_api.client.post(
        "/api/v1/documents/import-folder",
        json=payload,
        headers={"Origin": "http://127.0.0.1:5173"},
        cookies={"doclenz_session": token},
    )

    assert without_origin.status_code == 403
    assert without_origin.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert with_origin.status_code == 200
    assert with_origin.json()["imported"] == 1


def test_ocr_engine_is_attributed_per_document(f02_api, monkeypatch) -> None:
    from app.modules.ingestion import folder_import
    from app.ports import OcrPage

    class FakeOcr:
        def __init__(self) -> None:
            self._used = False

        @property
        def ocr_used(self) -> bool:
            return self._used

        def extract_text(self, content: bytes, media_type: str):
            if media_type.startswith("image/"):
                self._used = True
                return [OcrPage(page_number=1, text="OCR IMAGE")]
            return [OcrPage(page_number=1, text=content.decode("utf-8", "replace"))]

    monkeypatch.setattr(folder_import, "LocalOcrAdapter", FakeOcr)
    (f02_api.folder_root / "a.png").write_bytes(_png_bytes())
    (f02_api.folder_root / "b.txt").write_text("texto plano", encoding="utf-8")

    response = _import(f02_api)

    assert response.status_code == 200
    assert response.json()["imported"] == 2
    by_name = {row.original_filename: row for row in _documents(f02_api)}
    assert by_name["a.png"].ocr_engine == "RapidOCR ONNX CPU"
    assert by_name["b.txt"].ocr_engine == "PyMuPDF/UTF-8"


def test_summary_never_echoes_server_paths_or_exception_text(f02_api) -> None:
    folder = f02_api.folder_root
    (folder / "forged.pdf").write_bytes(b"PK\x03\x04not a pdf")
    (folder / "ok.txt").write_text("ok", encoding="utf-8")

    response = _import(f02_api)

    assert response.status_code == 200
    payload = response.text
    assert str(folder) not in payload
    assert "Traceback" not in payload
    assert "OSError" not in payload
    assert "PermissionError" not in payload
    assert response.json()["imported"] == 1
