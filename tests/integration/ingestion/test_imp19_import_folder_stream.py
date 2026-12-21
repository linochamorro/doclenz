"""IMP19/CA-02: progreso NDJSON archivo por archivo al importar una carpeta."""

from __future__ import annotations

import json
from pathlib import Path

import pymupdf
from conftest import StaticOcrAdapter

_STREAM_PATH = "/api/v1/documents/import-folder" + "/stream"
_LEGACY_PATH = "/api/v1/documents/import-folder"


def _pdf_bytes(text: str = "Comprobante sintético de importación") -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    payload = document.tobytes()
    document.close()
    return payload


def _post_stream(api, folder: Path, *, user: str = "admin-test", **extra):
    payload = {"folder_path": str(folder)}
    payload.update(extra)
    return api.client.post(_STREAM_PATH, headers=api.auth(user), json=payload)


def _events(response) -> list[dict]:
    return [json.loads(line) for line in response.text.splitlines() if line.strip()]


def _documents(api) -> list:
    from app.adapters.db.models import Document

    with api.sessions() as session:
        return list(session.query(Document).all())


def test_stream_emits_progress_and_complete_with_real_persistence(f02_api) -> None:
    (f02_api.folder_root / "a.pdf").write_bytes(_pdf_bytes())
    (f02_api.folder_root / "b.pdf").write_bytes(_pdf_bytes())

    response = _post_stream(f02_api, f02_api.folder_root)

    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("application/x-ndjson")
    assert response.headers["cache-control"] == "no-cache"
    assert response.headers["x-accel-buffering"] == "no"

    events = _events(response)
    progress = [event for event in events if event["type"] == "progress"]
    complete = [event for event in events if event["type"] == "complete"]

    assert len(progress) >= 2, repr(response.text)
    assert len(complete) == 1
    assert progress[0] == {
        "type": "progress",
        "processed": 0,
        "total": 2,
        "current_name": "a.pdf",
    }
    assert [event["processed"] for event in progress] == [0, 1, 2]
    assert all(event["total"] == 2 for event in progress)
    assert progress[-1]["current_name"] == ""
    assert events[-1]["type"] == "complete"

    summary = complete[0]["summary"]
    assert summary["imported"] == 2
    assert summary["total_found"] == 2
    assert len(summary["imported_documents"]) == 2

    rows = _documents(f02_api)
    assert len(rows) == 2
    assert all(row.uploaded_by == "admin-test" for row in rows)


def test_stream_never_leaks_host_paths_or_exception_text(f02_api) -> None:
    (f02_api.folder_root / "valido.pdf").write_bytes(_pdf_bytes())
    (f02_api.folder_root / "falso.pdf").write_bytes(b"PK\x03\x04not a pdf")

    response = _post_stream(f02_api, f02_api.folder_root)

    assert response.status_code == 200, response.text
    body = response.text
    assert str(f02_api.folder_root) not in body
    assert "Traceback" not in body
    assert "OSError" not in body
    assert "PermissionError" not in body
    for event in _events(response):
        if event["type"] == "progress":
            assert "/" not in event["current_name"]
            assert "\\" not in event["current_name"]


def test_stream_rejects_outside_root_before_opening_stream(f02_api) -> None:
    test_root = f02_api.folder_root.parent
    outside = test_root.parent / ("imp19-outside-" + test_root.name)
    outside.mkdir()
    try:
        response = _post_stream(f02_api, outside)
    finally:
        outside.rmdir()

    assert response.status_code == 403
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["error"]["code"] == "PATH_OUTSIDE_ALLOWED_ROOT"
    assert '"type":"progress"' not in response.text.replace(" ", "")
    assert str(outside) not in response.text


def test_stream_rejects_missing_folder_before_opening_stream(f02_api) -> None:
    missing = f02_api.folder_root / "no-existe"

    response = _post_stream(f02_api, missing)

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["error"]["code"] == "FOLDER_NOT_FOUND"
    assert '"type":"progress"' not in response.text.replace(" ", "")


def test_stream_reports_not_a_receipt_without_persisting(f02_api) -> None:
    (f02_api.folder_root / "carta.pdf").write_bytes(_pdf_bytes())
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(
        text="Estimado señor, le escribo para confirmar nuestra reunión de trabajo."
    )

    response = _post_stream(f02_api, f02_api.folder_root)

    assert response.status_code == 200, response.text
    summary = next(event for event in _events(response) if event["type"] == "complete")[
        "summary"
    ]
    assert summary["imported"] == 0
    assert summary["failed"][0]["reason"] == "NOT_A_RECEIPT"
    assert _documents(f02_api) == []


def test_legacy_import_folder_still_returns_json_summary(f02_api) -> None:
    (f02_api.folder_root / "legacy.pdf").write_bytes(_pdf_bytes())

    response = f02_api.client.post(
        _LEGACY_PATH,
        headers=f02_api.auth("admin-test"),
        json={"folder_path": str(f02_api.folder_root)},
    )

    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["imported"] == 1


def test_import_folder_stream_supports_as_draft(f02_api) -> None:
    (f02_api.folder_root / "draft.pdf").write_bytes(_pdf_bytes())

    response = _post_stream(f02_api, f02_api.folder_root, as_draft=True)

    assert response.status_code == 200, response.text
    rows = _documents(f02_api)
    assert len(rows) == 1
    assert rows[0].review_status == "draft"


def _assert_json_error_without_stream(response, status: int, code: str) -> None:
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith("application/json")
    assert "application/x-ndjson" not in response.headers["content-type"].lower()
    assert response.json()["error"]["code"] == code
    assert '"type":"progress"' not in response.text.replace(" ", "")
    assert '"type":"complete"' not in response.text.replace(" ", "")


def _cookie_headers(api, *, origin: str | None = None) -> dict[str, str]:
    from app.core.dependencies import SESSION_COOKIE

    bearer = api.auth("admin-test")["Authorization"]
    headers = {"Cookie": f"{SESSION_COOKIE}={bearer.split(' ', 1)[1]}"}
    if origin is not None:
        headers["Origin"] = origin
    return headers


def test_stream_requires_session_before_opening_stream(f02_api) -> None:
    (f02_api.folder_root / "sin-sesion.pdf").write_bytes(_pdf_bytes())

    response = f02_api.client.post(
        _STREAM_PATH,
        json={"folder_path": str(f02_api.folder_root), "profile_id": "factura"},
    )

    _assert_json_error_without_stream(response, 401, "UNAUTHENTICATED")
    assert _documents(f02_api) == []


def test_stream_rejects_cookie_csrf_foreign_origin_before_opening_stream(f02_api) -> None:
    (f02_api.folder_root / "csrf.pdf").write_bytes(_pdf_bytes())
    payload = {
        "folder_path": str(f02_api.folder_root),
        "profile_id": "factura",
        "as_draft": True,
    }

    missing_origin = f02_api.client.post(
        _STREAM_PATH, headers=_cookie_headers(f02_api), json=payload
    )
    foreign_origin = f02_api.client.post(
        _STREAM_PATH,
        headers=_cookie_headers(f02_api, origin="http://127.0.0.1:9999"),
        json=payload,
    )

    _assert_json_error_without_stream(missing_origin, 403, "ORIGIN_NOT_ALLOWED")
    _assert_json_error_without_stream(foreign_origin, 403, "ORIGIN_NOT_ALLOWED")
    assert _documents(f02_api) == []


def test_stream_returns_503_json_without_opening_stream_when_storage_unavailable(
    f02_api, monkeypatch
) -> None:
    from app.adapters.storage.local_quota import StoragePathError
    from app.modules.ingestion import routes as ingestion_routes

    (f02_api.folder_root / "storage.pdf").write_bytes(_pdf_bytes())

    def _unavailable(_row):
        raise StoragePathError("synthetic storage unavailable")

    monkeypatch.setattr(ingestion_routes, "_storage_adapter", _unavailable)

    response = _post_stream(f02_api, f02_api.folder_root)

    _assert_json_error_without_stream(response, 503, "STORAGE_UNAVAILABLE")
    assert _documents(f02_api) == []
