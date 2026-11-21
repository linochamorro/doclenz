from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.main import app


def test_openapi_declares_real_bearer_and_cookie_schemes() -> None:
    schema = app.openapi()
    schemes = schema["components"]["securitySchemes"]

    assert schemes["bearerAuth"] == {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
        "description": "JWT aceptado en el encabezado Authorization.",
    }
    assert schemes["sessionCookie"] == {
        "type": "apiKey",
        "in": "cookie",
        "name": "doclenz_session",
        "description": "Cookie de sesión HttpOnly emitida por el inicio de sesión.",
    }


def test_protected_operations_accept_bearer_or_cookie_but_login_is_public() -> None:
    schema = app.openapi()
    protected = schema["paths"]["/api/v1/auth/me"]["get"]
    login = schema["paths"]["/api/v1/auth/login"]["post"]
    logout = schema["paths"]["/api/v1/auth/logout"]["post"]
    users = schema["paths"]["/api/v1/users"]["get"]
    document_delete = schema["paths"]["/api/v1/documents/{document_id}"]["delete"]

    assert protected["security"] == [
        {"bearerAuth": []},
        {"sessionCookie": []},
    ]
    assert "security" not in login
    assert logout["security"] == [{}, {"bearerAuth": []}, {"sessionCookie": []}]
    assert users["security"] == protected["security"]
    assert document_delete["security"] == protected["security"]
    assert "Set-Cookie" in login["responses"]["200"]["headers"]


def test_openapi_documents_actual_authorization_and_conflict_errors() -> None:
    schema = app.openapi()
    create_user = schema["paths"]["/api/v1/users"]["post"]["responses"]
    delete_document = schema["paths"]["/api/v1/documents/{document_id}"]["delete"]["responses"]
    login = schema["paths"]["/api/v1/auth/login"]["post"]["responses"]

    assert {"401", "403", "409", "503"}.issubset(create_user)
    assert {"401", "403", "503"}.issubset(delete_document)
    assert {"401", "403", "503"}.issubset(login)
