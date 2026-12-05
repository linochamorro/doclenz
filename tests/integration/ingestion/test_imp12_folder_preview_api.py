"""IMP12-T01 (CA-02): vista previa segura de una carpeta antes de importar."""

from __future__ import annotations

import io
from pathlib import Path

import pymupdf
from app.modules.ingestion.folder_import import ImportLimits
from PIL import Image


def _pdf() -> bytes:
    document = pymupdf.open()
    document.new_page()
    payload = document.tobytes()
    document.close()
    return payload


def _png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), (20, 40, 90)).save(buffer, format="PNG")
    return buffer.getvalue()


def _preview(api, *, folder: Path | None = None, user: str = "admin-test", **extra):
    payload = {
        "folder_path": str(folder if folder is not None else api.folder_root),
        "recursive": extra.pop("recursive", False),
    }
    payload.update(extra)
    return api.client.post(
        "/api/v1/documents/import-folder/preview",
        headers=api.auth(user),
        json=payload,
    )


def test_preview_lists_supported_files_and_ignored_issues_without_paths(f02_api) -> None:
    folder = f02_api.folder_root
    (folder / "factura.pdf").write_bytes(_pdf())
    (folder / "nota.txt").write_text("hola", encoding="utf-8")
    nested = folder / "sub"
    nested.mkdir()
    (nested / "imagen.png").write_bytes(_png())

    response = _preview(f02_api, recursive=True)

    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {"folder_name", "supported_count", "ignored_count", "files", "issues"}
    assert body["folder_name"] == "scan"
    assert body["supported_count"] == 2
    assert body["ignored_count"] == 1
    assert sorted(body["files"]) == ["factura.pdf", "imagen.png"]
    assert body["issues"] == [{"name": "nota.txt", "reason": "UNSUPPORTED_EXTENSION"}]
    assert str(folder) not in response.text
    for name in body["files"]:
        assert "/" not in name
        assert "\\" not in name


def test_preview_respects_non_recursive_mode(f02_api) -> None:
    folder = f02_api.folder_root
    (folder / "factura.pdf").write_bytes(_pdf())
    nested = folder / "sub"
    nested.mkdir()
    (nested / "imagen.png").write_bytes(_png())

    response = _preview(f02_api, recursive=False)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["supported_count"] == 1
    assert body["files"] == ["factura.pdf"]


def test_preview_reports_depth_limit_as_issue(f02_api) -> None:
    folder = f02_api.folder_root
    nested = folder / "level1"
    nested.mkdir()
    (nested / "imagen.png").write_bytes(_png())
    f02_api.client.app.state.import_limits = ImportLimits(max_depth=0)

    response = _preview(f02_api, recursive=True)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["supported_count"] == 0
    assert {item["reason"] for item in body["issues"]} == {"DEPTH_EXCEEDED"}


def test_preview_reports_file_count_limit(f02_api) -> None:
    folder = f02_api.folder_root
    (folder / "a.pdf").write_bytes(_pdf())
    (folder / "b.pdf").write_bytes(_pdf())
    f02_api.client.app.state.import_limits = ImportLimits(max_files=1)

    response = _preview(f02_api)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["supported_count"] == 1
    assert any(item["reason"] == "TOO_MANY_FILES" for item in body["issues"])


def test_preview_reports_file_size_limit(f02_api, monkeypatch) -> None:
    from app.modules.ingestion import folder_import

    (f02_api.folder_root / "grande.pdf").write_bytes(_pdf() + b"extra-bytes")
    monkeypatch.setattr(folder_import, "MAX_DOCUMENT_BYTES", 10)

    response = _preview(f02_api)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["supported_count"] == 0
    assert body["issues"] == [{"name": "grande.pdf", "reason": "FILE_TOO_LARGE"}]


def test_preview_requires_authentication(f02_api) -> None:
    response = f02_api.client.post(
        "/api/v1/documents/import-folder/preview",
        json={"folder_path": str(f02_api.folder_root), "recursive": False},
    )

    assert response.status_code == 401


def test_preview_requires_allowed_origin_for_cookie_writes(f02_api) -> None:
    token = f02_api.auth("admin-test")["Authorization"].split(" ", 1)[1]
    payload = {"folder_path": str(f02_api.folder_root), "recursive": False}
    without_origin = f02_api.client.post(
        "/api/v1/documents/import-folder/preview",
        json=payload,
        cookies={"doclenz_session": token},
    )
    allowed = f02_api.client.post(
        "/api/v1/documents/import-folder/preview",
        json=payload,
        cookies={"doclenz_session": token},
        headers={"Origin": "http://127.0.0.1:5173"},
    )

    assert without_origin.status_code == 403
    assert without_origin.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert allowed.status_code == 200


def test_preview_rejects_invalid_paths_with_stable_codes_and_no_echo(f02_api) -> None:
    plain = f02_api.folder_root / "archivo.pdf"
    plain.write_bytes(_pdf())
    test_root = f02_api.folder_root.parent
    outside = test_root.parent / ("preview-outside-" + test_root.name)
    outside.mkdir()
    try:
        as_file = _preview(f02_api, folder=plain)
        outside_root = _preview(f02_api, folder=outside)
    finally:
        outside.rmdir()

    assert as_file.status_code == 422
    assert as_file.json()["error"]["code"] == "NOT_A_DIRECTORY"
    assert outside_root.status_code == 403
    assert outside_root.json()["error"]["code"] == "PATH_OUTSIDE_ALLOWED_ROOT"
    for response in (as_file, outside_root):
        assert str(f02_api.folder_root) not in response.text


def test_preview_rejects_unknown_body_fields(f02_api) -> None:
    response = _preview(f02_api, uploaded_by="admin-test")

    assert response.status_code == 422
