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
    (
        "post",
        "/api/v1/documents",
        {"files": {"file": ("csrf.pdf", _pdf_bytes(), "application/pdf")}},
        201,
    ),
    (
        "post",
        "/api/v1/documents/import-folder",
        {"json": {"folder_path": "placeholder"}},
        200,
    ),
    ("post", "/api/v1/documents/confirm-batch", {"json": {"document_ids": []}}, 422),
    ("post", "/api/v1/documents/check-duplicates", {"json": {"document_ids": []}}, 422),
    ("delete", "/api/v1/documents/missing-document", {}, 404),
    (
        "patch",
        "/api/v1/documents/missing-document/receipt",
        {"json": {"receipt_type": "boleta"}},
        404,
    ),
    (
        "patch",
        "/api/v1/documents/missing-document/fields",
        {"json": {"fields": [{"key": "issuer_ruc", "corrected_value": "20123456786"}]}},
        404,
    ),
    ("post", "/api/v1/documents/missing-document/reextract", {}, 404),
    (
        "post",
        "/api/v1/users",
        {
            "json": {
                "username": "csrf-user",
                "display_name": "CSRF",
                "password": "Synthetic-Password-123!",
            }
        },
        201,
    ),
    ("patch", "/api/v1/users/user-test", {"json": {}}, 422),
    ("delete", "/api/v1/users/user-test", {}, 204),
    ("patch", "/api/v1/settings/system", {"json": {}}, 200),
    ("post", "/api/v1/settings/backup", {}, 200),
    ("post", "/api/v1/evals/runs", {"json": {"profile_id": 123}}, 422),
    (
        "patch",
        "/api/v1/auth/me/preferences",
        {"json": {"preferred_theme": "dark"}},
        200,
    ),
    ("post", "/api/v1/auth/logout", {}, 204),
]


def test_every_cookie_write_rejects_missing_and_invalid_origin(f02_api) -> None:
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=RECEIPT_TEXT)
    for method, path, kwargs, _expected in WRITE_CALLS:
        missing = _request(f02_api, method, path, origin=None, **kwargs)
        invalid = _request(f02_api, method, path, origin=INVALID_ORIGIN, **kwargs)
        assert missing.status_code == 403, (method, path, missing.text)
        assert missing.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
        assert invalid.status_code == 403, (method, path, invalid.text)
        assert invalid.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"


def test_cookie_writes_accept_the_exact_local_origin(f02_api) -> None:
    from app.modules.evals import evals_router

    if not any(
        getattr(route, "path", "").endswith("evals/runs")
        for route in f02_api.client.app.routes
    ):
        f02_api.client.app.include_router(evals_router, prefix="/api/v1")
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=RECEIPT_TEXT)
    (f02_api.folder_root / "csrf.pdf").write_bytes(_pdf_bytes())
    calls = [
        (
            method,
            path,
            {**kwargs, "json": {**kwargs.get("json", {}), "folder_path": str(f02_api.folder_root)}}
            if path.endswith("import-folder")
            else kwargs,
            expected,
        )
        for method, path, kwargs, expected in WRITE_CALLS
    ]
    for method, path, kwargs, expected in calls:
        response = _request(f02_api, method, path, origin=ALLOWED_ORIGIN, **kwargs)
        assert response.status_code == expected, (method, path, response.text)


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
