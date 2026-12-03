from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from shutil import copyfile
from types import SimpleNamespace

import app.modules.auth.bootstrap as bootstrap_module
import jwt
import pytest
from alembic import command
from alembic.config import Config
from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import Document, User
from app.adapters.db.seed import seed_database
from app.core.config import Settings
from app.modules.auth.bootstrap import BootstrapAlreadyConfigured, bootstrap_admin
from app.modules.ingestion.app_factory import create_f02_app
from app.modules.auth.security import hash_password, verify_password
from fastapi.testclient import TestClient
from pydantic import SecretStr

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_CONFIG = PROJECT_ROOT / "backend" / "alembic.ini"
SIGNING_KEY = SecretStr("synthetic-test-signing-value-that-is-32bytes-minimum")
ADMIN_CREDENTIAL = "Synthetic-Admin-Password!"
USER_CREDENTIAL = "Synthetic-User-Password!"
NEW_CREDENTIAL = "New-Synthetic-Password!"
BOOTSTRAP_PASS = "Synthetic-Bootstrap-Password!"
ANOTHER_PASS = "Synthetic-Another-Password!"
ENV_SIGNING_KEY_FOR_TEST = "Synthetic-Environment-Secret-At-Least-32"


@pytest.fixture(scope="session")
def migrated_database(tmp_path_factory: pytest.TempPathFactory) -> Path:
    database_file = tmp_path_factory.mktemp("migrated-auth") / "template.sqlite3"
    database_url = f"sqlite:///{database_file.as_posix()}"
    config = Config(str(ALEMBIC_CONFIG))
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(config, "head")
    return database_file


@pytest.fixture
def client(tmp_path: Path, migrated_database: Path) -> Iterator[TestClient]:
    database_file = tmp_path / "auth.sqlite3"
    copyfile(migrated_database, database_file)
    database_url = f"sqlite:///{database_file.as_posix()}"
    engine = make_engine(database_url)
    sessions = make_session_factory(engine)
    seed_database(
        sessions, hash_password(ADMIN_CREDENTIAL), hash_password(USER_CREDENTIAL)
    )
    settings = Settings(
        _env_file=None,
        db_url=database_url,
        auth_secret=SIGNING_KEY,
    )
    app = create_f02_app(settings_override=settings, session_factory=sessions)
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()


def _login(
    client: TestClient, username: str = "admin", password: str = ADMIN_CREDENTIAL
) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
        headers={"Origin": "http://127.0.0.1:5173"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_login_sets_scoped_http_only_lax_cookie_and_bearer_token(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": ADMIN_CREDENTIAL},
        headers={"Origin": "http://127.0.0.1:5173"},
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "path=/api/v1" in cookie
    assert "doclenz_session" in cookie


def test_login_issues_a_workday_session_of_eight_hours(client: TestClient) -> None:
    """`IMP9-T01`: un lote de OCR puede superar 15 min; la sesión dura 8 h."""

    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": ADMIN_CREDENTIAL},
        headers={"Origin": "http://127.0.0.1:5173"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["expires_in"] == 28_800

    cookie = response.headers["set-cookie"].lower()
    assert "max-age=28800" in cookie
    # El resto de la seguridad no cambia con el TTL.
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "path=/api/v1" in cookie

    claims = jwt.decode(
        body["access_token"],
        SIGNING_KEY.get_secret_value(),
        algorithms=["HS256"],
        audience="doclenz.api",
        issuer="doclenz.local",
    )
    assert claims["exp"] - claims["iat"] == 28_800


def test_https_login_marks_session_cookie_secure(client: TestClient) -> None:
    https_client = TestClient(client.app, base_url="https://testserver")
    response = https_client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": ADMIN_CREDENTIAL},
        headers={"Origin": "http://127.0.0.1:5173"},
    )

    assert response.status_code == 200
    assert "secure" in response.headers["set-cookie"].lower()


def test_cookie_session_authenticates_me_without_bearer(client: TestClient) -> None:
    _login(client)

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 200
    assert response.json()["username"] == "admin"


def test_logout_with_cookie_revokes_session_and_clears_cookie(
    client: TestClient,
) -> None:
    _login(client)

    response = client.post(
        "/api/v1/auth/logout", headers={"Origin": "http://127.0.0.1:5173"}
    )

    assert response.status_code == 204
    assert "max-age=0" in response.headers["set-cookie"].lower()
    assert client.get("/api/v1/auth/me").status_code == 401


@pytest.mark.parametrize("password", ["wrong-password", ""])
def test_login_failure_is_generic_for_existing_account(
    client: TestClient, password: str
) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": password},
        headers={"Origin": "http://127.0.0.1:5173"},
    )
    unknown = client.post(
        "/api/v1/auth/login",
        json={"username": "missing", "password": password},
        headers={"Origin": "http://127.0.0.1:5173"},
    )

    assert response.status_code == unknown.status_code == 401
    assert (
        response.json() == unknown.json() == {"error": {"code": "INVALID_CREDENTIALS"}}
    )


def test_login_fails_closed_without_auth_secret(client: TestClient) -> None:
    client.app.state.settings = Settings(_env_file=None, db_url="sqlite:///:memory:")
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": ADMIN_CREDENTIAL},
        headers={"Origin": "http://127.0.0.1:5173"},
    )

    assert response.status_code == 503
    assert response.json() == {"error": {"code": "AUTH_UNAVAILABLE"}}


def test_login_fails_closed_with_short_auth_secret(client: TestClient) -> None:
    client.app.state.settings = Settings(
        _env_file=None,
        db_url="sqlite:///:memory:",
        auth_secret=SecretStr("too-short"),
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": ADMIN_CREDENTIAL},
        headers={"Origin": "http://127.0.0.1:5173"},
    )

    assert response.status_code == 503
    assert response.json() == {"error": {"code": "AUTH_UNAVAILABLE"}}


def test_unauthenticated_me_is_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_tampered_token_is_rejected(client: TestClient) -> None:
    token = _login(client)
    parts = token.split(".")
    tampered = ".".join([parts[0], parts[1], "invalid-signature"])

    response = client.get("/api/v1/auth/me", headers=_auth(tampered))

    assert response.status_code == 401


def test_expired_hs256_token_is_rejected(client: TestClient) -> None:
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": "admin",
            "jti": "synthetic-expired-jti",
            "iat": now - timedelta(hours=1),
            "exp": now - timedelta(seconds=1),
            "iss": "doclenz.local",
            "aud": "doclenz.api",
            "sv": 0,
        },
        SIGNING_KEY.get_secret_value(),
        algorithm="HS256",
    )

    assert client.get("/api/v1/auth/me", headers=_auth(token)).status_code == 401


def test_cookie_auth_requires_trusted_origin_for_mutations(client: TestClient) -> None:
    _login(client)

    response = client.patch(
        "/api/v1/auth/me/preferences",
        json={"preferred_theme": "dark"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"


def test_cookie_auth_accepts_exact_local_origin(client: TestClient) -> None:
    _login(client)

    response = client.patch(
        "/api/v1/auth/me/preferences",
        json={"preferred_theme": "dark"},
        headers={"Origin": "http://127.0.0.1:5173"},
    )

    assert response.status_code == 200


def test_logout_revokes_bearer_and_clears_cookie(client: TestClient) -> None:
    token = _login(client)
    response = client.post("/api/v1/auth/logout", headers=_auth(token))

    assert response.status_code == 204
    assert "max-age=0" in response.headers["set-cookie"].lower()
    assert client.get("/api/v1/auth/me", headers=_auth(token)).status_code == 401


def test_logout_revokes_every_token_of_the_same_user(client: TestClient) -> None:
    first = _login(client)
    second = _login(client)

    response = client.post("/api/v1/auth/logout", headers=_auth(first))

    assert response.status_code == 204
    assert client.get("/api/v1/auth/me", headers=_auth(first)).status_code == 401
    assert client.get("/api/v1/auth/me", headers=_auth(second)).status_code == 401


def test_logout_clears_expired_cookie_without_authentication(
    client: TestClient,
) -> None:
    now = datetime.now(UTC)
    expired = jwt.encode(
        {
            "sub": "admin",
            "jti": "synthetic-expired-logout",
            "iat": now - timedelta(hours=1),
            "exp": now - timedelta(seconds=1),
            "iss": "doclenz.local",
            "aud": "doclenz.api",
            "sv": 0,
        },
        SIGNING_KEY.get_secret_value(),
        algorithm="HS256",
    )
    client.cookies.set("doclenz_session", expired, path="/api/v1")

    response = client.post(
        "/api/v1/auth/logout",
        headers={"Origin": "http://127.0.0.1:5173"},
    )

    assert response.status_code == 204
    assert "max-age=0" in response.headers["set-cookie"].lower()


def test_password_change_revokes_old_session(client: TestClient) -> None:
    token = _login(client)
    response = client.patch(
        "/api/v1/auth/me/preferences",
        json={
            "current_password": ADMIN_CREDENTIAL,
            "new_password": NEW_CREDENTIAL,
        },
        headers={**_auth(token), "Origin": "http://127.0.0.1:5173"},
    )

    assert response.status_code == 200
    assert client.get("/api/v1/auth/me", headers=_auth(token)).status_code == 401
    assert _login(client, password=NEW_CREDENTIAL)


def test_deactivated_user_session_is_rejected(client: TestClient) -> None:
    admin = _login(client)
    user = _login(client, "user", USER_CREDENTIAL)
    response = client.patch(
        "/api/v1/users/user",
        json={"is_active": False},
        headers=_auth(admin),
    )

    assert response.status_code == 200
    assert client.get("/api/v1/auth/me", headers=_auth(user)).status_code == 401


def test_user_cannot_list_or_create_users(client: TestClient) -> None:
    token = _login(client, "user", USER_CREDENTIAL)

    assert client.get("/api/v1/users", headers=_auth(token)).status_code == 403
    assert (
        client.post(
            "/api/v1/users",
            json={
                "username": "other",
                "display_name": "Other",
                "password": "Synthetic-Account-Password!",
            },
            headers=_auth(token),
        ).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/v1/users/user",
            json={"role": "admin"},
            headers=_auth(token),
        ).status_code
        == 403
    )


def test_user_preference_update_rejects_mass_assignment_of_role(
    client: TestClient,
) -> None:
    token = _login(client, "user", USER_CREDENTIAL)
    response = client.patch(
        "/api/v1/auth/me/preferences",
        json={"preferred_theme": "dark", "role": "admin"},
        headers={**_auth(token), "Origin": "http://127.0.0.1:5173"},
    )

    assert response.status_code == 422


def test_admin_cannot_create_fifth_active_account(client: TestClient) -> None:
    token = _login(client)
    headers = _auth(token)
    for username in ("user2", "user3"):
        response = client.post(
            "/api/v1/users",
            json={
                "username": username,
                "display_name": username,
                "password": "Synthetic-Account-Password!",
            },
            headers=headers,
        )
        assert response.status_code == 201

    response = client.post(
        "/api/v1/users",
        json={
            "username": "user4",
            "display_name": "user4",
            "password": "Synthetic-Account-Password!",
        },
        headers=headers,
    )

    assert response.status_code == 409
    assert response.json() == {"error": {"code": "USER_LIMIT_REACHED"}}


def test_inactive_users_do_not_count_for_the_active_limit(client: TestClient) -> None:
    token = _login(client)
    headers = _auth(token)
    created_ids: dict[str, str] = {}
    for username in ("user2", "user3"):
        response = client.post(
            "/api/v1/users",
            json={
                "username": username,
                "display_name": username,
                "password": "Synthetic-Account-Password!",
            },
            headers=headers,
        )
        assert response.status_code == 201
        created_ids[username] = response.json()["id"]

    fifth = client.post(
        "/api/v1/users",
        json={
            "username": "user4",
            "display_name": "user4",
            "password": "Synthetic-Account-Password!",
        },
        headers=headers,
    )
    assert fifth.status_code == 409
    assert fifth.json()["error"]["code"] == "USER_LIMIT_REACHED"

    deactivated = client.patch(
        f"/api/v1/users/{created_ids['user2']}",
        json={"is_active": False},
        headers=headers,
    )
    assert deactivated.status_code == 200

    replacement = client.post(
        "/api/v1/users",
        json={
            "username": "user4",
            "display_name": "user4",
            "password": "Synthetic-Account-Password!",
        },
        headers=headers,
    )
    assert replacement.status_code == 201

    listing = client.get("/api/v1/users", headers=headers)
    assert listing.status_code == 200
    by_name = {item["username"]: item for item in listing.json()}
    assert by_name["user2"]["is_active"] is False
    assert by_name["user4"]["is_active"] is True


def test_last_admin_cannot_be_deleted_or_deactivated(client: TestClient) -> None:
    token = _login(client)

    deleted = client.delete("/api/v1/users/admin", headers=_auth(token))
    deactivated = client.patch(
        "/api/v1/users/admin", json={"is_active": False}, headers=_auth(token)
    )

    assert deleted.status_code == deactivated.status_code == 409
    assert deleted.json()["error"]["code"] == "ADMIN_REQUIRED"


def test_admin_deletes_user_by_revoking_access_and_preserving_documents(
    client: TestClient,
) -> None:
    admin_token = _login(client)
    user_token = _login(client, "user", USER_CREDENTIAL)
    with client.app.state.session_factory.begin() as session:
        session.add(
            Document(
                id="user-document",
                profile_id="boleta",
                uploaded_by="user",
                title="Synthetic user document",
                original_filename="user.md",
                mime_type="text/markdown",
                detected_format="md",
                size_bytes=1,
                sha256="synthetic-user-sha",
                storage_rel_path="objects/user.md",
            )
        )

    deleted = client.delete("/api/v1/users/user", headers=_auth(admin_token))

    assert deleted.status_code == 204
    assert client.get("/api/v1/auth/me", headers=_auth(user_token)).status_code == 401
    with client.app.state.session_factory() as session:
        user = session.get(User, "user")
        document = session.get(Document, "user-document")
        assert user is not None and not user.is_active
        assert user.session_version == 1
        assert document is not None and document.uploaded_by == "user"


def test_user_cannot_delete_document_uploaded_by_another_user(
    client: TestClient,
) -> None:
    token = _login(client, "user", USER_CREDENTIAL)
    with client.app.state.session_factory.begin() as session:
        session.add(
            Document(
                id="admin-document",
                profile_id="boleta",
                uploaded_by="admin",
                title="Synthetic document",
                original_filename="synthetic.md",
                mime_type="text/markdown",
                detected_format="md",
                size_bytes=1,
                sha256="synthetic-sha",
                storage_rel_path="objects/synthetic.md",
            )
        )
    response = client.delete("/api/v1/documents/admin-document", headers=_auth(token))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_bootstrap_creates_first_admin_with_argon2id_once(
    tmp_path: Path, migrated_database: Path
) -> None:
    database_file = tmp_path / "bootstrap.sqlite3"
    copyfile(migrated_database, database_file)
    database_url = f"sqlite:///{database_file.as_posix()}"
    engine = make_engine(database_url)
    sessions = make_session_factory(engine)
    try:
        with pytest.raises(ValueError, match="username and display name"):
            bootstrap_admin(
                sessions,
                username="  ",
                display_name="First Admin",
                password=BOOTSTRAP_PASS,
            )
        with pytest.raises(ValueError, match="at least 12 characters"):
            bootstrap_admin(
                sessions,
                username="first-admin",
                display_name="First Admin",
                password="short",
            )
        admin_id = bootstrap_admin(
            sessions,
            username="first-admin",
            display_name="First Admin",
            password=BOOTSTRAP_PASS,
        )
        with sessions() as session:
            admin = session.get(User, admin_id)
            assert admin is not None
            assert admin.role == "admin"
            assert admin.password_hash.startswith("$argon2id$")
            assert verify_password(BOOTSTRAP_PASS, admin.password_hash)
        with pytest.raises(BootstrapAlreadyConfigured):
            bootstrap_admin(
                sessions,
                username="second-admin",
                display_name="Second Admin",
                password=ANOTHER_PASS,
            )
    finally:
        engine.dispose()


def test_bootstrap_cli_main_uses_hidden_password_prompt_without_real_db(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    class EngineStub:
        disposed = False

        def dispose(self) -> None:
            self.disposed = True

    engine_stub = EngineStub()
    input_values = iter(["synthetic-admin", "Synthetic Admin", ""])
    password_values = iter(["Synthetic-CLI-Password!", "Synthetic-CLI-Password!"])
    provisioned: dict[str, str | None] = {}

    monkeypatch.setattr(
        bootstrap_module, "settings", SimpleNamespace(db_url="sqlite:///:memory:")
    )
    monkeypatch.setattr(bootstrap_module, "auth_signing_key", lambda _: "synthetic-key")
    monkeypatch.setattr(bootstrap_module.command, "upgrade", lambda *_: None)
    monkeypatch.setattr(bootstrap_module, "make_engine", lambda _: engine_stub)
    monkeypatch.setattr(bootstrap_module, "make_session_factory", lambda _: object())
    monkeypatch.setattr(
        bootstrap_module,
        "bootstrap_admin",
        lambda _sessions, **values: provisioned.update(values),
    )
    monkeypatch.setattr("builtins.input", lambda _: next(input_values))
    monkeypatch.setattr(bootstrap_module, "getpass", lambda _: next(password_values))

    result = bootstrap_module.main()

    assert result == 0
    assert engine_stub.disposed
    assert provisioned["username"] == "synthetic-admin"
    assert provisioned["password"] == "Synthetic-CLI-Password!"
    assert "Synthetic-CLI-Password!" not in capsys.readouterr().out


def test_login_rejects_untrusted_origin(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": ADMIN_CREDENTIAL},
        headers={"Origin": "http://attacker.invalid"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"


def test_cors_uses_exact_local_origin_and_credentials(client: TestClient) -> None:
    allowed = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    denied = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://attacker.invalid",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert allowed.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
    assert allowed.headers["access-control-allow-credentials"] == "true"
    assert "access-control-allow-origin" not in denied.headers


def test_settings_reads_auth_secret_from_prefixed_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DOCLENZ_AUTH_SECRET", ENV_SIGNING_KEY_FOR_TEST)

    configured = Settings(_env_file=None)

    assert configured.auth_secret is not None
    assert configured.auth_secret.get_secret_value() == ENV_SIGNING_KEY_FOR_TEST
