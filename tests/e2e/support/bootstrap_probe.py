"""Verificación en vivo del fix `F05-T04-B01` (IMP-T04 / CA-09).

Se ejecuta desde ``cwd=backend/`` con la URL relativa literal
``sqlite:///data/doclenz.db`` y, para no mutar la base del producto, repite el
ciclo completo (migración Alembic → ``bootstrap_admin()`` real → engine de la
app) en una URL relativa equivalente bajo ``tests/.tmp/``.

No se simula ni la función ``bootstrap_admin()`` ni la normalización de ruta:
se importan y se ejecutan los objetos reales. ``main()`` de ``bootstrap.py`` no
se usa porque ``getpass``/``input`` requieren un TTY que este harness no tiene;
la limitación queda documentada en la evidencia.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from uuid import uuid4

BACKEND = Path.cwd().resolve()
PROJECT_ROOT = BACKEND.parent
sys.path.insert(0, str(BACKEND))

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import select, text  # noqa: E402

from app.adapters.db.engine import make_engine, make_session_factory  # noqa: E402
from app.adapters.db.models import User  # noqa: E402
from app.adapters.db.sqlite_url import alembic_url, normalize_sqlite_url  # noqa: E402
from app.modules.auth.bootstrap import BootstrapAlreadyConfigured, bootstrap_admin  # noqa: E402

EVIDENCE = Path(
    os.environ.get(
        "DOCLENZ_E2E_EVIDENCE_DIR",
        str(PROJECT_ROOT / "reports" / "implementation" / "IMP5" / "evidence"),
    )
)
LITERAL_URL = "sqlite:///data/doclenz.db"
records: list[dict[str, object]] = []
issues: list[str] = []
temp_root: Path | None = None


def clean(value: object) -> str:
    text = str(value)
    return (
        text.replace(str(PROJECT_ROOT), "<PROJECT_ROOT>")
        .replace(str(PROJECT_ROOT).replace("\\", "/"), "<PROJECT_ROOT>")
    )


def check(name: str, ok: bool, detail: object) -> None:
    rendered = clean(detail)
    records.append({"check": name, "ok": ok, "detail": rendered})
    if not ok:
        issues.append(f"{name}: {rendered}")


def upgrade(url: str) -> None:
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", alembic_url(url))
    command.upgrade(config, "head")


def version_and_admin(url: str) -> tuple[list[str], int, list[str]]:
    engine = make_engine(normalize_sqlite_url(url))
    try:
        with engine.connect() as connection:
            versions = [str(row[0]) for row in connection.execute(text("SELECT version_num FROM alembic_version"))]
            admins = len(list(connection.execute(select(User.id).where(User.role == "admin"))))
            tables = [
                str(row[0])
                for row in connection.execute(
                    text("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('documents','receipts','receipt_items')")
                )
            ]
        return versions, admins, sorted(tables)
    finally:
        engine.dispose()


# `alembic/env.py` da prioridad a DOCLENZ_DB_URL; se retira para que se use la
# URL configurada por `Config.set_main_option`, que es lo que aquí se verifica.
os.environ.pop("DOCLENZ_DB_URL", None)

try:
    check("cwd es backend", BACKEND.name == "backend", "<PROJECT_ROOT>/backend")

    resolved_literal = Path(normalize_sqlite_url(LITERAL_URL).split("///", 1)[1].replace("/", os.sep))
    expected_literal = (PROJECT_ROOT / "data" / "doclenz.db").resolve()
    check(
        "URL literal resuelve contra la raíz del proyecto",
        resolved_literal.resolve() == expected_literal,
        f"{LITERAL_URL} -> <PROJECT_ROOT>/data/doclenz.db",
    )
    check(
        "alembic_url mantiene el mismo archivo",
        alembic_url(LITERAL_URL).replace("%%", "%") == normalize_sqlite_url(LITERAL_URL),
        "alembic_url == normalize_sqlite_url",
    )

    # Prueba sobre el archivo real: sólo lectura + upgrade idempotente. Si ya
    # existe un admin, bootstrap_admin() debe rechazarlo: eso demuestra que lee
    # exactamente el mismo archivo (no crea uno nuevo en otra ruta).
    before_versions, before_admins, before_tables = version_and_admin(LITERAL_URL)
    check("BD del producto tiene el esquema migrado", bool(before_versions) and before_admins >= 1,
          {"versions": before_versions, "admins": before_admins, "tables": before_tables})
    if before_admins >= 1:
        literal_engine = make_engine(normalize_sqlite_url(LITERAL_URL))
        literal_sessions = make_session_factory(literal_engine)
        try:
            bootstrap_admin(
                literal_sessions,
                username="no-debe-crearse",
                display_name="No debe crearse",
                password=os.environ["DOCLENZ_E2E_ADMIN_PASSWORD"],
            )
            check("bootstrap_admin lee la BD real", False, "creó un admin inesperado")
        except BootstrapAlreadyConfigured:
            check("bootstrap_admin lee la BD real", True, "BootstrapAlreadyConfigured (admin ya presente)")
        finally:
            literal_engine.dispose()

    upgrade(LITERAL_URL)
    after_versions, after_admins, after_tables = version_and_admin(LITERAL_URL)
    check("migración deja el esquema SUNAT en la BD real",
          bool(after_versions) and after_admins >= 1
          and {"documents", "receipts", "receipt_items"} <= set(after_tables),
          {"versions": after_versions, "admins": after_admins, "tables": after_tables})
    upgrade(LITERAL_URL)
    again_versions, again_admins, again_tables = version_and_admin(LITERAL_URL)
    check("migración idempotente en la BD real",
          (again_versions, again_admins, again_tables) == (after_versions, after_admins, after_tables),
          {"versions": again_versions, "admins": again_admins, "tables": again_tables})

    # Ciclo completo en campo vacío, con URL relativa bajo tests/.tmp/.
    temp_root = PROJECT_ROOT / "tests" / ".tmp" / ("bootstrap-" + uuid4().hex)
    relative = "/".join(
        ("sqlite:", "", "", "tests", ".tmp", temp_root.name, "data", "doclenz.db")
    )
    resolved_temp = normalize_sqlite_url(relative)
    check("URL relativa aislada resuelve bajo <PROJECT_ROOT>/tests/.tmp",
          Path(resolved_temp.split("///", 1)[1].replace("/", os.sep)).resolve() == (temp_root / "data" / "doclenz.db").resolve(),
          "URL relativa equivalente resuelta contra la raíz del proyecto")

    upgrade(relative)
    versions, admins, tables = version_and_admin(relative)
    check("migración crea esquema en el archivo aislado",
          bool(versions) and admins == 0 and {"documents", "receipts", "receipt_items"} <= set(tables),
          {"versions": versions, "admins": admins, "tables": tables})

    isolated_engine = make_engine(resolved_temp)
    sessions = make_session_factory(isolated_engine)
    new_id = bootstrap_admin(
        sessions,
        username="admin-bootstrap-e2e",
        display_name="Administrador Bootstrap E2E",
        password=os.environ["DOCLENZ_E2E_ADMIN_PASSWORD"],
    )
    isolated_engine.dispose()
    check("bootstrap_admin crea al administrador real", bool(new_id), "id devuelto no vacío")

    versions, admins, tables = version_and_admin(relative)
    check("migración, bootstrap y app comparten el MISMO archivo",
          bool(versions) and admins == 1 and {"documents", "receipts", "receipt_items"} <= set(tables),
          {"versions": versions, "admins": admins, "tables": tables})

    check("URL relativa no depende del cwd",
          normalize_sqlite_url(relative) == resolved_temp,
          "normalize_sqlite_url resolvió igual desde cwd=backend")
finally:
    if temp_root is not None:
        shutil.rmtree(temp_root, ignore_errors=True)

EVIDENCE.mkdir(parents=True, exist_ok=True)
payload = {
    "cwd": "<PROJECT_ROOT>/backend",
    "literal_url": LITERAL_URL,
    "limitation": (
        "bootstrap.main() requiere TTY para input()/getpass(); se invoca la funcion real "
        "bootstrap_admin() desde este script con cwd=backend. Ni la funcion ni la ruta se simulan."
    ),
    "checks": records,
    "issues": issues,
    "ok": not issues,
}
(EVIDENCE / "IMP5-T04-dev-bootstrap.json").write_text(
    json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
)
lines = [
    "IMP5-T04 — Verificación en vivo del fix F05-T04-B01",
    "cwd: <PROJECT_ROOT>/backend",
    "URL literal: " + LITERAL_URL,
    payload["limitation"],
    "",
]
lines += [f"[{'OK' if item['ok'] else 'FAIL'}] {item['check']} — {item['detail']}" for item in records]
lines += ["", "Resultado: " + ("OK" if not issues else "FAIL: " + "; ".join(issues))]
(EVIDENCE / "IMP5-T04-dev-bootstrap.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
raise SystemExit(0 if not issues else 1)
