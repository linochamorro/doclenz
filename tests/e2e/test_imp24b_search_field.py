"""IMP24B-T02 (CA-01/CA-02): busqueda por campo y exacta en vivo (Playwright real, 0 mocks).

Entorno aislado con backend real `v1.0.6` (SQLite/almacen bajo `tests/.tmp`,
puerto efimero), frontend real `frontend/dist`, login real admin/user y datos
100 % sinteticos creados por API real. Verifica:

- `#search-field` y `#search-exact` visibles directamente bajo la barra,
  etiqueta ES/EN y exactamente 7 opciones.
- Caso real `issuer_name="BOTICA PROCERES FARMA"` con `document.title`
  obsoleto `"Boleta B001-00025891 — BOTICA PRÓCERES FARMA"`: excluido con
  `exact=True` y `q="BOTICA PRÓCERES FARMA"` en `Todos los campos` y en
  `Razón social del emisor`; solo devuelve el comprobante con `PRÓCERES` real
  en `issuer_name`.
- Aislamiento por los 6 campos (positivo y negativo) sin contaminar con otros
  campos; normalizacion de tildes por campo con `exact=False`; hibrido
  conservado en `Todos los campos` con `exact=False`.
- Resaltado `<mark>` solo de la frase completa, nunca palabras sueltas.
- Persistencia/restauracion de `field` + `exact` con «← Atrás», edicion en
  lote sobre resultados filtrados y titulo coherente tras editar `issuer_name`.
- 360 px Claro/Oscuro ES/EN sin overflow; 0 `pageerror`, 0 HTTP 5xx.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
from datetime import date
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
    USER_PASSWORD,
    USER_USERNAME,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TESTS_TMP = PROJECT_ROOT / "tests" / ".tmp"
EVIDENCE_DIR = (
    Path(os.environ["DOCLENZ_IMP24B_EVIDENCE_DIR"]).resolve()
    if os.environ.get("DOCLENZ_IMP24B_EVIDENCE_DIR")
    else None
)
EVIDENCE_PREFIX = os.environ.get("DOCLENZ_IMP24B_EVIDENCE_PREFIX", "IMP24B-T02-tester")

_EXPECTED_VERSION = "1.0.6"
_ACCENTED_ISSUER = "BOTICA PRÓCERES FARMA"
_PLAIN_ISSUER = "BOTICA PROCERES FARMA"
_STALE_TITLE = "Boleta B001-00025891 — BOTICA PRÓCERES FARMA"
_NOISE_ISSUER = "EMISOR DISTINTO S.A.C."

_OPTIONS_ES = [
    ["all", "Todos los campos"],
    ["issuer_name", "Razón social del emisor"],
    ["issuer_ruc", "RUC del emisor"],
    ["customer_name", "Nombre del cliente"],
    ["customer_doc_number", "Documento del cliente"],
    ["receipt_number", "N.º de comprobante"],
    ["items", "Productos / ítems"],
]
_OPTIONS_EN = [
    ["all", "All fields"],
    ["issuer_name", "Issuer legal name"],
    ["issuer_ruc", "Issuer RUC"],
    ["customer_name", "Customer name"],
    ["customer_doc_number", "Customer document"],
    ["receipt_number", "Receipt number"],
    ["items", "Products / items"],
]

_WINDOWS_READY = (
    os.name == "nt"
    and shutil.which("powershell.exe") is not None
    and shutil.which("wscript.exe") is not None
)


def _sanitize_value(value: Any, replacements: dict[str, str]) -> Any:
    if isinstance(value, str):
        result = value
        for old, new in replacements.items():
            if old:
                result = result.replace(old, new)
        return result
    if isinstance(value, list):
        return [_sanitize_value(item, replacements) for item in value]
    if isinstance(value, dict):
        return {str(key): _sanitize_value(item, replacements) for key, item in value.items()}
    return value


def _write_evidence(name: str, payload: dict[str, Any], replacements: dict[str, str]) -> None:
    if EVIDENCE_DIR is None:
        return
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    normalized = _sanitize_value(payload, replacements)
    (EVIDENCE_DIR / name).write_text(
        json.dumps(normalized, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _screenshot(page: Any, filename: str) -> dict[str, Any]:
    if EVIDENCE_DIR is None:
        return {"captured": False}
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    destination = EVIDENCE_DIR / filename
    page.screenshot(path=str(destination), animations="disabled")
    return {"captured": True, "file": filename, "bytes": destination.stat().st_size}


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def _netstat_listening_pids(port: int) -> set[int]:
    try:
        result = subprocess.run(
            ["netstat", "-ano", "-p", "tcp"],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return set()
    pids: set[int] = set()
    suffix = f":{port}"
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[0].upper() != "TCP":
            continue
        if not parts[1].endswith(suffix) or not parts[2].endswith(":0"):
            continue
        pid = parts[-1]
        if pid.isdigit() and int(pid) > 0:
            pids.add(int(pid))
    return pids


def _kill_tree(pid: int) -> None:
    if pid <= 0:
        return
    try:
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        pass


def _cleanup_workdir(workdir: Path, port: int) -> None:
    deadline = time.monotonic() + 12.0
    while time.monotonic() < deadline:
        pids = _netstat_listening_pids(port)
        if not pids and not _port_open(port):
            break
        for pid in pids:
            _kill_tree(pid)
        time.sleep(0.25)
    for _ in range(40):
        if not workdir.exists():
            break
        shutil.rmtree(workdir, ignore_errors=True)
        if workdir.exists():
            time.sleep(0.25)
    try:
        TESTS_TMP.rmdir()
    except OSError:
        pass
    assert not workdir.exists(), "isolated workdir was not removed"


def _measure_overflow(page: Any) -> int:
    return int(
        page.evaluate(
            """() => Math.max(
                document.documentElement.scrollWidth - document.documentElement.clientWidth,
                document.body.scrollWidth - document.body.clientWidth,
            )"""
        )
    )


def _new_tracked_page(
    browser: Any,
    *,
    viewport: dict[str, int] | None = None,
    theme: str = "light",
    locale: str = "es-ES",
) -> tuple[Any, Any, dict[str, list[Any]]]:
    context = browser.new_context(
        viewport=viewport or {"width": 1440, "height": 900},
        locale=locale,
        color_scheme=theme,
    )
    page = context.new_page()
    events: dict[str, list[Any]] = {
        "page_errors": [],
        "console_errors": [],
        "server_errors": [],
        "requests": [],
        "search_requests": [],
    }
    page.on("pageerror", lambda error: events["page_errors"].append(str(error)))

    def on_console(message: Any) -> None:
        if message.type == "error":
            events["console_errors"].append(message.text)

    def on_response(response: Any) -> None:
        if response.status >= 500:
            events["server_errors"].append(
                f"HTTP {response.status} {response.request.method} {response.url}"
            )

    def on_request(request: Any) -> None:
        events["requests"].append(f"{request.method} {request.url}")
        if request.method == "POST" and "/api/v1/search" in request.url:
            try:
                body = request.post_data_json
            except Exception:
                body = None
            events["search_requests"].append({"url": request.url, "body": body})

    page.on("console", on_console)
    page.on("response", on_response)
    page.on("request", on_request)
    return context, page, events


def _login_ui(page: Any, origin: str, username: str, password: str) -> None:
    page.goto(origin + "/login", wait_until="domcontentloaded")
    page.wait_for_selector("footer.footer", timeout=30_000)
    page.fill("#login-username", username)
    page.fill("#login-password", password)
    page.locator(".login-form button[type=submit]").click()
    page.wait_for_url(origin + "/", timeout=30_000)
    page.wait_for_selector(".app-shell .topbar", timeout=30_000)


def _set_language(page: Any, label: str, code: str) -> None:
    if page.locator("html").get_attribute("lang") == code:
        return
    page.get_by_role("button", name=label, exact=True).click()
    page.wait_for_function("(code) => document.documentElement.lang === code", arg=code)


def _set_theme(page: Any, theme: str) -> None:
    switch = page.locator("button.theme-switch")
    checked = switch.get_attribute("aria-checked") == "true"
    if (theme == "dark") != checked:
        switch.click()
    page.wait_for_function(
        "(theme) => document.documentElement.getAttribute('data-theme') === theme",
        arg=theme,
    )


def _submit_search(page: Any) -> None:
    page.locator(".search-form button[type=submit]").click()


def _wait_search(
    page: Any,
    *,
    exact: bool,
    field: str = "all",
    action: Any,
) -> tuple[Any, dict[str, Any]]:
    def matches(response: Any) -> bool:
        if "/api/v1/search" not in response.url or response.request.method != "POST":
            return False
        url = response.url
        if exact and "exact=true" not in url:
            return False
        if not exact and "exact=true" in url:
            return False
        if field == "all":
            return "field=" not in url
        return f"field={field}" in url

    with page.expect_response(matches, timeout=90_000) as response_info:
        action()
    response = response_info.value
    assert response.status == 200, (response.status, response.text()[:400])
    return response, response.json()


def _wait_card_count(page: Any, expected: int) -> None:
    page.wait_for_function(
        "(count) => document.querySelectorAll('.result-list .result-card').length === count",
        arg=expected,
        timeout=60_000,
    )


def _run_search(
    page: Any,
    *,
    query: str,
    field: str,
    exact: bool,
) -> tuple[Any, dict[str, Any]]:
    page.select_option("#search-field", field)
    page.fill("#search-query", query)
    if exact:
        page.check("#search-exact")
    else:
        page.uncheck("#search-exact")
    return _wait_search(
        page, exact=exact, field=field, action=lambda: _submit_search(page)
    )


def _api_search(
    client: ApiClient,
    query: str,
    *,
    field: str = "all",
    exact: bool = False,
) -> dict[str, Any]:
    params: list[str] = []
    if exact:
        params.append("exact=true")
    if field != "all":
        params.append(f"field={field}")
    path = "/api/v1/search" + ("?" + "&".join(params) if params else "")
    return expect(
        client.request("POST", path, json_body={"query": query, "mode": "hybrid", "page_size": 1000}),
        200,
    ).json()


def _digital_pdf(text_content: str) -> bytes:
    import pymupdf

    document = pymupdf.open()
    page = document.new_page(width=595, height=842)
    y = 40
    for line in text_content.splitlines():
        page.insert_text((40, y), line, fontname="helv", fontsize=11)
        y += 22
    payload = document.tobytes()
    document.close()
    return payload


def _seed_isolated_production(workdir: Path, *, port: int) -> dict[str, Any]:
    app_root = workdir / "app"
    app_root.mkdir(parents=True)
    (app_root / "VERSION").write_text(f"{_EXPECTED_VERSION}\n", encoding="utf-8")
    data_dir = app_root / "data"
    storage = data_dir / "documents"
    storage.mkdir(parents=True)
    db_file = data_dir / "doclenz.db"
    db_url = "sqlite+pysqlite:///" + db_file.as_posix()
    repo_python = PROJECT_ROOT / "backend" / ".venv" / "Scripts" / "python.exe"
    if not repo_python.is_file():
        repo_python = Path(sys.executable)
    backend_dir = PROJECT_ROOT / "backend"

    migrate_env = os.environ.copy()
    migrate_env["DOCLENZ_DB_URL"] = db_url
    migrated = subprocess.run(
        [str(repo_python), "-m", "alembic", "upgrade", "head"],
        cwd=backend_dir,
        env=migrate_env,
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
        "from app.adapters.db.models import SystemSettings\n"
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
        "engine.dispose(close=True)\n"
    )
    seed_env = os.environ.copy()
    seed_env.update(
        {
            "APP_DB_URL": db_url,
            "APP_STORAGE": str(storage),
            "DOCLENZ_E2E_ADMIN_PASSWORD": ADMIN_PASSWORD,
            "DOCLENZ_E2E_USER_PASSWORD": USER_PASSWORD,
            "FASTEMBED_CACHE_PATH": str(PROJECT_ROOT / "data" / "models" / "embeddings"),
            "HF_HUB_OFFLINE": "1",
        }
    )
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

    origin = f"http://127.0.0.1:{port}"
    server_env = os.environ.copy()
    server_env.update(
        {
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
    )
    log_path = workdir / "backend.log"
    log_handle = log_path.open("wb")
    process = subprocess.Popen(
        [
            str(repo_python),
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=backend_dir,
        env=server_env,
        stdin=subprocess.DEVNULL,
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    started = time.monotonic()
    deadline = started + 90.0
    health: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        if process.poll() is not None:
            log_handle.flush()
            raise AssertionError(
                "isolated production server exited early: "
                + log_path.read_text(encoding="utf-8", errors="replace")[-2000:]
            )
        try:
            response = httpx.get(origin + "/api/v1/health", timeout=2.0)
            if response.status_code == 200:
                payload = response.json()
                if payload.get("version") == _EXPECTED_VERSION:
                    health = payload
                    break
        except (httpx.HTTPError, ValueError):
            pass
        time.sleep(0.25)
    assert health is not None, "health did not return version 1.0.6"
    return {
        "app_root": app_root,
        "data_dir": data_dir,
        "storage": storage,
        "db_file": db_file,
        "db_url": db_url,
        "origin": origin,
        "port": port,
        "process": process,
        "log_path": log_path,
        "log_handle": log_handle,
        "health": health,
        "health_seconds": round(time.monotonic() - started, 3),
    }


def _upload_custom_receipt(
    client: ApiClient,
    *,
    key: str,
    title: str,
    receipt_type: str,
    series: str,
    correlative: str,
    issuer_name: str,
    issuer_ruc: str,
    customer_name: str,
    customer_doc_number: str,
    items: list[str],
    issue_date: str,
    total_amount: str,
    extra_text: str = "",
) -> dict[str, Any]:
    if receipt_type == "boleta":
        template = (
            "BOLETA DE VENTA ELECTRONICA\n"
            f"RUC: {issuer_ruc}\n"
            f"Emisor: {issuer_name}\n"
            "Direccion: Av. Sintetica 100, Lima\n"
            f"Fecha de emision: {issue_date}\n"
            "Hora: 09:30\n"
            "MONEDA: PEN\n"
            f"Serie {series}-{correlative}\n"
            f"CLIENTE: DNI {customer_doc_number} {customer_name}\n"
            "Subtotal: 100.00\n"
            "IGV: 18.00\n"
            f"Total: {total_amount}\n"
            "1 UNI Servicio sintetico 100.00 100.00\n"
        )
    else:
        template = (
            "FACTURA ELECTRONICA\n"
            f"RUC: {issuer_ruc}\n"
            f"RAZON SOCIAL: {issuer_name}\n"
            "DIRECCION: Av. Sintetica 100, Lima\n"
            f"FECHA DE EMISION: {issue_date}\n"
            "MONEDA: PEN\n"
            f"SERIE: {series}  CORRELATIVO: {correlative}\n"
            f"CLIENTE: DNI {customer_doc_number} {customer_name}\n"
            "SUBTOTAL: 100.00\n"
            "IGV: 18.00\n"
            f"TOTAL: {total_amount}\n"
            "1 UNI Servicio sintetico 100.00 100.00\n"
        )
    if extra_text:
        template += extra_text + "\n"
    pdf = _digital_pdf(template)
    created = expect(
        client.request(
            "POST",
            "/api/v1/documents",
            form={"profile_id": receipt_type, "title": title},
            files=[("file", f"imp24b-{key}.pdf", pdf, "application/pdf")],
        ),
        201,
    ).json()
    document_id = str(created["id"])
    total = float(total_amount)
    subtotal = round(total / 1.18, 2)
    igv = round(total - subtotal, 2)
    payload = {
        "receipt_type": receipt_type,
        "series": series,
        "correlative": correlative,
        "issue_date": issue_date,
        "issue_time": None,
        "due_date": None,
        "currency": "PEN",
        "payment_method": "Contado",
        "issuer_ruc": issuer_ruc,
        "issuer_name": issuer_name,
        "issuer_address": "Av. Sintetica 100, Lima",
        "customer_doc_type": "DNI",
        "customer_doc_number": customer_doc_number,
        "customer_name": customer_name,
        "customer_address": None,
        "subtotal": f"{subtotal:.2f}",
        "tax_igv": f"{igv:.2f}",
        "discount_amount": None,
        "other_charges": None,
        "total_amount": f"{total:.2f}",
        "items": [
            {
                "line_number": index,
                "quantity": "1",
                "unit": "UNI",
                "description": description,
                "unit_price": "50.00",
                "line_total": "50.00",
            }
            for index, description in enumerate(items, start=1)
        ],
        "keep_draft": False,
    }
    patched = expect(
        client.request(
            "PATCH", f"/api/v1/documents/{document_id}/receipt", json_body=payload
        ),
        200,
    ).json()
    receipt = patched["receipt"]
    assert patched["review_status"] == "confirmed", patched
    assert receipt["issuer_name"] == issuer_name, receipt
    assert receipt["issuer_ruc"] == issuer_ruc, receipt
    assert receipt["customer_name"] == customer_name, receipt
    assert receipt["customer_doc_number"] == customer_doc_number, receipt
    assert receipt["receipt_number"] == f"{series}-{correlative}", receipt
    assert [item["description"] for item in receipt["items"]] == items, receipt
    return {
        "document_id": document_id,
        "receipt_number": f"{series}-{correlative}",
        "issuer_name": issuer_name,
        "issuer_ruc": issuer_ruc,
        "customer_name": customer_name,
        "customer_doc_number": customer_doc_number,
        "items": items,
        "receipt_type": receipt_type,
    }


def _card_text(page: Any, document_id: str) -> str:
    locator = page.locator(
        f'.result-card:has(a[href^="/documents/{document_id}"])'
    ).first
    locator.wait_for(state="visible", timeout=30_000)
    return locator.inner_text().strip()


def _card_result_title(page: Any, document_id: str) -> str:
    locator = page.locator(
        f'.result-card:has(a[href^="/documents/{document_id}"]) .result-title'
    ).first
    locator.wait_for(state="visible", timeout=30_000)
    return locator.inner_text().strip()


def _assert_scope_controls_under_bar(page: Any) -> dict[str, Any]:
    return page.evaluate(
        """() => {
            const query = document.querySelector('#search-query').getBoundingClientRect();
            const scope = document.querySelector('.search-scope-row');
            const scopeBox = scope.getBoundingClientRect();
            const fieldset = document.querySelector('.filter-fieldset').getBoundingClientRect();
            const field = document.querySelector('#search-field');
            const exact = document.querySelector('#search-exact');
            const fieldBox = field.getBoundingClientRect();
            const exactBox = exact.getBoundingClientRect();
            const fieldsetContains = (node) => !!node.closest('.filter-fieldset');
            return {
                queryBottom: query.bottom,
                scopeTop: scopeBox.top,
                fieldsetTop: fieldset.top,
                fieldVisible: fieldBox.width > 0 && fieldBox.height > 0,
                exactVisible: exactBox.width > 0 && exactBox.height > 0,
                fieldInFieldset: fieldsetContains(field),
                exactInFieldset: fieldsetContains(exact),
                exactCount: document.querySelectorAll('#search-exact').length,
                fieldCount: document.querySelectorAll('#search-field').length,
                fieldLabel: document.querySelector('label[for="search-field"]')?.textContent?.trim(),
                exactLabel: document.querySelector('label[for="search-exact"]')?.textContent?.trim(),
                options: Array.from(document.querySelectorAll('#search-field option')).map(
                    (option) => [option.value, option.textContent.trim()]
                ),
            };
        }"""
    )


@pytest.mark.skipif(
    not _WINDOWS_READY,
    reason="Servidor aislado real y Playwright solo disponible en Windows",
)
def test_imp24b_ca01_ca02_search_field_exact_live_playwright() -> None:
    port = _free_port()
    workdir = TESTS_TMP / f"imp24b-search-{uuid4().hex[:16]}"
    workdir.mkdir(parents=True)
    replacements: dict[str, str] = {}
    server: dict[str, Any] | None = None
    try:
        server = _seed_isolated_production(workdir, port=port)
        origin = server["origin"]
        app_root: Path = server["app_root"]
        replacements = {
            str(PROJECT_ROOT): "<PROJECT_ROOT>",
            PROJECT_ROOT.as_posix(): "<PROJECT_ROOT>",
            str(app_root): "<ISO_ROOT>",
            app_root.as_posix(): "<ISO_ROOT>",
            str(workdir): "<WORKDIR>",
            workdir.as_posix(): "<WORKDIR>",
            origin: "<ISO_ORIGIN>",
        }
        admin = ApiClient.login(origin, ADMIN_USERNAME, ADMIN_PASSWORD)
        user = ApiClient.login(origin, USER_USERNAME, USER_PASSWORD)
        assert user.request("GET", "/api/v1/auth/me").status == 200

        real_doc = _upload_custom_receipt(
            admin,
            key="real",
            title="Factura sintetica real",
            receipt_type="factura",
            series="F100",
            correlative="00000101",
            issuer_name=_ACCENTED_ISSUER,
            issuer_ruc="20555555551",
            customer_name="CLIENTE ALFA ÚNICO",
            customer_doc_number="70888999",
            items=["JARABE PEDIÁTRICO ZETA"],
            issue_date="2026-06-10",
            total_amount="118.00",
        )
        stale_doc = _upload_custom_receipt(
            admin,
            key="stale",
            title=_STALE_TITLE,
            receipt_type="boleta",
            series="B001",
            correlative="00025891",
            issuer_name=_PLAIN_ISSUER,
            issuer_ruc="20666666662",
            customer_name="CLIENTE BETA",
            customer_doc_number="70999001",
            items=["GASA ESTÉRIL OMEGA"],
            issue_date="2026-06-11",
            total_amount="120.00",
        )
        noise_doc = _upload_custom_receipt(
            admin,
            key="noise",
            title="Factura sintetica ruido OCR",
            receipt_type="factura",
            series="F300",
            correlative="00000300",
            issuer_name=_NOISE_ISSUER,
            issuer_ruc="20888888884",
            customer_name="CLIENTE NOISE",
            customer_doc_number="71000111",
            items=["SERVICIO DE ASEO"],
            issue_date="2026-06-26",
            total_amount="120.00",
            extra_text=f"Observacion OCR: {_ACCENTED_ISSUER}",
        )
        gamma_doc = _upload_custom_receipt(
            admin,
            key="gamma",
            title="Factura sintetica gamma",
            receipt_type="factura",
            series="F200",
            correlative="00000200",
            issuer_name="FARMACIA GAMMA ÚNICA",
            issuer_ruc="20777777773",
            customer_name="CONSUMIDOR FINAL GAMMA",
            customer_doc_number="71112223",
            items=["CREMA DÉRMICA GAMMA"],
            issue_date="2026-06-27",
            total_amount="130.00",
        )
        # Estado sintetico equivalente a v1.0.5: `document.title` obsoleto con
        # "BOTICA PRÓCERES FARMA" mientras el `issuer_name` real no lleva tilde.
        connection = sqlite3.connect(
            f"file:{server['db_file'].as_posix()}?mode=rw", uri=True, timeout=30
        )
        try:
            connection.execute(
                "UPDATE documents SET title = ? WHERE id = ?",
                (_STALE_TITLE, stale_doc["document_id"]),
            )
            connection.commit()
            stored_title = connection.execute(
                "SELECT title FROM documents WHERE id = ?", (stale_doc["document_id"],)
            ).fetchone()
        finally:
            connection.close()
        assert stored_title == (_STALE_TITLE,), stored_title
        stale_detail = expect(
            admin.request("GET", f"/api/v1/documents/{stale_doc['document_id']}"), 200
        ).json()
        assert stale_detail["title"] == _STALE_TITLE, stale_detail["title"]
        assert stale_detail["receipt"]["issuer_name"] == _PLAIN_ISSUER

        all_ids = {
            real_doc["document_id"],
            stale_doc["document_id"],
            noise_doc["document_id"],
            gamma_doc["document_id"],
        }
        listing = expect(admin.request("GET", "/api/v1/documents"), 200).json()
        assert listing["total"] == 4, listing["total"]
        assert {item["id"] for item in listing["items"]} == all_ids

        field_tokens: dict[str, tuple[str, str]] = {
            "issuer_name": (_ACCENTED_ISSUER, real_doc["document_id"]),
            "issuer_ruc": ("20555555551", real_doc["document_id"]),
            "customer_name": ("CLIENTE ALFA ÚNICO", real_doc["document_id"]),
            "customer_doc_number": ("70888999", real_doc["document_id"]),
            "receipt_number": ("F100-00000101", real_doc["document_id"]),
            "items": ("JARABE PEDIÁTRICO ZETA", real_doc["document_id"]),
        }
        cross_tokens: dict[str, str] = {
            "issuer_name": "JARABE PEDIÁTRICO ZETA",
            "issuer_ruc": "CLIENTE ALFA ÚNICO",
            "customer_name": "F100-00000101",
            "customer_doc_number": "20555555551",
            "receipt_number": "70888999",
            "items": _ACCENTED_ISSUER,
        }

        # --- Contrato API explicito (backend real, 0 mocks) ---
        api_exact_all = _api_search(admin, _ACCENTED_ISSUER, field="all", exact=True)
        assert api_exact_all["total"] == 1, api_exact_all
        assert [item["document_id"] for item in api_exact_all["items"]] == [
            real_doc["document_id"]
        ]
        exact_item = api_exact_all["items"][0]
        assert exact_item["title"] == f"Factura F100-00000101 — {_ACCENTED_ISSUER}"
        assert exact_item["title"] in exact_item["citation"]
        assert "PRÓCERES" not in api_exact_all["items"][0]["title"].replace(
            _ACCENTED_ISSUER, ""
        )

        api_exact_issuer = _api_search(
            admin, _ACCENTED_ISSUER, field="issuer_name", exact=True
        )
        assert api_exact_issuer["total"] == 1, api_exact_issuer
        assert [item["document_id"] for item in api_exact_issuer["items"]] == [
            real_doc["document_id"]
        ]

        api_exact_plain_all = _api_search(admin, _PLAIN_ISSUER, field="all", exact=True)
        assert api_exact_plain_all["total"] == 1, api_exact_plain_all
        assert [
            item["document_id"] for item in api_exact_plain_all["items"]
        ] == [stale_doc["document_id"]]
        stale_title = api_exact_plain_all["items"][0]["title"]
        assert stale_title == f"Boleta B001-00025891 — {_PLAIN_ISSUER}", stale_title
        assert "PRÓCERES" not in stale_title
        assert stale_title in api_exact_plain_all["items"][0]["citation"]
        assert _STALE_TITLE not in api_exact_plain_all["items"][0]["citation"]

        api_exact_plain_issuer = _api_search(
            admin, _PLAIN_ISSUER, field="issuer_name", exact=True
        )
        assert api_exact_plain_issuer["total"] == 1, api_exact_plain_issuer
        assert [
            item["document_id"] for item in api_exact_plain_issuer["items"]
        ] == [stale_doc["document_id"]]

        # Aislamiento positivo/negativo por cada uno de los 6 campos.
        api_isolation: dict[str, Any] = {}
        for field, (token, expected_id) in field_tokens.items():
            positive = _api_search(admin, token, field=field, exact=True)
            assert positive["total"] == 1, (field, positive)
            assert [item["document_id"] for item in positive["items"]] == [expected_id], field
            negative = _api_search(admin, cross_tokens[field], field=field, exact=True)
            assert negative["total"] == 0, (field, cross_tokens[field], negative)
            api_isolation[field] = {
                "positive_total": positive["total"],
                "positive_document_id": expected_id,
                "cross_query": cross_tokens[field],
                "cross_total": negative["total"],
            }

        # exact=False + campo concreto: normaliza tildes sin contaminar.
        api_norm_issuer = _api_search(
            admin, "BOTICA PROCERES FARMA", field="issuer_name", exact=False
        )
        assert api_norm_issuer["total"] == 2, api_norm_issuer
        assert {item["document_id"] for item in api_norm_issuer["items"]} == {
            real_doc["document_id"],
            stale_doc["document_id"],
        }
        api_norm_items = _api_search(
            admin, "JARABE PEDIATRICO ZETA", field="items", exact=False
        )
        assert api_norm_items["total"] == 1, api_norm_items
        assert [item["document_id"] for item in api_norm_items["items"]] == [
            real_doc["document_id"]
        ]

        # exact=False + all: conserva el flujo hibrido (incluye ruido solo-OCR).
        api_hybrid = _api_search(admin, "BOTICA", field="all", exact=False)
        hybrid_ids = {item["document_id"] for item in api_hybrid["items"]}
        assert api_hybrid["total"] >= 3, api_hybrid
        assert {
            real_doc["document_id"],
            stale_doc["document_id"],
            noise_doc["document_id"],
        } <= hybrid_ids, hybrid_ids
        assert hybrid_ids <= all_ids, hybrid_ids

        events: dict[str, list[Any]] = {}
        captures: dict[str, Any] = {}
        ui: dict[str, Any] = {}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)
            context, page, events = _new_tracked_page(browser)
            try:
                _login_ui(page, origin, ADMIN_USERNAME, ADMIN_PASSWORD)
                page.goto(origin + "/search", wait_until="domcontentloaded")
                page.wait_for_selector(".search-form", timeout=30_000)

                # Controles visibles directamente bajo la barra, 7 opciones ES.
                controls = _assert_scope_controls_under_bar(page)
                assert controls["fieldVisible"] and controls["exactVisible"], controls
                assert controls["fieldInFieldset"] is False, controls
                assert controls["exactInFieldset"] is False, controls
                assert controls["exactCount"] == 1 and controls["fieldCount"] == 1, controls
                assert controls["scopeTop"] >= controls["queryBottom"] - 1, controls
                assert controls["scopeTop"] < controls["fieldsetTop"], controls
                assert controls["fieldLabel"] == "Buscar en:", controls
                assert controls["exactLabel"] == "Búsqueda exacta (distingue tildes)", controls
                assert controls["options"] == _OPTIONS_ES, controls["options"]
                assert page.get_by_role(
                    "checkbox", name="Búsqueda exacta (distingue tildes)", exact=True
                ).count() == 1
                captures["desktop_light_es"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-ca02-search-field-1440-light-es.png"
                )
                ui["controls_under_bar"] = controls

                # Operable con teclado.
                checkbox = page.locator("#search-exact")
                checkbox.focus()
                page.keyboard.press("Space")
                assert checkbox.is_checked() is True
                page.keyboard.press("Space")
                assert checkbox.is_checked() is False

                # Caso real: exact=True + Todos los campos excluye titulo obsoleto.
                response, body = _run_search(
                    page, query=_ACCENTED_ISSUER, field="all", exact=True
                )
                assert response.url.find("exact=true") >= 0
                assert "field=" not in response.url
                assert body["total"] == 1, body
                assert [item["document_id"] for item in body["items"]] == [
                    real_doc["document_id"]
                ]
                _wait_card_count(page, 1)
                result_list = page.locator('[data-testid="search-result-list"]')
                result_text = result_list.inner_text()
                assert _ACCENTED_ISSUER in result_text
                assert _STALE_TITLE not in result_text
                assert _PLAIN_ISSUER not in result_text
                assert _NOISE_ISSUER not in result_text
                marks = [
                    text.casefold() for text in result_list.locator("mark").all_inner_texts()
                ]
                assert marks, "exact search produced no marks"
                assert all(mark == _ACCENTED_ISSUER.casefold() for mark in marks), marks
                assert not any(mark in {"botica", "farma", "próceres", "proceres"} for mark in marks)
                assert _card_result_title(page, real_doc["document_id"]) == "F100-00000101"
                assert (
                    f"Factura F100-00000101 — {_ACCENTED_ISSUER}"
                    in _card_text(page, real_doc["document_id"])
                )
                assert result_list.locator(
                    f'a[href^="/documents/{stale_doc["document_id"]}"]'
                ).count() == 0
                ui["exact_all_excludes_stale_title"] = {
                    "total": body["total"],
                    "marks": sorted(set(marks)),
                    "stale_absent": True,
                }

                # exact=True + Razón social del emisor: mismo resultado real.
                response, body = _run_search(
                    page, query=_ACCENTED_ISSUER, field="issuer_name", exact=True
                )
                assert "exact=true" in response.url and "field=issuer_name" in response.url
                assert body["total"] == 1, body
                assert [item["document_id"] for item in body["items"]] == [
                    real_doc["document_id"]
                ]
                _wait_card_count(page, 1)
                marks = [
                    text.casefold()
                    for text in page.locator(
                        '[data-testid="search-result-list"] mark'
                    ).all_inner_texts()
                ]
                assert marks and all(mark == _ACCENTED_ISSUER.casefold() for mark in marks), marks
                assert page.locator(
                    f'.result-card:has(a[href^="/documents/{stale_doc["document_id"]}"])'
                ).count() == 0
                ui["exact_issuer_name_excludes_stale_title"] = {
                    "total": body["total"],
                    "marks": sorted(set(marks)),
                }

                # exact=True + Razón social sin tilde devuelve solo el no acentuado.
                response, body = _run_search(
                    page, query=_PLAIN_ISSUER, field="issuer_name", exact=True
                )
                assert "exact=true" in response.url and "field=issuer_name" in response.url
                assert body["total"] == 1, body
                assert [item["document_id"] for item in body["items"]] == [
                    stale_doc["document_id"]
                ]
                _wait_card_count(page, 1)
                assert _card_result_title(page, stale_doc["document_id"]) == "B001-00025891"
                assert (
                    f"Boleta B001-00025891 — {_PLAIN_ISSUER}"
                    in _card_text(page, stale_doc["document_id"])
                )
                assert "PRÓCERES" not in _card_text(page, stale_doc["document_id"])
                ui["exact_issuer_name_plain_only_stale"] = {"total": body["total"]}

                # exact=False + campo concreto normaliza tildes sin contaminar.
                response, body = _run_search(
                    page, query="PROCERES", field="issuer_name", exact=False
                )
                assert "exact=true" not in response.url and "field=issuer_name" in response.url
                assert body["total"] == 2, body
                assert {item["document_id"] for item in body["items"]} == {
                    real_doc["document_id"],
                    stale_doc["document_id"],
                }
                _wait_card_count(page, 2)
                stale_card_text = _card_text(page, stale_doc["document_id"])
                real_card_text = _card_text(page, real_doc["document_id"])
                assert f"Boleta B001-00025891 — {_PLAIN_ISSUER}" in stale_card_text
                assert f"Factura F100-00000101 — {_ACCENTED_ISSUER}" in real_card_text
                assert "PRÓCERES" not in stale_card_text
                assert "CLIENTE NOISE" not in page.locator(
                    '[data-testid="search-result-list"]'
                ).inner_text()
                ui["field_exact_false_normalizes_accents"] = {
                    "total": body["total"],
                    "ids": sorted({item["document_id"] for item in body["items"]}),
                    "titles_coherent": True,
                }

                response, body = _run_search(
                    page, query="JARABE PEDIATRICO ZETA", field="items", exact=False
                )
                assert "exact=true" not in response.url and "field=items" in response.url
                assert body["total"] == 1, body
                assert [item["document_id"] for item in body["items"]] == [
                    real_doc["document_id"]
                ]
                _wait_card_count(page, 1)
                ui["field_items_exact_false_normalizes"] = {"total": body["total"]}

                # Todos los campos + exact off conserva hibrido (incluye ruido OCR).
                response, body = _run_search(
                    page, query="BOTICA", field="all", exact=False
                )
                assert "exact=true" not in response.url and "field=" not in response.url
                ui_hybrid_ids = {item["document_id"] for item in body["items"]}
                assert body["total"] >= 3, body
                assert {
                    real_doc["document_id"],
                    stale_doc["document_id"],
                    noise_doc["document_id"],
                } <= ui_hybrid_ids, ui_hybrid_ids
                assert ui_hybrid_ids <= all_ids, ui_hybrid_ids
                ui["all_exact_false_hybrid"] = {
                    "total": body["total"],
                    "includes_ocr_noise": noise_doc["document_id"] in ui_hybrid_ids,
                }

                # Aislamiento UI por cada uno de los 6 campos (exact=True).
                ui_field_checks: dict[str, Any] = {}
                for field, (token, expected_id) in field_tokens.items():
                    response, body = _run_search(
                        page, query=token, field=field, exact=True
                    )
                    assert "exact=true" in response.url, (field, response.url)
                    assert f"field={field}" in response.url, (field, response.url)
                    assert body["total"] == 1, (field, body)
                    assert [item["document_id"] for item in body["items"]] == [
                        expected_id
                    ], field
                    _wait_card_count(page, 1)
                    assert page.locator(
                        f'.result-card:has(a[href^="/documents/{expected_id}"])'
                    ).count() == 1
                    ui_field_checks[field] = {"total": body["total"], "document_id": expected_id}
                ui["field_isolation_ui"] = ui_field_checks

                # Persistencia/restauración de field + exact con «← Atrás».
                response, body = _run_search(
                    page, query="20555555551", field="issuer_ruc", exact=True
                )
                assert "exact=true" in response.url and "field=issuer_ruc" in response.url
                assert body["total"] == 1
                _wait_card_count(page, 1)
                citation = page.locator('[data-testid="search-result-list"] .citation-link').first
                href = citation.get_attribute("href")
                assert href and href.startswith(f"/documents/{real_doc['document_id']}")
                citation.click()
                page.wait_for_url("**/documents/*", timeout=30_000)
                page.wait_for_selector(".viewer-grid", timeout=60_000)
                page.locator('[data-testid="viewer-back"]').click()
                page.wait_for_url("**/search", timeout=30_000)
                _wait_card_count(page, 1)
                assert page.locator("#search-field").input_value() == "issuer_ruc"
                assert page.locator("#search-exact").is_checked() is True
                assert page.locator("#search-query").input_value() == "20555555551"
                restored = events["search_requests"][-1]
                assert "exact=true" in restored["url"] and "field=issuer_ruc" in restored["url"]
                assert "field" not in (restored["body"] or {}), restored["body"]
                assert "exact" not in (restored["body"] or {}), restored["body"]
                assert page.locator(".search-counter").inner_text().strip() == "1–1 de 1"
                ui["persistence_back_field_exact"] = {
                    "field": "issuer_ruc",
                    "exact": True,
                    "query": "20555555551",
                    "results": 1,
                }

                # Edición en lote sobre resultado filtrado + título coherente.
                response, body = _run_search(
                    page, query=_ACCENTED_ISSUER, field="issuer_name", exact=True
                )
                assert body["total"] == 1
                _wait_card_count(page, 1)
                selected_id = real_doc["document_id"]
                new_issuer = f"{_ACCENTED_ISSUER} SEDE SUR"
                card = page.locator(
                    f'.result-card:has(a[href^="/documents/{selected_id}"])'
                ).first
                card.wait_for(state="visible", timeout=30_000)
                card.locator('[data-testid="search-card-select"]').check()
                assert (
                    page.locator('[data-testid="search-selection-count"]').inner_text().strip()
                    == "1 seleccionados"
                )
                page.locator('[data-testid="search-bulk-edit"]').click()
                dialog = page.locator(".bulk-edit-dialog")
                dialog.wait_for(state="visible", timeout=20_000)
                assert dialog.locator('[data-testid="bulk-count"]').inner_text().strip() == (
                    "1 comprobantes seleccionados"
                )
                dialog.locator("#bulk-apply-issuer_name").check()
                dialog.locator("#bulk-field-issuer_name").fill(new_issuer)
                with page.expect_response(
                    lambda resp: "/api/v1/receipts/bulk-update" in resp.url
                    and resp.request.method == "POST",
                    timeout=60_000,
                ) as bulk_response_info:
                    dialog.locator('[data-testid="bulk-apply"]').click()
                bulk_response = bulk_response_info.value
                assert bulk_response.status == 200, bulk_response.text()[:400]
                bulk_body = bulk_response.json()
                assert bulk_body["updated_ids"] == [selected_id], bulk_body
                assert bulk_body["forbidden_ids"] == [] and bulk_body["not_found_ids"] == []
                bulk_request = bulk_response.request.post_data_json
                assert bulk_request["document_ids"] == [selected_id], bulk_request
                assert bulk_request["fields"] == {"issuer_name": new_issuer}, bulk_request
                result_box = dialog.locator('[data-testid="bulk-result"]')
                result_box.wait_for(state="visible", timeout=60_000)
                assert "1 comprobantes actualizados." in result_box.inner_text()
                assert dialog.locator('[data-testid="bulk-error"]').count() == 0
                dialog.locator('[data-testid="bulk-close"]').click()
                dialog.wait_for(state="detached", timeout=10_000)
                expected_new_title = f"Factura F100-00000101 — {new_issuer}"
                page.wait_for_function(
                    """([id, issuer, title]) => Array.from(document.querySelectorAll('.result-card')).some(
                        (card) => card.querySelector(`a[href^="/documents/${id}"]`) &&
                            card.textContent.includes(issuer) &&
                            (card.querySelector('.citation-link')?.textContent || '').includes(title),
                    )""",
                    arg=[selected_id, new_issuer, expected_new_title],
                    timeout=60_000,
                )
                assert expected_new_title in _card_text(page, selected_id)
                assert new_issuer in _card_text(page, selected_id)
                assert _card_result_title(page, selected_id) == "F100-00000101"
                assert page.locator('[data-testid="search-selection-bar"]').count() == 0
                updated_detail = expect(
                    admin.request("GET", f"/api/v1/documents/{selected_id}"), 200
                ).json()
                assert updated_detail["receipt"]["issuer_name"] == new_issuer
                assert updated_detail["receipt"]["is_manually_edited"] is True
                other_after = expect(
                    admin.request("GET", f"/api/v1/documents/{stale_doc['document_id']}"), 200
                ).json()
                assert other_after["receipt"]["issuer_name"] == _PLAIN_ISSUER
                assert other_after["title"] == _STALE_TITLE
                exact_after_bulk = _api_search(
                    admin, _ACCENTED_ISSUER, field="issuer_name", exact=True
                )
                assert exact_after_bulk["total"] == 1, exact_after_bulk
                assert exact_after_bulk["items"][0]["title"] == expected_new_title
                assert expected_new_title in exact_after_bulk["items"][0]["citation"]
                exact_after_bulk_all = _api_search(
                    admin, _ACCENTED_ISSUER, field="all", exact=True
                )
                assert exact_after_bulk_all["total"] == 1, exact_after_bulk_all
                assert [
                    item["document_id"] for item in exact_after_bulk_all["items"]
                ] == [selected_id]
                exact_sede = _api_search(admin, "SEDE SUR", field="issuer_name", exact=True)
                assert exact_sede["total"] == 1, exact_sede
                assert exact_sede["items"][0]["document_id"] == selected_id
                stale_still_excluded = _api_search(
                    admin, _ACCENTED_ISSUER, field="issuer_name", exact=True
                )
                assert [
                    item["document_id"] for item in stale_still_excluded["items"]
                ] == [selected_id]
                ui["bulk_edit_and_title_coherent"] = {
                    "selected_document_id": selected_id,
                    "new_issuer": new_issuer,
                    "updated_ids": bulk_body["updated_ids"],
                    "title_after_edit": expected_new_title,
                    "stale_title_preserved_other": True,
                    "exact_search_new_issuer_total": exact_sede["total"],
                    "exact_all_still_excludes_stale_title": True,
                }

                # 360 px Claro/Oscuro ES/EN: controles visibles, 7 opciones y 0 overflow.
                page.goto(origin + "/search", wait_until="domcontentloaded")
                page.wait_for_selector(".search-form", timeout=30_000)
                page.set_viewport_size({"width": 360, "height": 800})
                combos = (
                    ("light", "es", "Español", "es", _OPTIONS_ES, "Buscar en:",
                     "Búsqueda exacta (distingue tildes)"),
                    ("dark", "es", "Español", "es", _OPTIONS_ES, "Buscar en:",
                     "Búsqueda exacta (distingue tildes)"),
                    ("light", "en", "English", "en", _OPTIONS_EN, "Search in:",
                     "Exact match (accent-sensitive)"),
                    ("dark", "en", "English", "en", _OPTIONS_EN, "Search in:",
                     "Exact match (accent-sensitive)"),
                )
                responsive: list[dict[str, Any]] = []
                for theme, lang, button_label, code, options, field_label, exact_label in combos:
                    _set_theme(page, theme)
                    _set_language(page, button_label, code)
                    metrics = _assert_scope_controls_under_bar(page)
                    assert metrics["fieldVisible"] and metrics["exactVisible"], (theme, lang, metrics)
                    assert metrics["fieldInFieldset"] is False and metrics["exactInFieldset"] is False
                    assert metrics["options"] == options, (theme, lang, metrics["options"])
                    assert metrics["fieldLabel"] == field_label, (theme, lang, metrics)
                    assert metrics["exactLabel"] == exact_label, (theme, lang, metrics)
                    assert page.get_by_role(
                        "checkbox", name=exact_label, exact=True
                    ).count() == 1
                    overflow = _measure_overflow(page)
                    assert overflow <= 0, (theme, lang, overflow)
                    entry = {
                        "viewport": "360x800",
                        "theme": theme,
                        "lang": lang,
                        "options": len(metrics["options"]),
                        "field_label": metrics["fieldLabel"],
                        "exact_label": metrics["exactLabel"],
                        "overflow": overflow,
                    }
                    responsive.append(entry)
                    if (theme, lang) == ("light", "es"):
                        captures["mobile_light_es"] = _screenshot(
                            page, f"{EVIDENCE_PREFIX}-ca02-search-field-360x800-light-es.png"
                        )
                    if (theme, lang) == ("dark", "en"):
                        captures["mobile_dark_en"] = _screenshot(
                            page, f"{EVIDENCE_PREFIX}-ca02-search-field-360x800-dark-en.png"
                        )
                ui["responsive_360"] = responsive

                for search_request in events["search_requests"]:
                    body_sent = search_request["body"] or {}
                    assert "exact" not in body_sent, search_request
                    assert "field" not in body_sent, search_request
                assert events["page_errors"] == [], events["page_errors"]
                assert events["server_errors"] == [], events["server_errors"]
            finally:
                context.close()
                browser.close()

        details = {
            "workdir": workdir.relative_to(PROJECT_ROOT).as_posix(),
            "version": _EXPECTED_VERSION,
            "server": {
                "health": server["health"],
                "health_seconds": server["health_seconds"],
                "port": server["port"],
            },
            "synthetic_documents": {
                "total": 4,
                "real": {
                    "document_id": real_doc["document_id"],
                    "receipt_number": real_doc["receipt_number"],
                    "issuer_name": real_doc["issuer_name"],
                    "issuer_ruc": real_doc["issuer_ruc"],
                    "customer_name": real_doc["customer_name"],
                    "customer_doc_number": real_doc["customer_doc_number"],
                    "items": real_doc["items"],
                },
                "stale_title": {
                    "document_id": stale_doc["document_id"],
                    "document_title": _STALE_TITLE,
                    "issuer_name": stale_doc["issuer_name"],
                    "receipt_number": stale_doc["receipt_number"],
                },
                "noise_ocr": {
                    "document_id": noise_doc["document_id"],
                    "issuer_name": noise_doc["issuer_name"],
                },
                "gamma": {
                    "document_id": gamma_doc["document_id"],
                    "issuer_name": gamma_doc["issuer_name"],
                },
            },
            "api": {
                "exact_all_total": api_exact_all["total"],
                "exact_all_excludes_stale_title_and_ocr_noise": True,
                "exact_all_title_coherent": api_exact_all["items"][0]["title"],
                "exact_issuer_name_total": api_exact_issuer["total"],
                "exact_plain_excludes_accented": True,
                "stale_title_card_coherent": stale_title,
                "isolation": api_isolation,
                "field_exact_false_normalized_total": api_norm_issuer["total"],
                "field_items_exact_false_normalized_total": api_norm_items["total"],
                "all_exact_false_hybrid_total": api_hybrid["total"],
                "all_exact_false_hybrid_ids": sorted(hybrid_ids),
            },
            "ui": ui,
            "browser": {
                "page_errors": events["page_errors"],
                "server_errors": events["server_errors"],
                "console_errors_expected_4xx": len(events["console_errors"]),
                "search_requests": len(events["search_requests"]),
                "mocks": 0,
            },
            "captures": captures,
        }
        _write_evidence(f"{EVIDENCE_PREFIX}-ca01-ca02-search-field.json", details, replacements)
    finally:
        if server is not None:
            process = server["process"]
            if process.poll() is None:
                _kill_tree(process.pid)
                try:
                    process.wait(timeout=10.0)
                except subprocess.TimeoutExpired:
                    process.kill()
            server["log_handle"].close()
        _cleanup_workdir(workdir, port)
