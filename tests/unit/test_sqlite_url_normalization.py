"""Regresión de `F05-T04-B01`: una sola normalización de URL SQLite relativa.

Todas las rutas se construyen desde ``__file__``; nunca se escriben rutas del
host en el código ni en la evidencia (P4 = 0).
"""

from __future__ import annotations

import io
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from app.adapters.db.engine import make_engine
from sqlalchemy import inspect, text

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = PROJECT_ROOT / "backend"


def _relative_url(name: str) -> str:
    return f"sqlite:///tests/.tmp/{name}/nested/relative.db"


def _absolute_target(name: str) -> Path:
    return PROJECT_ROOT / "tests" / ".tmp" / name / "nested" / "relative.db"


def test_normalize_resolves_relative_sqlite_url_against_project_root() -> None:
    from app.adapters.db.sqlite_url import normalize_sqlite_url

    name = uuid4().hex
    normalized = normalize_sqlite_url(_relative_url(name))

    expected_tail = Path("tests") / ".tmp" / name / "nested" / "relative.db"
    assert normalized.startswith("sqlite:///")
    assert normalized.endswith(expected_tail.as_posix())


def test_normalize_creates_parent_directory() -> None:
    from app.adapters.db.sqlite_url import normalize_sqlite_url

    name = uuid4().hex
    target = _absolute_target(name)
    normalize_sqlite_url(_relative_url(name))

    assert target.parent.is_dir()


def test_normalize_preserves_absolute_sqlite_url() -> None:
    from app.adapters.db.sqlite_url import normalize_sqlite_url

    target = PROJECT_ROOT / "tests" / ".tmp" / uuid4().hex / "absolute.db"
    url = f"sqlite:///{target.as_posix()}"

    assert normalize_sqlite_url(url) == url


def test_normalize_preserves_sqlite_memory_url() -> None:
    from app.adapters.db.sqlite_url import normalize_sqlite_url

    assert normalize_sqlite_url("sqlite://") == "sqlite://"
    assert normalize_sqlite_url("sqlite:///:memory:") == "sqlite:///:memory:"


def test_normalize_leaves_non_sqlite_urls_untouched() -> None:
    from app.adapters.db.sqlite_url import normalize_sqlite_url

    url = "postgresql+psycopg://user:pass@localhost:5432/doclenz"

    assert normalize_sqlite_url(url) == url


def test_make_engine_opens_normalized_relative_file() -> None:
    name = uuid4().hex
    url = _relative_url(name)
    engine = make_engine(url)
    try:
        assert engine.url.database is not None
        assert Path(engine.url.database) == _absolute_target(name)
        with engine.begin() as connection:
            connection.exec_driver_sql("CREATE TABLE probe (id INTEGER PRIMARY KEY)")
        assert _absolute_target(name).is_file()
    finally:
        engine.dispose()


def test_bootstrap_passes_normalized_url_to_alembic_config(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.adapters.db.sqlite_url import normalize_sqlite_url
    from app.modules.auth import bootstrap

    name = uuid4().hex
    expected = normalize_sqlite_url(_relative_url(name)).replace("%", "%%")
    captured: dict[str, str] = {}

    def fake_upgrade(config: Config, revision: str) -> None:
        captured["url"] = config.get_main_option("sqlalchemy.url")
        captured["revision"] = revision

    monkeypatch.setattr(bootstrap.command, "upgrade", fake_upgrade)
    monkeypatch.setattr(bootstrap, "auth_signing_key", lambda _settings: "synthetic-test-key")
    monkeypatch.setattr(bootstrap.settings, "db_url", _relative_url(name))
    monkeypatch.setattr("builtins.input", lambda _: "admin")
    monkeypatch.setattr(bootstrap, "getpass", lambda _: "a-very-long-password")
    monkeypatch.setattr(bootstrap, "bootstrap_admin", lambda _sessions, **_kw: "admin")

    bootstrap.main()

    assert captured["url"] == expected
    assert captured["revision"] == "head"


def test_alembic_env_normalizes_offline_url_from_backend_cwd(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.adapters.db.sqlite_url import normalize_sqlite_url

    name = uuid4().hex
    relative = _relative_url(name)
    target = _absolute_target(name)
    monkeypatch.chdir(BACKEND_ROOT)
    monkeypatch.setenv("DOCLENZ_DB_URL", relative)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.output_buffer = io.StringIO()

    command.upgrade(config, "head", sql=True)

    script = config.output_buffer.getvalue()
    assert "CREATE TABLE receipts" in script
    assert "CREATE TABLE receipt_items" in script
    assert normalize_sqlite_url(relative).endswith(target.as_posix())


def test_alembic_migration_and_bootstrap_share_the_same_file_from_backend_cwd(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    name = uuid4().hex
    relative = _relative_url(name)
    target = _absolute_target(name)
    monkeypatch.chdir(BACKEND_ROOT)
    monkeypatch.setenv("DOCLENZ_DB_URL", relative)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))

    command.upgrade(config, "head")

    assert target.is_file()
    engine = make_engine(relative)
    try:
        inspector = inspect(engine)
        assert {"documents", "receipts", "receipt_items"} <= set(inspector.get_table_names())
        with engine.connect() as connection:
            assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
            count = connection.exec_driver_sql("SELECT COUNT(*) FROM document_profiles").scalar()
            assert count == 2
            slugs = {
                row[0]
                for row in connection.exec_driver_sql("SELECT slug FROM document_profiles").all()
            }
            assert slugs == {"boleta", "factura"}
    finally:
        engine.dispose()


def test_migration_is_idempotent_on_an_existing_database(monkeypatch: pytest.MonkeyPatch) -> None:
    name = uuid4().hex
    relative = _relative_url(name)
    monkeypatch.chdir(BACKEND_ROOT)
    monkeypatch.setenv("DOCLENZ_DB_URL", relative)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))

    command.upgrade(config, "head")
    command.upgrade(config, "head")

    engine = make_engine(relative)
    try:
        with engine.connect() as connection:
            count = connection.execute(text("SELECT COUNT(*) FROM document_profiles")).scalar()
            assert count == 2
    finally:
        engine.dispose()
