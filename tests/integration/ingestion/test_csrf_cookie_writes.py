"""D07/D09/C-04: toda escritura autenticada por cookie exige Origin permitido."""

from __future__ import annotations

from typing import Any

import pymupdf

from conftest import StaticOcrAdapter

RECEIPT_TEXT = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: CSRF Sintetico S.A.C.
Fecha de emisión: 2026-05-14
Serie F001-00012345
Subtotal: 100.00
IGV: 18.00
Total: 118.00
1 UNI Servicio csrf 100.00 100.00
"""

ALLOWED_ORIGIN = "http://127.0.0.1:5173"
INVALID_ORIGIN = "http://attacker.invalid"


def _pdf_bytes() -> bytes:
    document = pymupdf.open()
    document.new_page()
    payload = document.tobytes()
    document.close()
    return payload


def _cookie(api, user: str = "admin-test") -> str:
    token = api.auth(user)["Authorization"].split(" ", 1)[1]
    return f"doclenz_session={token}"


def _request(api, method: str, path: str, *, origin: str | None, **kwargs: Any):
    headers = {"Cookie": _cookie(api)}
    if origin is not None:
        headers["Origin"] = origin
    return api.client.request(method, path, headers=headers, **kwargs)


WRITE_CALLS = [
    ("post", "/api/v1/documents", {"files": {"file": ("csrf.pdf", _pdf_bytes(), "application/pdf")}}),
    (
        "post",
        "/api/v1/documents/import-folder",
        {"json": {"folder_path": "placeholder"}},
    ),
    ("post", "/api/v1/documents/confirm-batch", {"json": {"document_ids": []}}),
    ("delete", "/api/v1/documents/missing-document", {}),
    ("patch", "/api/v1/documents/missing-document/receipt", {"json": {}}),
    ("patch", "/api/v1/documents/missing-document/fields", {"json": {}}),
    ("post", "/api/v1/documents/missing-document/reextract", {}),
    (
        "post",
        "/api/v1/users",
        {"json": {"username": "csrf-user", "display_name": "CSRF", "password": "Synthetic-Password-123!"}},
    ),
    ("patch", "/api/v1/users/user-test", {"json": {}}),
    ("delete", "/api/v1/users/user-test", {}),
    ("patch", "/api/v1/settings/system", {"json": {}}),
    ("post", "/api/v1/settings/backup", {}),
    ("post", "/api/v1/evals/runs", {"json": {"profile_id": 123}}),
    ("patch", "/api/v1/auth/me/preferences", {"json": {"preferred_theme": "dark"}}),
    ("post", "/api/v1/auth/logout", {}),
]


def test_every_cookie_write_rejects_missing_and_invalid_origin(f02_api) -> None:
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=RECEIPT_TEXT)
    for method, path, kwargs in WRITE_CALLS:
        missing = _request(f02_api, method, path, origin=None, **kwargs)
        invalid = _request(f02_api, method, path, origin=INVALID_ORIGIN, **kwargs)
        assert missing.status_code == 403, (method, path, missing.text)
        assert missing.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
        assert invalid.status_code == 403, (method, path, invalid.text)
        assert invalid.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"


def test_cookie_writes_accept_the_exact_local_origin(f02_api) -> None:
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=RECEIPT_TEXT)
    (f02_api.folder_root / "csrf.pdf").write_bytes(_pdf_bytes())
    calls = [
        (
            method,
            path,
            {**kwargs, "json": {**kwargs.get("json", {}), "folder_path": str(f02_api.folder_root)}}
            if path.endswith("import-folder")
            else kwargs,
        )
        for method, path, kwargs in WRITE_CALLS
    ]
    for method, path, kwargs in calls:
        response = _request(f02_api, method, path, origin=ALLOWED_ORIGIN, **kwargs)
        assert response.status_code != 403, (method, path, response.text)


def test_bearer_writes_do_not_require_origin(f02_api) -> None:
    response = f02_api.client.patch(
        "/api/v1/auth/me/preferences",
        headers=f02_api.auth("user-test"),
        json={"preferred_theme": "dark"},
    )

    assert response.status_code == 200


def test_disabled_profile_mutations_still_gate_cookie_origin(f02_api) -> None:
    without_origin = _request(
        f02_api, "post", "/api/v1/profiles", origin=None, json={}
    )
    with_origin = _request(
        f02_api, "post", "/api/v1/profiles", origin=ALLOWED_ORIGIN, json={}
    )

    assert without_origin.status_code == 403
    assert without_origin.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert with_origin.status_code == 403
    assert with_origin.json()["error"]["code"] == "PROFILE_MUTATION_DISABLED"
