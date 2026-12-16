"""IMP21-T01 (CA-01): edicion del propio perfil en ``PATCH api/v1/auth/me``."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from shutil import copyfile
from typing import Any

import jwt
import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.orm import Session

from alembic import command
from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import User
from app.adapters.db.seed import seed_database
from app.core.config import Settings
from app.modules.auth.security import hash_password, verify_password
from app.modules.ingestion.app_factory import create_f02_app

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_CONFIG = PROJECT_ROOT / "backend" / "alembic.ini"
SIGNING_KEY = SecretStr("synthetic-test-signing-value-that-is-32bytes-minimum")
ADMIN_CREDENTIAL = "Synthetic-Admin-Password!"
USER_CREDENTIAL = "Synthetic-User-Password!"
ORIGIN_5173 = "http://127.0.0.1:5173"
ORIGIN_8000 = "http://127.0.0.1:8000"
ME_PATH = "/api/v1/auth/me"
LOGIN_PATH = "/api/v1/auth/login"


@pytest.fixture(scope="session")
def migrated_database(tmp_path_factory: pytest.TempPathFactory) -> Path:
    database_file = tmp_path_factory.mktemp("migrated-imp21") / "template.sqlite3"
    database_url = f"sqlite:///{database_file.as_posix()}"
    config = Config(str(ALEMBIC_CONFIG))
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(config, "head")
    return database_file


@pytest.fixture
def client(tmp_path: Path, migrated_database: Path) -> Iterator[TestClient]:
    database_file = tmp_path / "imp21.sqlite3"
    copyfile(migrated_database, database_file)
    database_url = f"sqlite:///{database_file.as_posix()}"
    engine = make_engine(database_url)
    sessions = make_session_factory(engine)
    seed_database(sessions, hash_password(ADMIN_CREDENTIAL), hash_password(USER_CREDENTIAL))
    settings = Settings(_env_file=None, db_url=database_url, auth_secret=SIGNING_KEY)
    app = create_f02_app(settings_override=settings, session_factory=sessions)
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()


def _login(
    client: TestClient, username: str = "admin", password: str = ADMIN_CREDENTIAL
) -> str:
    response = client.post(
        LOGIN_PATH,
        json={"username": username, "password": password},
        headers={"Origin": ORIGIN_5173},
    )
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    token: str = body["access_token"]
    return token


def _auth(token: str, *, origin: str | None = None) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {token}"}
    if origin is not None:
        headers["Origin"] = origin
    return headers


def _me(client: TestClient, token: str) -> dict[str, Any]:
    response = client.get(ME_PATH, headers=_auth(token))
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    return body


def _db_snapshot(client: TestClient, user_id: str) -> dict[str, Any]:
    with client.app.state.session_factory() as session:
        row = session.get(User, user_id)
        assert row is not None
        return {
            "username": row.username,
            "display_name": row.display_name,
            "email": row.email,
            "role": row.role,
            "is_active": row.is_active,
            "session_version": row.session_version,
            "password_hash": row.password_hash,
        }


@pytest.mark.parametrize(
    ("user_id", "username", "password", "expected_role"),
    [
        ("admin", "admin", ADMIN_CREDENTIAL, "admin"),
        ("user", "user", USER_CREDENTIAL, "user"),
    ],
)
def test_admin_and_user_can_update_own_profile(
    client: TestClient,
    user_id: str,
    username: str,
    password: str,
    expected_role: str,
) -> None:
    token = _login(client, username, password)
    before = _me(client, token)
    password_hash_before = _db_snapshot(client, user_id)["password_hash"]

    response = client.patch(
        ME_PATH,
        json={
            "display_name": "  Nombre Actualizado  ",
            "username": f"  {username}.editado  ",
            "email": "  persona@example.test  ",
        },
        headers=_auth(token, origin=ORIGIN_5173),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == before["id"]
    assert body["display_name"] == "Nombre Actualizado"
    assert body["username"] == f"{username}.editado"
    assert body["email"] == "persona@example.test"
    assert body["role"] == expected_role
    assert body["is_active"] is True
    assert body["preferred_language"] == before["preferred_language"]
    assert body["preferred_theme"] == before["preferred_theme"]
    assert _me(client, token) == body

    snapshot = _db_snapshot(client, user_id)
    assert snapshot["display_name"] == "Nombre Actualizado"
    assert snapshot["username"] == f"{username}.editado"
    assert snapshot["email"] == "persona@example.test"
    assert snapshot["role"] == expected_role
    assert snapshot["is_active"] is True
    assert snapshot["session_version"] == 0
    assert snapshot["password_hash"] == password_hash_before
    assert verify_password(password, snapshot["password_hash"])


def test_user_can_keep_own_username_and_clear_email_with_empty_or_null(
    client: TestClient,
) -> None:
    token = _login(client, "user", USER_CREDENTIAL)

    keep_own = client.patch(
        ME_PATH,
        json={
            "display_name": "User Editado",
            "username": "user",
            "email": "user@example.test",
        },
        headers=_auth(token, origin=ORIGIN_5173),
    )
    assert keep_own.status_code == 200
    assert keep_own.json()["username"] == "user"
    assert keep_own.json()["email"] == "user@example.test"

    same_email = client.patch(
        ME_PATH,
        json={"email": "  user@example.test  "},
        headers=_auth(token, origin=ORIGIN_5173),
    )
    assert same_email.status_code == 200
    assert same_email.json()["email"] == "user@example.test"

    cleared_empty = client.patch(
        ME_PATH,
        json={"email": "   "},
        headers=_auth(token, origin=ORIGIN_5173),
    )
    assert cleared_empty.status_code == 200
    assert cleared_empty.json()["email"] is None
    assert _me(client, token)["email"] is None

    restored = client.patch(
        ME_PATH,
        json={"email": "user@example.test"},
        headers=_auth(token, origin=ORIGIN_5173),
    )
    assert restored.status_code == 200
    assert restored.json()["email"] == "user@example.test"

    cleared_empty_string = client.patch(
        ME_PATH,
        json={"email": ""},
        headers=_auth(token, origin=ORIGIN_5173),
    )
    assert cleared_empty_string.status_code == 200
    assert cleared_empty_string.json()["email"] is None

    restored_again = client.patch(
        ME_PATH,
        json={"email": "user@example.test"},
        headers=_auth(token, origin=ORIGIN_5173),
    )
    assert restored_again.status_code == 200

    cleared_null = client.patch(
        ME_PATH,
        json={"email": None},
        headers=_auth(token, origin=ORIGIN_5173),
    )
    assert cleared_null.status_code == 200
    assert cleared_null.json()["email"] is None
    assert _db_snapshot(client, "user")["email"] is None


@pytest.mark.parametrize(
    "payload",
    [
        {"display_name": "   "},
        {"display_name": ""},
        {"display_name": "x" * 121},
        {"display_name": None},
        {"username": "ab"},
        {"username": "u" * 65},
        {"username": "con espacio"},
        {"username": "bad@name"},
        {"username": "_inicio_invalido"},
        {"username": "user!"},
        {"username": None},
        {"email": "no-es-correo"},
        {"email": "a@b"},
        {"email": "@example.test"},
        {"email": f"{'x' * 250}@example.test"},
    ],
)
def test_profile_validation_rejects_invalid_values(
    client: TestClient, payload: dict[str, Any]
) -> None:
    token = _login(client, "user", USER_CREDENTIAL)
    before_me = _me(client, token)
    before_db = _db_snapshot(client, "user")

    response = client.patch(
        ME_PATH, json=payload, headers=_auth(token, origin=ORIGIN_5173)
    )

    assert response.status_code == 422
    assert _me(client, token) == before_me
    assert _db_snapshot(client, "user") == before_db


def test_empty_payload_returns_422_empty_update(client: TestClient) -> None:
    token = _login(client, "user", USER_CREDENTIAL)
    before = _db_snapshot(client, "user")

    response = client.patch(
        ME_PATH, json={}, headers=_auth(token, origin=ORIGIN_5173)
    )

    assert response.status_code == 422
    assert response.json() == {"error": {"code": "EMPTY_UPDATE"}}
    assert _db_snapshot(client, "user") == before


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("role", "admin"),
        ("is_active", False),
        ("password_hash", "synthetic-forbidden-hash"),
        ("session_version", 99),
        ("id", "attacker"),
        ("preferred_theme", "dark"),
        ("email_verified", True),
    ],
)
def test_profile_rejects_mass_assignment_without_partial_changes(
    client: TestClient, field: str, value: Any
) -> None:
    token = _login(client, "user", USER_CREDENTIAL)
    before_me = _me(client, token)
    before_db = _db_snapshot(client, "user")

    response = client.patch(
        ME_PATH,
        json={"display_name": "No Debe Persistir", field: value},
        headers=_auth(token, origin=ORIGIN_5173),
    )

    assert response.status_code == 422
    assert _me(client, token) == before_me
    assert _db_snapshot(client, "user") == before_db
    assert before_db["role"] == "user"
    assert before_db["is_active"] is True


@pytest.mark.parametrize(
    "payload",
    [
        {"role": "user"},
        {"is_active": False},
        {"display_name": "Admin Cambiado", "role": "user"},
    ],
)
def test_admin_cannot_change_own_role_or_active_flag(
    client: TestClient, payload: dict[str, Any]
) -> None:
    token = _login(client)
    before_db = _db_snapshot(client, "admin")

    response = client.patch(
        ME_PATH, json=payload, headers=_auth(token, origin=ORIGIN_5173)
    )

    assert response.status_code == 422
    assert _db_snapshot(client, "admin") == before_db
    assert before_db["role"] == "admin"
    assert before_db["is_active"] is True


def test_username_duplicate_is_case_insensitive_and_does_not_leak(
    client: TestClient,
) -> None:
    admin_token = _login(client)
    admin_email = client.patch(
        ME_PATH,
        json={"email": "admin.privado@example.test", "display_name": "Administrator"},
        headers=_auth(admin_token, origin=ORIGIN_5173),
    )
    assert admin_email.status_code == 200
    admin_before = _db_snapshot(client, "admin")
    user_token = _login(client, "user", USER_CREDENTIAL)
    user_before = _me(client, user_token)

    for candidate in ("admin", "ADMIN", "  AdMiN  "):
        response = client.patch(
            ME_PATH,
            json={"display_name": "Intento", "username": candidate},
            headers=_auth(user_token, origin=ORIGIN_5173),
        )

        assert response.status_code == 409
        assert response.json() == {"error": {"code": "USERNAME_TAKEN"}}
        assert "Administrator" not in response.text
        assert "admin.privado@example.test" not in response.text
        assert admin_before["password_hash"] not in response.text
        assert _me(client, user_token) == user_before
        assert _db_snapshot(client, "admin") == admin_before
        assert _db_snapshot(client, "user")["username"] == "user"
        assert _db_snapshot(client, "user")["display_name"] == "User"


def test_email_duplicate_is_case_insensitive_without_partial_change(
    client: TestClient,
) -> None:
    admin_token = _login(client)
    admin_update = client.patch(
        ME_PATH,
        json={"email": "admin.owner@example.test"},
        headers=_auth(admin_token, origin=ORIGIN_5173),
    )
    assert admin_update.status_code == 200
    admin_before = _db_snapshot(client, "admin")
    user_token = _login(client, "user", USER_CREDENTIAL)
    user_before = _me(client, user_token)

    for candidate in (
        "admin.owner@example.test",
        "ADMIN.OWNER@EXAMPLE.TEST",
        "  ADMIN.OWNER@example.test  ",
    ):
        response = client.patch(
            ME_PATH,
            json={"display_name": "Intento Correo", "email": candidate},
            headers=_auth(user_token, origin=ORIGIN_5173),
        )

        assert response.status_code == 409
        assert response.json() == {"error": {"code": "EMAIL_TAKEN"}}
        assert "Administrator" not in response.text
        assert "admin.owner@example.test" not in response.text
        assert admin_before["password_hash"] not in response.text
        assert _me(client, user_token) == user_before
        assert _db_snapshot(client, "admin") == admin_before
        assert _db_snapshot(client, "user")["email"] is None
        assert _db_snapshot(client, "user")["display_name"] == "User"


def test_username_integrity_error_is_mapped_to_conflict_and_rolled_back(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = _login(client, "user", USER_CREDENTIAL)
    before_me = _me(client, token)
    before_db = _db_snapshot(client, "user")

    with monkeypatch.context() as context:
        context.setattr(Session, "scalar", lambda self, *args, **kwargs: None)
        response = client.patch(
            ME_PATH,
            json={"display_name": "Carrera", "username": "admin"},
            headers=_auth(token, origin=ORIGIN_5173),
        )

    assert response.status_code == 409
    assert response.json() == {"error": {"code": "USERNAME_TAKEN"}}
    assert "UNIQUE" not in response.text
    assert "admin" not in response.text.replace('"code":"USERNAME_TAKEN"', "")
    assert _me(client, token) == before_me
    assert _db_snapshot(client, "user") == before_db


def test_email_integrity_error_is_mapped_to_conflict_and_rolled_back(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin_token = _login(client)
    admin_update = client.patch(
        ME_PATH,
        json={"email": "shared.race@example.test"},
        headers=_auth(admin_token, origin=ORIGIN_5173),
    )
    assert admin_update.status_code == 200
    user_token = _login(client, "user", USER_CREDENTIAL)
    before_me = _me(client, user_token)
    before_db = _db_snapshot(client, "user")

    with monkeypatch.context() as context:
        context.setattr(Session, "scalar", lambda self, *args, **kwargs: None)
        response = client.patch(
            ME_PATH,
            json={"display_name": "Carrera Correo", "email": "shared.race@example.test"},
            headers=_auth(user_token, origin=ORIGIN_5173),
        )

    assert response.status_code == 409
    assert response.json() == {"error": {"code": "EMAIL_TAKEN"}}
    assert "UNIQUE" not in response.text
    assert "shared.race@example.test" not in response.text
    assert _me(client, user_token) == before_me
    assert _db_snapshot(client, "user") == before_db


def test_profile_requires_authenticated_session(client: TestClient) -> None:
    response = client.patch(
        ME_PATH, json={"display_name": "Sin Sesion"}, headers={"Origin": ORIGIN_5173}
    )

    assert response.status_code == 401
    assert response.json() == {"error": {"code": "UNAUTHENTICATED"}}


def test_profile_cookie_without_origin_is_rejected_by_csrf(client: TestClient) -> None:
    _login(client, "user", USER_CREDENTIAL)
    before = _db_snapshot(client, "user")

    response = client.patch(ME_PATH, json={"display_name": "Sin Origen"})

    assert response.status_code == 403
    assert response.json() == {"error": {"code": "ORIGIN_NOT_ALLOWED"}}
    assert _db_snapshot(client, "user") == before


def test_profile_cookie_with_untrusted_origin_is_rejected(client: TestClient) -> None:
    _login(client, "user", USER_CREDENTIAL)

    response = client.patch(
        ME_PATH,
        json={"display_name": "Origen Malo"},
        headers={"Origin": "http://attacker.invalid"},
    )

    assert response.status_code == 403
    assert response.json() == {"error": {"code": "ORIGIN_NOT_ALLOWED"}}


@pytest.mark.parametrize("origin", [ORIGIN_5173, ORIGIN_8000])
def test_profile_cookie_with_allowed_origin_succeeds(
    client: TestClient, origin: str
) -> None:
    _login(client, "user", USER_CREDENTIAL)

    response = client.patch(
        ME_PATH,
        json={"display_name": f"Origen {origin}"},
        headers={"Origin": origin},
    )

    assert response.status_code == 200
    assert response.json()["display_name"] == f"Origen {origin}"
    snapshot = _db_snapshot(client, "user")
    assert snapshot["display_name"] == f"Origen {origin}"


def test_username_change_keeps_existing_session_and_updates_login(
    client: TestClient,
) -> None:
    token = _login(client, "user", USER_CREDENTIAL)

    changed = client.patch(
        ME_PATH,
        json={"username": "user.nuevo", "display_name": "Usuario Nuevo"},
        headers=_auth(token, origin=ORIGIN_5173),
    )

    assert changed.status_code == 200
    assert changed.json()["username"] == "user.nuevo"
    assert changed.json()["display_name"] == "Usuario Nuevo"

    claims = jwt.decode(
        token,
        SIGNING_KEY.get_secret_value(),
        algorithms=["HS256"],
        audience="doclenz.api",
        issuer="doclenz.local",
    )
    assert claims["sub"] == "user"
    assert claims["sv"] == 0

    current = client.get(ME_PATH, headers=_auth(token))
    assert current.status_code == 200
    assert current.json()["username"] == "user.nuevo"
    assert current.json()["display_name"] == "Usuario Nuevo"

    snapshot = _db_snapshot(client, "user")
    assert snapshot["session_version"] == 0
    assert verify_password(USER_CREDENTIAL, snapshot["password_hash"])

    old_login = client.post(
        LOGIN_PATH,
        json={"username": "user", "password": USER_CREDENTIAL},
        headers={"Origin": ORIGIN_5173},
    )
    assert old_login.status_code == 401
    assert old_login.json() == {"error": {"code": "INVALID_CREDENTIALS"}}

    new_login = client.post(
        LOGIN_PATH,
        json={"username": "user.nuevo", "password": USER_CREDENTIAL},
        headers={"Origin": ORIGIN_5173},
    )
    assert new_login.status_code == 200
    new_token = new_login.json()["access_token"]
    assert _me(client, new_token)["username"] == "user.nuevo"


def test_profile_update_contract_is_exported() -> None:
    openapi_path = PROJECT_ROOT / "docs" / "architecture" / "openapi-v1.json"
    schema = json.loads(openapi_path.read_text(encoding="utf-8"))

    operation = schema["paths"]["/api/v1/auth/me"]["patch"]
    assert operation["operationId"] == "update_me"
    profile_schema = schema["components"]["schemas"]["ProfileUpdate"]
    assert profile_schema["additionalProperties"] is False
    assert set(profile_schema["properties"]) == {"display_name", "username", "email"}

    operation_ids = [
        item["operationId"]
        for path_item in schema["paths"].values()
        for method, item in path_item.items()
        if method.lower() in {"get", "post", "patch", "delete", "put"}
    ]
    assert len(operation_ids) == len(set(operation_ids))
    assert len(operation_ids) == 49

    schema_ts = (
        PROJECT_ROOT / "frontend" / "src" / "shared" / "api" / "schema.ts"
    ).read_text(encoding="utf-8")
    assert '"ProfileUpdate"' in schema_ts
