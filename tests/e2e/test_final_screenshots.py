"""FINAL-T02 / CA-03: generador permanente de las 16 capturas reales v1.0.0.

Arranca backend Uvicorn real (SQLite aislado bajo ``tests/.tmp``) sirviendo el
frontend real ``frontend/dist`` en un puerto efimero, crea datos 100 % sinteticos
por API real, inicia sesion con la UI real y captura con Playwright real
(Edge/Chromium headless, sin mocks ni ``page.route``) las 16 imagenes
``docs/images/imp-01-*`` .. ``imp-08-*`` a ``1440x900`` en tema Claro y Oscuro.

Uso como script::

    uv run --project backend python tests/e2e/test_final_screenshots.py

Uso como prueba::

    uv run --project backend python -m pytest tests/e2e/test_final_screenshots.py -q

Nunca escribe en la instalacion real del usuario ni toca el puerto 8000; todo
ocurre en un puerto libre y en un workdir propio que se elimina al terminar.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
import pytest
from playwright.sync_api import sync_playwright

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_HERE / "support"))

from api import ApiClient, expect  # noqa: E402
from constants import (  # noqa: E402
    ADMIN_PASSWORD,
    ADMIN_USERNAME,
    AUTH_SECRET,
    BROWSER_CHANNEL,
    SCREENSHOTS,
    USER_PASSWORD,
    USER_USERNAME,
)
from screens import _png_size, capture as capture_png  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TESTS_TMP = PROJECT_ROOT / "tests" / ".tmp"
IMAGES_DIR = PROJECT_ROOT / "docs" / "images"
EXPECTED_VERSION = "1.0.0"
EXPECTED_FOOTER = f"DocLenz v{EXPECTED_VERSION}"
VIEWPORT = {"width": 1440, "height": 900}

_ADMIN_DISPLAY = "Sof\u00eda Herrera"
_USER_DISPLAY = "Diego Salazar"
_TEAM_DISPLAY = "Luc\u00eda Ramos"
_TEAM_USERNAME = "lucia.ramos"
_TEAM_PASSWORD = "Sintetica#Equipo2026!"
_TEAM_EMAIL = "lucia.ramos@doclenz.local"
_ADMIN_EMAIL = "sofia.herrera@doclenz.local"
_USER_EMAIL = "diego.salazar@doclenz.local"

# 100 % sintetico y ficticio: emisores, RUCs, clientes, series y montos.
_RECEIPTS: tuple[dict[str, Any], ...] = (
    {
        "key": "andu",
        "type": "factura",
        "series": "F001",
        "correlative": "00012345",
        "issuer": "Inversiones \u00d1and\u00fa S.A.C.",
        "ruc": "20123456786",
        "address": "Av. Los \u00c1lamos 123, Surco",
        "customer_type": "DNI",
        "customer_doc": "87654321",
        "customer": "Juan P\u00e9rez",
        "date": "2026-05-14",
        "time": "10:35",
        "due_date": "2026-05-28",
        "payment": "Contado",
        "items": (
            ("1", "UNI", "Servicio de consultor\u00eda", "500.00"),
            ("1", "UNI", "Licencia anual", "400.00"),
            ("1", "UNI", "Soporte prioritario", "100.00"),
        ),
    },
    {
        "key": "esquina",
        "type": "boleta",
        "series": "B002",
        "correlative": "00000077",
        "issuer": "Comercial La Esquina S.A.C.",
        "ruc": "20601234561",
        "address": "Jr. Los Olivos 321, Lima",
        "customer_type": "DNI",
        "customer_doc": "70123456",
        "customer": "Ana N\u00fa\u00f1ez",
        "date": "2026-05-15",
        "time": "11:20",
        "due_date": None,
        "payment": "Contado",
        "items": (
            ("2", "UNI", "Cuaderno \u00c1gil A4", "12.50"),
            ("5", "UNI", "L\u00e1piz fino 2B", "5.00"),
        ),
    },
    {
        "key": "andes",
        "type": "factura",
        "series": "F002",
        "correlative": "00004418",
        "issuer": "Ferreter\u00eda Los Andes S.A.C.",
        "ruc": "20456789127",
        "address": "Av. Industrial 780, Ate",
        "customer_type": "RUC",
        "customer_doc": "20987654326",
        "customer": "Constructora Andina S.A.C.",
        "date": "2026-06-08",
        "time": "15:45",
        "due_date": "2026-06-22",
        "payment": "Transferencia",
        "items": (
            ("40", "BOL", "Cemento Portland tipo I", "22.50"),
            ("20", "VAR", "Fierro corrugado 1/2\"", "48.00"),
        ),
    },
    {
        "key": "altiplano",
        "type": "boleta",
        "series": "B005",
        "correlative": "00003118",
        "issuer": "Servicios Digitales Altiplano S.A.C.",
        "ruc": "20609876543",
        "address": "Calle San Mart\u00edn 212, Arequipa",
        "customer_type": "DNI",
        "customer_doc": "72345678",
        "customer": "Luis Torres",
        "date": "2026-06-12",
        "time": "16:05",
        "due_date": None,
        "payment": "Contado",
        "items": (
            ("1", "UNI", "Consultor\u00eda de sistemas", "420.00"),
            ("2", "UNI", "Soporte t\u00e9cnico", "85.00"),
        ),
    },
)

_FORBIDDEN_UI_TEXT = ("SUNAT", "Frase exacta", "Proveedor LLM")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _repo_python() -> Path:
    candidate = PROJECT_ROOT / "backend" / ".venv" / "Scripts" / "python.exe"
    return candidate if candidate.is_file() else Path(sys.executable)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _money(value: str) -> float:
    return round(float(value), 2)


def _totals(meta: dict[str, Any]) -> tuple[float, float, float]:
    subtotal = round(
        sum(_money(qty) * _money(price) for qty, _unit, _desc, price in meta["items"]), 2
    )
    igv = round(subtotal * 0.18, 2)
    return subtotal, igv, round(subtotal + igv, 2)


def _receipt_number(meta: dict[str, Any]) -> str:
    return f"{meta['series']}-{meta['correlative']}"


def _receipt_title(meta: dict[str, Any]) -> str:
    label = "Factura" if meta["type"] == "factura" else "Boleta"
    return f"{label} {_receipt_number(meta)}"


def _build_receipt_pdf(meta: dict[str, Any]) -> bytes:
    import pymupdf

    subtotal, igv, total = _totals(meta)
    document = pymupdf.open()
    page = document.new_page(width=595, height=842)

    def put(x: float, y: float, text: str, size: float = 9.5) -> None:
        page.insert_text((x, y), text, fontname="helv", fontsize=size)

    heading = "FACTURA ELECTR\u00d3NICA" if meta["type"] == "factura" else "BOLETA DE VENTA ELECTR\u00d3NICA"
    put(40, 52, heading, 15)
    put(40, 78, meta["issuer"], 12)
    put(40, 96, f"RUC: {meta['ruc']}")
    put(40, 114, f"Direcci\u00f3n: {meta['address']}")
    put(40, 142, f"Fecha de emisi\u00f3n: {meta['date']}")
    put(250, 142, f"Hora: {meta['time']}")
    put(360, 142, "Moneda: PEN")
    put(40, 162, f"Serie: {meta['series']}    Correlativo: {meta['correlative']}")
    put(40, 182, f"Cliente: {meta['customer_type']} {meta['customer_doc']} {meta['customer']}")
    put(40, 202, f"Forma de pago: {meta['payment']}")
    if meta.get("due_date"):
        put(40, 222, f"Vencimiento: {meta['due_date']}")
    put(40, 252, "Detalle", 11)
    put(40, 270, "Cant.  Unid.  Descripci\u00f3n                                        P. Unit.     Importe")
    y = 290
    for qty, unit, description, price in meta["items"]:
        line_total = _money(qty) * _money(price)
        put(48, y, qty)
        put(88, y, unit)
        put(128, y, description)
        put(392, y, f"{_money(price):.2f}")
        put(470, y, f"{line_total:.2f}")
        y += 20
    y += 18
    put(360, y, f"Subtotal: {subtotal:.2f}")
    put(360, y + 18, f"IGV (18 %): {igv:.2f}")
    put(360, y + 36, f"Total: {total:.2f}", 11)
    payload = document.tobytes()
    document.close()
    return payload


def _build_digital_pdf(text: str) -> bytes:
    import pymupdf

    document = pymupdf.open()
    page = document.new_page(width=595, height=842)
    y = 48
    for line in text.splitlines():
        page.insert_text((40, y), line, fontname="helv", fontsize=10)
        y += 20
    payload = document.tobytes()
    document.close()
    return payload


def _migrate_and_seed(workdir: Path, db_url: str, storage: Path) -> None:
    backend_dir = PROJECT_ROOT / "backend"
    repo_python = _repo_python()
    migrated = subprocess.run(
        [str(repo_python), "-m", "alembic", "upgrade", "head"],
        cwd=backend_dir,
        env={**os.environ, "DOCLENZ_DB_URL": db_url},
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    assert migrated.returncode == 0, migrated.stderr[-2000:]
    seed_script = (
        "import os\n"
        "from sqlalchemy import update\n"
        "from app.adapters.db.engine import make_engine, make_session_factory\n"
        "from app.adapters.db.models import SystemSettings, User\n"
        "from app.adapters.db.seed import seed_database\n"
        "from app.modules.auth.security import hash_password\n"
        "engine = make_engine(os.environ['APP_DB_URL'])\n"
        "sessions = make_session_factory(engine)\n"
        "seed_database(sessions, hash_password(os.environ['DOCLENZ_E2E_ADMIN_PASSWORD']), "
        "hash_password(os.environ['DOCLENZ_E2E_USER_PASSWORD']))\n"
        "with sessions.begin() as session:\n"
        "    session.execute(update(SystemSettings).where(SystemSettings.id == 'default').values("
        "storage_path=os.environ['APP_STORAGE'], quota_bytes=2048*1024*1024, "
        "llm_enabled=False, llm_provider='disabled', semantic_enabled=True))\n"
        "    session.execute(update(User).where(User.username == 'admin').values("
        "display_name=os.environ['APP_ADMIN_DISPLAY'], email=os.environ['APP_ADMIN_EMAIL']))\n"
        "    session.execute(update(User).where(User.username == 'user').values("
        "display_name=os.environ['APP_USER_DISPLAY'], email=os.environ['APP_USER_EMAIL']))\n"
        "engine.dispose(close=True)\n"
    )
    seed_env = {
        **os.environ,
        "APP_DB_URL": db_url,
        "APP_STORAGE": str(storage),
        "APP_ADMIN_DISPLAY": _ADMIN_DISPLAY,
        "APP_USER_DISPLAY": _USER_DISPLAY,
        "APP_ADMIN_EMAIL": _ADMIN_EMAIL,
        "APP_USER_EMAIL": _USER_EMAIL,
        "DOCLENZ_E2E_ADMIN_PASSWORD": ADMIN_PASSWORD,
        "DOCLENZ_E2E_USER_PASSWORD": USER_PASSWORD,
        "PYTHONIOENCODING": "utf-8",
    }
    seeded = subprocess.run(
        [str(repo_python), "-c", seed_script],
        cwd=backend_dir,
        env=seed_env,
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    assert seeded.returncode == 0, seeded.stderr[-2000:]


def _start_server(workdir: Path) -> dict[str, Any]:
    app_root = workdir / "app"
    app_root.mkdir(parents=True)
    (app_root / "VERSION").write_text(f"{EXPECTED_VERSION}\n", encoding="utf-8")
    data_dir = app_root / "data"
    storage = data_dir / "documents"
    storage.mkdir(parents=True)
    db_file = data_dir / "doclenz.db"
    db_url = "sqlite+pysqlite:///" + db_file.as_posix()
    _migrate_and_seed(workdir, db_url, storage)

    port = _free_port()
    origin = f"http://127.0.0.1:{port}"
    env = {
        **os.environ,
        "DOCLENZ_ENV": "production",
        "DOCLENZ_DB_BACKEND": "sqlite",
        "DOCLENZ_DB_URL": db_url,
        "DOCLENZ_AUTH_SECRET": AUTH_SECRET,
        "DOCLENZ_STORAGE_PATH": str(storage),
        "DOCLENZ_STORAGE_QUOTA_MB": "2048",
        "DOCLENZ_FRONTEND_DIST": str(PROJECT_ROOT / "frontend" / "dist"),
        "DOCLENZ_APP_ROOT": str(app_root),
        "DOCLENZ_CORS_ALLOWED_ORIGINS": f"{origin},http://localhost:{port}",
        "DOCLENZ_MANAGED_RESTART": "0",
        "LLM_ENABLED": "false",
        "LLM_PROVIDER": "disabled",
        "FASTEMBED_CACHE_PATH": str(PROJECT_ROOT / "data" / "models" / "embeddings"),
        "HF_HUB_OFFLINE": "1",
    }
    log_path = workdir / "backend.log"
    log_handle = log_path.open("wb")
    process = subprocess.Popen(
        [
            str(_repo_python()),
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=PROJECT_ROOT / "backend",
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    deadline = time.monotonic() + 90.0
    health: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        if process.poll() is not None:
            log_handle.flush()
            raise AssertionError(
                "backend exited early: "
                + log_path.read_text(encoding="utf-8", errors="replace")[-2000:]
            )
        try:
            response = httpx.get(origin + "/api/v1/health", timeout=2.0)
            if response.status_code == 200:
                payload = response.json()
                if payload.get("version") == EXPECTED_VERSION:
                    health = payload
                    break
        except (httpx.HTTPError, ValueError):
            pass
        time.sleep(0.25)
    assert health is not None, f"health did not return version {EXPECTED_VERSION}"
    assert health["llm_enabled"] is False, health
    return {
        "origin": origin,
        "port": port,
        "process": process,
        "log_path": log_path,
        "log_handle": log_handle,
        "app_root": app_root,
        "storage": storage,
        "db_file": db_file,
        "health": health,
    }


def _stop_server(server: dict[str, Any] | None) -> None:
    if server is None:
        return
    process = server["process"]
    if process.poll() is None:
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
    server["log_handle"].close()


def _create_team_user(admin: ApiClient) -> None:
    created = admin.request(
        "POST",
        "/api/v1/users",
        json_body={
            "username": _TEAM_USERNAME,
            "display_name": _TEAM_DISPLAY,
            "email": _TEAM_EMAIL,
            "password": _TEAM_PASSWORD,
        },
    )
    assert created.status == 201, (created.status, created.text()[:300])
    users = expect(admin.request("GET", "/api/v1/users"), 200).json()
    assert len([user for user in users if user["is_active"]]) == 3, users


def _upload_receipt(admin: ApiClient, meta: dict[str, Any], fixtures_dir: Path) -> dict[str, Any]:
    pdf = _build_receipt_pdf(meta)
    filename = f"{meta['key']}-sintetico.pdf"
    (fixtures_dir / filename).write_bytes(pdf)
    title = _receipt_title(meta)
    created = expect(
        admin.request(
            "POST",
            "/api/v1/documents",
            form={"profile_id": meta["type"], "title": title},
            files=[("file", filename, pdf, "application/pdf")],
        ),
        201,
    ).json()
    document_id = str(created["id"])
    subtotal, igv, total = _totals(meta)
    payload = {
        "receipt_type": meta["type"],
        "series": meta["series"],
        "correlative": meta["correlative"],
        "issue_date": meta["date"],
        "issue_time": meta["time"],
        "due_date": meta.get("due_date"),
        "currency": "PEN",
        "payment_method": meta["payment"],
        "issuer_ruc": meta["ruc"],
        "issuer_name": meta["issuer"],
        "issuer_address": meta["address"],
        "customer_doc_type": meta["customer_type"],
        "customer_doc_number": meta["customer_doc"],
        "customer_name": meta["customer"],
        "customer_address": None,
        "subtotal": f"{subtotal:.2f}",
        "tax_igv": f"{igv:.2f}",
        "discount_amount": None,
        "other_charges": None,
        "total_amount": f"{total:.2f}",
        "items": [
            {
                "line_number": index,
                "quantity": qty,
                "unit": unit,
                "description": description,
                "unit_price": price,
                "line_total": f"{_money(qty) * _money(price):.2f}",
            }
            for index, (qty, unit, description, price) in enumerate(meta["items"], start=1)
        ],
        "keep_draft": False,
    }
    patched = expect(
        admin.request(
            "PATCH", f"/api/v1/documents/{document_id}/receipt", json_body=payload
        ),
        200,
    ).json()
    assert patched["review_status"] == "confirmed", patched
    receipt = patched["receipt"]
    assert receipt["issuer_name"] == meta["issuer"], receipt
    assert receipt["receipt_number"] == _receipt_number(meta), receipt
    assert receipt["total_amount"] == f"{total:.2f}", receipt
    return {
        "document_id": document_id,
        "title": title,
        "receipt_number": _receipt_number(meta),
        "issuer_name": meta["issuer"],
        "issue_date": meta["date"],
        "total": f"{total:.2f}",
    }


def _seed_domain_data(server: dict[str, Any], workdir: Path) -> dict[str, Any]:
    origin = server["origin"]
    admin = ApiClient.login(origin, ADMIN_USERNAME, ADMIN_PASSWORD)
    _create_team_user(admin)
    fixtures_dir = workdir / "fixtures"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    uploaded = [_upload_receipt(admin, meta, fixtures_dir) for meta in _RECEIPTS]

    # Respaldo real para que "Respaldos disponibles" muestre un artefacto.
    backup = admin.request("POST", "/api/v1/settings/backup", json_body={})
    assert backup.status in {200, 201}, (backup.status, backup.text()[:300])
    backups = expect(admin.request("GET", "/api/v1/settings/backups"), 200).json()
    assert backups["backups"], backups

    # Dos corridas reales de Evals con IDs diarios AAAAMMDD-XX.
    runs: list[dict[str, Any]] = []
    for _ in range(2):
        run = admin.request("POST", "/api/v1/evals/runs", json_body={})
        assert run.status == 201, (run.status, run.text()[:300])
        body = run.json()
        assert body["status"] == "completed", body
        runs.append(body)
    listing = expect(admin.request("GET", "/api/v1/evals/runs"), 200).json()
    assert listing["total"] >= 2, listing
    for item in listing["items"]:
        assert re.fullmatch(r"\d{8}-\d{2,}", item["id"]), item["id"]

    # Carpeta sintetica para el dialogo "Importar carpeta".
    import_folder = workdir / "carpeta-importar"
    import_folder.mkdir(parents=True)
    for meta in _RECEIPTS[:2]:
        shutil.copy2(
            fixtures_dir / f"{meta['key']}-sintetico.pdf",
            import_folder / f"{meta['key']}-sintetico.pdf",
        )
    (import_folder / "notas.txt").write_text(
        "Nota sintetica que no es un comprobante.\n", encoding="utf-8"
    )

    summary = expect(admin.request("GET", "/api/v1/receipts/summary"), 200).json()
    assert summary["total_count"] == len(_RECEIPTS), summary
    return {
        "admin": admin,
        "uploaded": uploaded,
        "evals": runs,
        "import_folder": import_folder,
        "summary": summary,
    }


def _ensure_locale_theme(page: Any, theme: str) -> None:
    page.wait_for_selector("footer.footer", timeout=30_000)
    lang = page.evaluate("() => document.documentElement.lang")
    if lang != "es":
        english = page.locator(".footer .language-switch button", has_text="Español")
        english.click()
        page.wait_for_function("() => document.documentElement.lang === 'es'")
    switch = page.locator("button.theme-switch")
    switch.wait_for(state="visible", timeout=20_000)
    current = "dark" if switch.get_attribute("aria-checked") == "true" else "light"
    if current != theme:
        switch.click()
    page.wait_for_function(
        "(theme) => document.documentElement.getAttribute('data-theme') === theme",
        arg=theme,
    )
    page.wait_for_function(
        "(expected) => document.querySelector('[data-testid=\"footer-version\"]')"
        "?.textContent?.trim() === expected",
        arg=EXPECTED_FOOTER,
        timeout=30_000,
    )
    page.add_style_tag(
        content=(
            ".footer { position: fixed !important; left: 0; right: 0; bottom: 0; "
            "z-index: 80 !important; }\n"
            "body { padding-bottom: 48px; }\n"
        )
    )
    page.evaluate("() => document.fonts && document.fonts.ready")


def _assert_no_retired_controls(page: Any) -> None:
    assert page.locator("#search-phrase").count() == 0
    assert page.locator("#search-mode").count() == 0
    body = page.locator("body").inner_text()
    for forbidden in _FORBIDDEN_UI_TEXT:
        assert forbidden not in body, forbidden
    assert re.search(r"\bModo\b", body) is None, "control retirado Modo presente"
    assert re.search(r"\bSUNAT\b", body) is None, "SUNAT presente"


def _save(
    page: Any, scene: str, theme: str, *, scroll_y: int = 0
) -> dict[str, Any]:
    page.evaluate("(y) => window.scrollTo(0, y)", scroll_y)
    page.wait_for_timeout(300)
    _assert_no_retired_controls(page)
    footer = page.locator('[data-testid="footer-version"]')
    assert footer.is_visible(), scene
    assert footer.inner_text().strip() == EXPECTED_FOOTER, footer.inner_text()
    name = f"imp-{scene}-{theme}.png"
    destination = IMAGES_DIR / name
    info = capture_png(page, destination)
    assert info["width"] == VIEWPORT["width"], info
    assert info["height"] == VIEWPORT["height"], info
    return {**info, "theme": theme, "version": footer.inner_text().strip()}


_DENSE_VIEWPORT = {"width": 1920, "height": 1200}
_DENSE_SCALE = 0.75


def _login_ui(page: Any, origin: str) -> None:
    page.goto(origin + "/login", wait_until="domcontentloaded")
    page.wait_for_selector("footer.footer", timeout=30_000)
    page.fill("#login-username", ADMIN_USERNAME)
    page.fill("#login-password", ADMIN_PASSWORD)
    page.locator(".login-form button[type=submit]").click()
    page.wait_for_url(origin + "/", timeout=30_000)
    page.wait_for_selector(".app-shell .topbar", timeout=30_000)


def _capture_login(browser: Any, origin: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    context = browser.new_context(viewport=VIEWPORT, locale="es-PE")
    context.add_init_script("localStorage.setItem('doclenz.locale', 'es');")
    page = context.new_page()
    try:
        for theme in ("light", "dark"):
            page.goto(origin + "/login", wait_until="domcontentloaded")
            page.wait_for_selector('[data-testid="login-hero"]', timeout=30_000)
            page.wait_for_selector("footer.footer", timeout=30_000)
            hero_box = page.locator(".login-hero").bounding_box()
            panel_box = page.locator(".login-panel").bounding_box()
            assert hero_box and panel_box, (hero_box, panel_box)
            assert hero_box["x"] + 50 < panel_box["x"], (hero_box, panel_box)
            assert page.locator('[data-testid="login-hero"] h1').inner_text().strip() != ""
            hero_state = page.locator('[data-testid="login-hero"]').get_attribute(
                "data-hero-state"
            )
            assert hero_state in {"image", "fallback"}, hero_state
            _ensure_locale_theme(page, theme)
            results.append(_save(page, "01-login", theme))
    finally:
        context.close()
    return results


def _capture_all(server: dict[str, Any], domain: dict[str, Any]) -> list[dict[str, Any]]:
    origin = server["origin"]
    uploaded: list[dict[str, Any]] = domain["uploaded"]
    uploaded_by_key = dict(zip((meta["key"] for meta in _RECEIPTS), uploaded, strict=True))
    import_folder: Path = domain["import_folder"]
    results: list[dict[str, Any]] = []

    def prepare_home(target: Any) -> None:
        target.goto(origin + "/", wait_until="domcontentloaded")
        target.wait_for_selector(".home-cards", timeout=30_000)
        target.wait_for_selector(".home-recent tbody tr", timeout=30_000)
        cards = target.locator(".home-cards .summary-card").all_inner_texts()
        assert any(str(len(_RECEIPTS)) in text for text in cards), cards
        assert target.locator(".home-recent tbody tr").count() == len(_RECEIPTS)

    def prepare_library(target: Any) -> None:
        target.goto(origin + "/library", wait_until="domcontentloaded")
        counter = target.locator('[data-testid="library-counter"]')
        counter.wait_for(state="visible", timeout=30_000)
        target.wait_for_function(
            "(count) => document.querySelectorAll('[data-testid=\"library-row-select\"]').length === count",
            arg=len(_RECEIPTS),
            timeout=30_000,
        )
        assert f"{len(_RECEIPTS)} comprobantes" in counter.inner_text()
        rows = target.locator(".receipt-table tbody tr")
        dates: list[str] = []
        for index in range(rows.count()):
            cells = rows.nth(index).locator("td").all_inner_texts()
            assert len(cells) >= 8, cells
            issue = cells[4].strip()
            assert re.fullmatch(r"\d{2}-\d{2}-\d{4}", issue), issue
            dates.append(issue)
        assert dates == sorted(
            dates,
            key=lambda value: (value[6:], value[3:5], value[:2]),
            reverse=True,
        ), dates

    def prepare_import_folder(target: Any) -> None:
        prepare_library(target)
        target.get_by_role("button", name="Importar carpeta", exact=True).click()
        dialog = target.locator(".import-folder-dialog")
        dialog.wait_for(state="visible", timeout=20_000)
        dialog.locator('[data-testid="import-folder-input"]').set_input_files(
            str(import_folder)
        )
        selection = dialog.locator(".import-folder-selection")
        selection.wait_for(state="visible", timeout=20_000)
        selection_text = selection.inner_text()
        assert f"Carpeta: {import_folder.name}" in selection_text, selection_text
        assert "Archivos soportados: 2" in selection_text, selection_text
        assert "Archivos ignorados: 1" in selection_text, selection_text
        side = dialog.locator(".import-folder-column-side").bounding_box()
        main = dialog.locator(".import-folder-column-main").bounding_box()
        assert side and main, (side, main)
        assert side["x"] + 20 < main["x"], (side, main)
        assert abs(side["y"] - main["y"]) < 120, (side, main)

    def prepare_viewer(target: Any) -> None:
        document_id = uploaded_by_key["andu"]["document_id"]
        target.goto(origin + f"/documents/{document_id}", wait_until="domcontentloaded")
        target.wait_for_selector(".viewer-grid", timeout=30_000)
        target.wait_for_selector('[data-testid="viewer-zoom-controls"]', timeout=30_000)
        target.wait_for_function(
            """() => {
                const img = document.querySelector('#viewer-panel-image img');
                return !!img && img.complete === true && img.naturalWidth > 0;
            }""",
            timeout=45_000,
        )
        target.locator('[data-testid="viewer-zoom-controls"]').wait_for(
            state="visible", timeout=20_000
        )
        date_node = target.locator("#receipt-issue_date")
        date_value = (
            date_node.input_value()
            if date_node.evaluate("(node) => node.tagName === 'INPUT'")
            else date_node.inner_text().strip()
        )
        assert re.fullmatch(r"\d{2}-\d{2}-\d{4}", date_value), date_value
        assert date_value == "14-05-2026", date_value
        assert target.locator(".receipt-card").count() >= 4

    def prepare_search(target: Any) -> None:
        target.goto(origin + "/search", wait_until="domcontentloaded")
        target.wait_for_selector(".search-form", timeout=30_000)
        target.wait_for_selector('[data-testid="search-initial"]', timeout=20_000)
        assert target.locator("#search-field option").count() == 7
        assert (
            target.locator('label[for="search-field"]').inner_text().strip()
            == "Buscar en:"
        )
        assert target.locator("#search-exact").count() == 1
        assert "Búsqueda exacta (distingue tildes)" in target.locator(
            ".search-exact-toggle"
        ).inner_text()
        for selector in (
            "#search-receipt-type",
            "#search-date-from",
            "#search-date-to",
            "#search-amount-min",
            "#search-amount-max",
        ):
            assert target.locator(selector).is_visible(), selector
        clear = target.locator('[data-testid="search-clear-filters"]')
        assert clear.inner_text().strip() == "Limpiar filtros"
        assert clear.is_disabled()
        target.fill("#search-query", "Inversiones \u00d1and\u00fa S.A.C.")
        target.check("#search-exact")
        with target.expect_response(
            lambda response: "/api/v1/search" in response.url
            and response.request.method == "POST",
            timeout=60_000,
        ) as response_info:
            target.get_by_role("button", name="Buscar", exact=True).click()
        assert response_info.value.status == 200, response_info.value.text()[:300]
        assert "exact=true" in response_info.value.url, response_info.value.url
        target.wait_for_selector('[data-testid="search-result-list"]', timeout=30_000)
        cards = target.locator(".result-list .result-card")
        cards.first.wait_for(state="visible", timeout=30_000)
        assert cards.count() == 1, cards.count()
        assert target.locator(".result-list .citation-link").count() == 1
        assert target.locator(".result-list mark").count() >= 1
        assert clear.is_enabled()

    def prepare_evals(target: Any) -> None:
        target.goto(origin + "/evals", wait_until="domcontentloaded")
        target.wait_for_selector('[data-testid="evals-intro"]', timeout=30_000)
        target.wait_for_selector(".evals-run-id", timeout=30_000)
        ids = [
            text.strip() for text in target.locator(".evals-run-id").all_inner_texts()
        ]
        assert len(ids) >= 2, ids
        assert all(re.fullmatch(r"\d{8}-\d{2,}", value) for value in ids), ids
        target.wait_for_selector(".evals-metrics", timeout=30_000)
        assert target.locator('[data-testid="evals-intro"]').is_visible()

    def prepare_settings(target: Any) -> None:
        target.goto(origin + "/settings", wait_until="domcontentloaded")
        target.wait_for_selector('[role="tab"]#settings-tab-system', timeout=30_000)
        target.locator("#settings-tab-system").click()
        target.wait_for_selector('[data-testid="settings-update-section"]', timeout=30_000)
        target.wait_for_function(
            "() => document.querySelector('[data-testid=\"update-current-version\"]')"
            "?.textContent?.trim() === 'Versión actual: v1.0.0'",
            timeout=30_000,
        )
        target.wait_for_selector('[data-testid="settings-backups"]', timeout=30_000)
        target.wait_for_selector('[data-testid="settings-restore-section"]', timeout=30_000)
        assert target.locator('[data-testid="settings-backups"] li').count() >= 1
        assert target.get_by_role("heading", name="Respaldo", exact=True).count() == 1
        assert (
            target.get_by_role("heading", name="Recuperación", exact=True).count() == 1
        )
        assert (
            target.get_by_role(
                "heading", name="Actualización del sistema", exact=True
            ).count()
            == 1
        )
        assert "Proveedor LLM" not in target.locator("body").inner_text()
        assert target.get_by_role("link", name="Equipo", exact=True).count() == 1
        # P4/privacidad de captura: la linea de ubicacion local del respaldo
        # contiene una ruta absoluta del host; se oculta solo en la captura,
        # sin alterar el producto ni la API.
        target.add_style_tag(
            content=".settings-backup-location { display: none !important; }"
        )
        assert target.locator(".settings-backup-location").is_visible() is False

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)
        try:
            results.extend(_capture_login(browser, origin))
            groups = (
                (
                    VIEWPORT,
                    1.0,
                    (
                        ("02-home-summary", prepare_home, 0),
                        ("03-library-receipts", prepare_library, 24),
                        ("04-import-folder", prepare_import_folder, 0),
                        ("05-viewer-receipt-items", prepare_viewer, 0),
                    ),
                ),
                (
                    _DENSE_VIEWPORT,
                    _DENSE_SCALE,
                    (
                        ("06-search-citations", prepare_search, 170),
                        ("07-evals", prepare_evals, 160),
                        ("08-settings-team", prepare_settings, 560),
                    ),
                ),
            )
            for viewport, scale, scenes in groups:
                context = browser.new_context(
                    viewport=viewport,
                    device_scale_factor=scale,
                    locale="es-PE",
                )
                context.add_init_script("localStorage.setItem('doclenz.locale', 'es');")
                page = context.new_page()
                page_errors: list[str] = []
                server_errors: list[str] = []
                page.on("pageerror", lambda error: page_errors.append(str(error)))
                page.on(
                    "response",
                    lambda response: server_errors.append(
                        f"{response.status} {response.url}"
                    )
                    if response.status >= 500
                    else None,
                )
                try:
                    _login_ui(page, origin)
                    for theme in ("light", "dark"):
                        for scene, prepare, scroll_y in scenes:
                            page.goto(origin + "/", wait_until="domcontentloaded")
                            page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                            _ensure_locale_theme(page, theme)
                            prepare(page)
                            _ensure_locale_theme(page, theme)
                            results.append(_save(page, scene, theme, scroll_y=scroll_y))
                    assert page_errors == [], page_errors
                    assert server_errors == [], server_errors
                finally:
                    context.close()
        finally:
            browser.close()

    assert len(results) == len(SCREENSHOTS), (len(results), len(SCREENSHOTS))
    assert {item["file"] for item in results} == set(SCREENSHOTS), results
    assert all(item["width"] == 1440 and item["height"] == 900 for item in results)
    assert all(item["bytes"] >= 2500 and item["readable"] for item in results)
    return results


def _verify_images_dir() -> dict[str, Any]:
    files = sorted(IMAGES_DIR.glob("imp-*.png"))
    names = [path.name for path in files]
    assert names == sorted(SCREENSHOTS), (names, sorted(SCREENSHOTS))
    details = []
    for path in files:
        info = _png_size(path)
        assert info == (1440, 900), (path.name, info)
        size = path.stat().st_size
        assert size >= 2500, (path.name, size)
        details.append(
            {
                "file": path.name,
                "bytes": size,
                "width": info[0],
                "height": info[1],
                "sha256": _sha256_file(path),
            }
        )
    return {"count": len(details), "files": details}


def generate_final_screenshots() -> dict[str, Any]:
    assert (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8").strip() == EXPECTED_VERSION
    assert (PROJECT_ROOT / "frontend" / "dist" / "index.html").is_file()
    TESTS_TMP.mkdir(parents=True, exist_ok=True)
    workdir = TESTS_TMP / f"final-screenshots-{uuid4().hex[:12]}"
    workdir.mkdir(parents=True)
    server: dict[str, Any] | None = None
    try:
        server = _start_server(workdir)
        domain = _seed_domain_data(server, workdir)
        captures = _capture_all(server, domain)
        verified = _verify_images_dir()
        return {
            "version": EXPECTED_VERSION,
            "origin": server["origin"],
            "captures": captures,
            "images": verified,
        }
    finally:
        _stop_server(server)
        shutil.rmtree(workdir, ignore_errors=True)


@pytest.mark.skipif(
    not (os.name == "nt" and shutil.which("wscript.exe") is not None),
    reason="Capturas reales con backend/frontend/dist solo disponibles en Windows",
)
def test_final_screenshots_v100() -> None:
    result = generate_final_screenshots()
    assert result["images"]["count"] == 16


if __name__ == "__main__":
    summary = generate_final_screenshots()
    print(json.dumps({"count": summary["images"]["count"], "version": summary["version"]}, ensure_ascii=False))
