"""IMP24-T03 (CA-01/CA-02/CA-03): verificacion real en vivo con Playwright.

- CA-02: `Búsqueda exacta (distingue tildes)` en `/search` sobre backend real
  aislado (SQLite/almacen bajo `tests/.tmp`, sin mocks de API): par con y sin
  tilde, exclusion de resultados solo-OCR/semanticos, resaltado exacto, filtros,
  paginacion, persistencia con «Atras», edicion en lote y ES/EN/360 px.
- CA-01/CA-03: actualizacion real en 1 solo paso v1.0.5 -> v1.0.6 en copia
  aislada equivalente desde el payload embebido del instalador final
  `dist-releases/doclenz-installer-v1.0.6.zip`, con la barra de progreso real
  (<progress> 15 -> 40 -> 45-90 -> 100, ARIA, boton deshabilitado tras exito,
  ES/EN, Claro/Oscuro y 360 px), worker instalado sustituido por centinela,
  reinicio silencioso, datos intactos y busqueda exacta tras el reinicio.

Playwright real (Edge/Chromium headless) sin `page.route`/`context.route`;
100 % datos sinteticos; todo ocurre bajo `tests/.tmp` y se elimina al cerrar.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
import zipfile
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

import test_imp23b_clean_install_update as imp23b  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TESTS_TMP = PROJECT_ROOT / "tests" / ".tmp"
EVIDENCE_DIR = (
    Path(os.environ["DOCLENZ_IMP24_EVIDENCE_DIR"]).resolve()
    if os.environ.get("DOCLENZ_IMP24_EVIDENCE_DIR")
    else None
)
EVIDENCE_PREFIX = os.environ.get("DOCLENZ_IMP24_EVIDENCE_PREFIX", "IMP24-T03-tester")

_EXPECTED_VERSION = "1.0.6"
_EXPECTED_VERSION_BEFORE = "1.0.5"
_EXPECTED_VERSION_AFTER = "1.0.6"
_FINAL_INSTALLER_NAME = "doclenz-installer-v1.0.6.zip"
_FINAL_INSTALLER_BYTES = 1_051_215
_FINAL_INSTALLER_SHA256 = "27d7429dde1f44f74ba3b0adb6cd927a805dd09c2e8cab3ad764e478bf4ca7fe"
_FINAL_UPDATE_NAME = "doclenz-update-v1.0.6.zip"
_FINAL_UPDATE_BYTES = 1_052_751
_FINAL_UPDATE_SHA256 = "65695fc7ae86c89cbececde590c036147f23df4624b3eff3e36c057abaa8e042"
_ACCENTED_ISSUER = "BOTICA PRÓCERES FARMA"
_PLAIN_ISSUER = "BOTICA PROCERES FARMA"
_NOISE_ISSUER = "EMISOR DISTINTO S.A.C."

_WINDOWS_READY = (
    os.name == "nt"
    and shutil.which("powershell.exe") is not None
    and shutil.which("wscript.exe") is not None
)


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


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


def _screenshot(page: Any, filename: str, replacements: dict[str, str]) -> dict[str, Any]:
    if EVIDENCE_DIR is None:
        return {"captured": False}
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    destination = EVIDENCE_DIR / filename
    page.screenshot(path=str(destination), animations="disabled")
    return {
        "captured": True,
        "file": _sanitize_value(filename, replacements),
        "bytes": destination.stat().st_size,
    }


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


def _wait_port_closed(port: int, timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not _port_open(port) and not _netstat_listening_pids(port):
            return
        time.sleep(0.25)
    assert not _port_open(port), f"port {port} still open"
    assert _netstat_listening_pids(port) == set(), f"port {port} still listening"


def _cleanup_workdir(workdir: Path, port: int | None = None) -> None:
    if port:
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
    page.get_by_role("button", name=label, exact=True).click()
    page.wait_for_function("(code) => document.documentElement.lang === code", arg=code)


def _set_dark(page: Any) -> None:
    switch = page.locator("button.theme-switch")
    if switch.get_attribute("aria-checked") != "true":
        switch.click()
    page.wait_for_function("() => document.documentElement.getAttribute('data-theme') === 'dark'")


def _wait_search_response(page: Any, *, exact: bool | None, action: Any) -> tuple[Any, dict[str, Any]]:
    def matches(response: Any) -> bool:
        if "/api/v1/search" not in response.url or response.request.method != "POST":
            return False
        has_exact = "exact=true" in response.url
        if exact is True:
            return has_exact
        if exact is False:
            return not has_exact
        return True

    with page.expect_response(matches, timeout=90_000) as response_info:
        action()
    response = response_info.value
    assert response.status == 200, (response.status, response.text()[:400])
    return response, response.json()


def _submit_search(page: Any) -> None:
    page.locator(".search-form button[type=submit]").click()


def _wait_card_count(page: Any, expected: int) -> None:
    page.wait_for_function(
        "(count) => document.querySelectorAll('.result-list .result-card').length === count",
        arg=expected,
        timeout=60_000,
    )


def _seed_isolated_production(workdir: Path, *, port: int) -> dict[str, Any]:
    app_root = workdir / "app"
    app_root.mkdir(parents=True)
    (app_root / "VERSION").write_text(f"{_EXPECTED_VERSION}\n", encoding="utf-8")
    data_dir = app_root / "data"
    storage = data_dir / "documents"
    storage.mkdir(parents=True)
    db_file = data_dir / "doclenz.db"
    db_url = "sqlite+pysqlite:///" + db_file.as_posix()
    repo_python = imp23b._repo_python()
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


def _digital_pdf(text_content: str) -> bytes:
    return imp23b._digital_pdf(text_content)


def _patch_receipt(
    client: ApiClient,
    document_id: str,
    *,
    receipt_type: str,
    series: str,
    correlative: str,
    issuer_name: str,
    issue_date: str,
    total_amount: str,
    items_override: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    detail = expect(client.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
    receipt = detail["receipt"]
    total = float(total_amount)
    subtotal = round(total / 1.18, 2)
    igv = round(total - subtotal, 2)
    items = (
        items_override
        if items_override is not None
        else [
            {
                "line_number": item["line_number"],
                "quantity": item.get("quantity"),
                "unit": item.get("unit"),
                "description": item["description"],
                "unit_price": item.get("unit_price"),
                "line_total": item.get("line_total"),
            }
            for item in receipt.get("items", [])
        ]
    )
    payload = {
        "receipt_type": receipt_type,
        "series": series,
        "correlative": correlative,
        "issue_date": issue_date,
        "issue_time": None,
        "due_date": None,
        "currency": "PEN",
        "payment_method": "Contado",
        "issuer_ruc": "20123456786",
        "issuer_name": issuer_name,
        "issuer_address": "Av. Sintetica 100, Lima",
        "customer_doc_type": "DNI",
        "customer_doc_number": "70123456",
        "customer_name": "Marta Quispe",
        "customer_address": None,
        "subtotal": f"{subtotal:.2f}",
        "tax_igv": f"{igv:.2f}",
        "discount_amount": None,
        "other_charges": None,
        "total_amount": f"{total:.2f}",
        "items": items,
        "keep_draft": False,
    }
    patched = expect(
        client.request(
            "PATCH", f"/api/v1/documents/{document_id}/receipt", json_body=payload
        ),
        200,
    ).json()
    assert patched["review_status"] == "confirmed", patched
    assert patched["receipt"]["issuer_name"] == issuer_name, patched["receipt"]
    assert patched["receipt"]["issue_date"] == issue_date, patched["receipt"]
    return patched


def _upload_synthetic_receipt(
    client: ApiClient,
    *,
    key: str,
    receipt_type: str,
    issuer_name: str,
    issue_date: str,
    total_amount: str,
    extra_text: str = "",
    safe_items: bool = False,
) -> dict[str, Any]:
    series = "B024" if receipt_type == "boleta" else "F024"
    correlative = f"{sum(ord(char) for char in key) % 90000000 + 10000000:08d}"
    if receipt_type == "boleta":
        template = (
            "BOLETA DE VENTA ELECTRONICA\n"
            "RUC: 20123456786\n"
            f"Emisor: {issuer_name}\n"
            "Dirección: Av. Sintetica 100, Lima\n"
            f"Fecha de emisión: {issue_date}\n"
            "Hora: 09:30\n"
            "MONEDA: PEN\n"
            f"Serie {series}-{correlative}\n"
            "CLIENTE: DNI 70123456 Marta Quispe\n"
            "Subtotal: 100.00\n"
            "IGV: 18.00\n"
            f"Total: {total_amount}\n"
            "1 UNI Servicio sintetico 100.00 100.00\n"
            f"{extra_text}\n"
        )
    else:
        template = (
            "FACTURA ELECTRONICA\n"
            "RUC: 20123456786\n"
            f"RAZON SOCIAL: {issuer_name}\n"
            "DIRECCION: Av. Sintetica 100, Lima\n"
            f"FECHA DE EMISION: {issue_date}\n"
            "MONEDA: PEN\n"
            f"SERIE: {series}  CORRELATIVO: {correlative}\n"
            "CLIENTE: DNI 70123456 Marta Quispe\n"
            "SUBTOTAL: 100.00\n"
            "IGV: 18.00\n"
            f"TOTAL: {total_amount}\n"
            "1 UNI Servicio sintetico 100.00 100.00\n"
            f"{extra_text}\n"
        )
    pdf = _digital_pdf(template)
    created = expect(
        client.request(
            "POST",
            "/api/v1/documents",
            form={"profile_id": receipt_type, "title": f"imp24-exact-{key}.pdf"},
            files=[("file", f"imp24-exact-{key}.pdf", pdf, "application/pdf")],
        ),
        201,
    ).json()
    document_id = str(created["id"])
    patched = _patch_receipt(
        client,
        document_id,
        receipt_type=receipt_type,
        series=series,
        correlative=correlative,
        issuer_name=issuer_name,
        issue_date=issue_date,
        total_amount=total_amount,
        items_override=(
            [
                {
                    "line_number": 1,
                    "quantity": "1",
                    "unit": "UNI",
                    "description": "Servicio sintetico",
                    "unit_price": "100.00",
                    "line_total": "100.00",
                }
            ]
            if safe_items
            else None
        ),
    )
    detail = expect(client.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
    assert detail["profile_id"] == receipt_type, (key, detail["profile_id"], receipt_type)
    return {
        "document_id": document_id,
        "issuer_name": issuer_name,
        "issue_date": issue_date,
        "total_amount": total_amount,
        "receipt_type": receipt_type,
        "receipt_number": patched["receipt"].get("receipt_number"),
    }


@pytest.mark.skipif(
    not _WINDOWS_READY,
    reason="Servidor aislado real y Playwright solo disponible en Windows",
)
def test_imp24_ca02_exact_search_live_playwright() -> None:
    port = _free_port()
    workdir = TESTS_TMP / f"imp24-ca02-{uuid4().hex[:16]}"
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

        accented_docs: list[dict[str, Any]] = []
        for index in range(1, 23):
            receipt_type = "boleta" if index == 1 else "factura"
            accented_docs.append(
                _upload_synthetic_receipt(
                    admin,
                    key=f"accented-{index:02d}",
                    receipt_type=receipt_type,
                    issuer_name=f"{_ACCENTED_ISSUER} S.A.C. {index:02d}",
                    issue_date=date(2026, 6, index).isoformat(),
                    total_amount=f"{100 + index:.2f}",
                )
            )
        plain_doc = _upload_synthetic_receipt(
            admin,
            key="plain",
            receipt_type="factura",
            issuer_name=f"{_PLAIN_ISSUER} S.A.C.",
            issue_date="2026-06-25",
            total_amount="110.00",
        )
        noise_doc = _upload_synthetic_receipt(
            admin,
            key="noise",
            receipt_type="factura",
            issuer_name=_NOISE_ISSUER,
            issue_date="2026-06-26",
            total_amount="120.00",
            extra_text=f"Observacion: {_ACCENTED_ISSUER}",
            safe_items=True,
        )
        accented_ids = {entry["document_id"] for entry in accented_docs}
        all_ids = accented_ids | {plain_doc["document_id"], noise_doc["document_id"]}
        documents_listing = expect(admin.request("GET", "/api/v1/documents"), 200).json()
        assert documents_listing["total"] == 24, documents_listing["total"]
        assert len(accented_ids) == 22

        # Comprobacion API del contrato exacto antes de la UI.
        api_exact = expect(
            admin.request(
                "POST",
                "/api/v1/search?exact=true",
                json_body={"query": _ACCENTED_ISSUER, "mode": "hybrid", "page_size": 1000},
            ),
            200,
        ).json()
        assert api_exact["total"] == 22, api_exact
        assert {item["document_id"] for item in api_exact["items"]} == accented_ids
        assert plain_doc["document_id"] not in {item["document_id"] for item in api_exact["items"]}
        assert noise_doc["document_id"] not in {item["document_id"] for item in api_exact["items"]}

        events: dict[str, list[Any]] = {}
        captures: dict[str, Any] = {}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)
            context, page, events = _new_tracked_page(browser)
            try:
                _login_ui(page, origin, ADMIN_USERNAME, ADMIN_PASSWORD)
                page.goto(origin + "/search", wait_until="domcontentloaded")
                page.wait_for_selector(".search-form", timeout=30_000)

                checkbox = page.locator("#search-exact")
                checkbox.wait_for(state="visible", timeout=20_000)
                assert page.get_by_role(
                    "checkbox", name="Búsqueda exacta (distingue tildes)", exact=True
                ).count() == 1
                assert checkbox.is_checked() is False
                assert (
                    page.locator("#search-exact-hint").inner_text().strip()
                    == "Distingue tildes y diacríticos; ignora mayúsculas y minúsculas."
                ), page.locator("#search-exact-hint").inner_text()
                # Operable con teclado (Espacio).
                checkbox.focus()
                page.keyboard.press("Space")
                assert checkbox.is_checked() is True
                page.keyboard.press("Space")
                assert checkbox.is_checked() is False

                page.fill("#search-query", _ACCENTED_ISSUER)
                checkbox.check()
                response, body = _wait_search_response(
                    page, exact=True, action=lambda: _submit_search(page)
                )
                assert "exact=true" in response.url, response.url
                assert body["total"] == 22, body["total"]
                assert body["page"] == 1 and body["page_size"] == 20, body
                assert {item["document_id"] for item in body["items"]} <= accented_ids
                last_search = events["search_requests"][-1]
                assert "exact=true" in last_search["url"]
                assert "exact" not in (last_search["body"] or {}), last_search["body"]
                _wait_card_count(page, 20)
                assert page.locator(".search-counter").inner_text().strip() == "1–20 de 22"
                result_list_text = page.locator('[data-testid="search-result-list"]').inner_text()
                assert _ACCENTED_ISSUER in result_list_text
                assert _PLAIN_ISSUER not in result_list_text
                assert _NOISE_ISSUER not in result_list_text
                marks = [
                    text.casefold()
                    for text in page.locator('[data-testid="search-result-list"] mark').all_inner_texts()
                ]
                assert marks and all(
                    mark == _ACCENTED_ISSUER.casefold() for mark in marks
                ), marks
                assert not any(
                    mark in {"botica", "farma", "próceres", "proceres"} for mark in marks
                ), marks
                captures["exact_results"] = _screenshot(
                    page,
                    f"{EVIDENCE_PREFIX}-ca02-search-exact-results.png",
                    replacements,
                )

                # Persistencia del modo exacto y resultados con «Atras».
                citation_href = (
                    page.locator('[data-testid="search-result-list"] .citation-link')
                    .first.get_attribute("href")
                )
                assert citation_href and citation_href.startswith("/documents/")
                page.locator('[data-testid="search-result-list"] .citation-link').first.click()
                page.wait_for_url("**/documents/*", timeout=30_000)
                page.wait_for_selector(".viewer-grid", timeout=60_000)
                page.locator('[data-testid="viewer-back"]').click()
                page.wait_for_url("**/search", timeout=30_000)
                _wait_card_count(page, 20)
                assert page.locator("#search-exact").is_checked() is True
                assert page.locator("#search-query").input_value() == _ACCENTED_ISSUER
                assert page.locator(".search-counter").inner_text().strip() == "1–20 de 22"
                restored_search = events["search_requests"][-1]
                assert "exact=true" in restored_search["url"], restored_search
                assert "exact" not in (restored_search["body"] or {}), restored_search
                assert _PLAIN_ISSUER not in page.locator(
                    '[data-testid="search-result-list"]'
                ).inner_text()

                # Filtro por tipo (boleta): solo el comprobante boleta acentuado.
                page.select_option("#search-receipt-type", "boleta")
                response, body = _wait_search_response(
                    page, exact=True, action=lambda: _submit_search(page)
                )
                assert "exact=true" in response.url
                assert body["total"] == 1, body
                assert body["items"][0]["document_id"] == accented_docs[0]["document_id"]
                _wait_card_count(page, 1)
                assert page.locator(".search-counter").inner_text().strip() == "1–1 de 1"
                page.select_option("#search-receipt-type", "")

                # Filtro por rango de fechas: 2026-06-10 .. 2026-06-15 -> 6.
                page.fill("#search-date-from", "2026-06-10")
                page.fill("#search-date-to", "2026-06-15")
                response, body = _wait_search_response(
                    page, exact=True, action=lambda: _submit_search(page)
                )
                assert "exact=true" in response.url
                assert body["total"] == 6, body["total"]
                expected_dates_ids = {
                    entry["document_id"] for entry in accented_docs[9:15]
                }
                assert {item["document_id"] for item in body["items"]} == expected_dates_ids
                _wait_card_count(page, 6)
                page.fill("#search-date-from", "")
                page.fill("#search-date-to", "")

                # Filtro por rango de montos: 115..118 -> 4.
                page.fill("#search-amount-min", "115")
                page.fill("#search-amount-max", "118")
                response, body = _wait_search_response(
                    page, exact=True, action=lambda: _submit_search(page)
                )
                assert "exact=true" in response.url
                assert body["total"] == 4, body["total"]
                expected_amounts_ids = {
                    entry["document_id"] for entry in accented_docs[14:18]
                }
                assert {item["document_id"] for item in body["items"]} == expected_amounts_ids
                _wait_card_count(page, 4)
                page.fill("#search-amount-min", "")
                page.fill("#search-amount-max", "")

                # Paginacion: pagina 1 (20) -> pagina 2 (2) con exact=true.
                response, body = _wait_search_response(
                    page, exact=True, action=lambda: _submit_search(page)
                )
                assert body["total"] == 22 and body["page"] == 1
                _wait_card_count(page, 20)
                pagination = page.locator("nav.pagination")
                pagination.wait_for(state="visible", timeout=20_000)
                response, body = _wait_search_response(
                    page,
                    exact=True,
                    action=lambda: pagination.get_by_role("button", name="Siguiente").click(),
                )
                assert "exact=true" in response.url
                assert body["total"] == 22 and body["page"] == 2, body
                assert len(body["items"]) == 2
                _wait_card_count(page, 2)
                assert page.locator(".search-counter").inner_text().strip() == "21–22 de 22"
                assert events["search_requests"][-1]["body"]["page"] == 2
                page.locator("nav.pagination").get_by_role("button", name="Primera").click()
                _wait_card_count(page, 20)

                # exact desmarcado mantiene el comportamiento lexico actual.
                page.uncheck("#search-exact")
                page.fill("#search-query", "BOTICA")
                response, body = _wait_search_response(
                    page, exact=False, action=lambda: _submit_search(page)
                )
                assert "exact=true" not in response.url
                non_exact_total = body["total"]
                assert body["total"] >= 24, body["total"]
                _wait_card_count(page, 20)
                assert events["search_requests"][-1]["body"].get("query") == "BOTICA"
                assert "exact" not in events["search_requests"][-1]["body"]
                non_exact_api = expect(
                    admin.request(
                        "POST",
                        "/api/v1/search",
                        json_body={"query": "BOTICA", "mode": "hybrid", "page_size": 1000},
                    ),
                    200,
                ).json()
                assert non_exact_api["total"] >= 24, non_exact_api["total"]
                non_exact_ids = {item["document_id"] for item in non_exact_api["items"]}
                assert {
                    plain_doc["document_id"],
                    noise_doc["document_id"],
                } <= non_exact_ids
                assert accented_ids <= non_exact_ids

                # Volver a modo exacto: 22, sin ruido OCR ni semantico.
                page.fill("#search-query", _ACCENTED_ISSUER)
                page.check("#search-exact")
                response, body = _wait_search_response(
                    page, exact=True, action=lambda: _submit_search(page)
                )
                assert body["total"] == 22
                assert {item["document_id"] for item in body["items"]} <= accented_ids
                _wait_card_count(page, 20)

                # Edicion en lote sobre un resultado exacto.
                selected_entry = body["items"][0]
                selected_id = selected_entry["document_id"]
                other_entry = body["items"][1]
                other_id = other_entry["document_id"]
                other_before = expect(
                    admin.request("GET", f"/api/v1/documents/{other_id}"), 200
                ).json()
                new_issuer = f"{_ACCENTED_ISSUER} SEDE CENTRO S.A.C."
                card = page.locator(f'.result-card:has(a[href^="/documents/{selected_id}"])').first
                card.wait_for(state="visible", timeout=30_000)
                card.locator('[data-testid="search-card-select"]').check()
                assert (
                    page.locator('[data-testid="search-selection-count"]').inner_text().strip()
                    == "1 seleccionados"
                ), page.locator('[data-testid="search-selection-count"]').inner_text()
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
                assert bulk_response.status == 200, bulk_response.text()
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
                page.wait_for_function(
                    """([id, name]) => Array.from(document.querySelectorAll('.result-card')).some(
                        (card) => card.querySelector(`a[href^="/documents/${id}"]`) &&
                            card.textContent.includes(name),
                    )""",
                    arg=[selected_id, new_issuer],
                    timeout=60_000,
                )
                assert page.locator('[data-testid="search-selection-bar"]').count() == 0
                updated_detail = expect(
                    admin.request("GET", f"/api/v1/documents/{selected_id}"), 200
                ).json()
                assert updated_detail["receipt"]["issuer_name"] == new_issuer
                assert updated_detail["receipt"]["is_manually_edited"] is True
                other_after = expect(
                    admin.request("GET", f"/api/v1/documents/{other_id}"), 200
                ).json()
                assert other_after["receipt"]["issuer_name"] == other_before["receipt"]["issuer_name"]
                plain_after = expect(
                    admin.request("GET", f"/api/v1/documents/{plain_doc['document_id']}"), 200
                ).json()
                assert plain_after["receipt"]["issuer_name"] == plain_doc["issuer_name"]
                exact_after_bulk = expect(
                    admin.request(
                        "POST",
                        "/api/v1/search?exact=true",
                        json_body={
                            "query": _ACCENTED_ISSUER,
                            "mode": "hybrid",
                            "page_size": 1000,
                        },
                    ),
                    200,
                ).json()
                assert exact_after_bulk["total"] == 22, exact_after_bulk["total"]
                exact_edited = expect(
                    admin.request(
                        "POST",
                        "/api/v1/search?exact=true",
                        json_body={"query": "SEDE CENTRO", "mode": "hybrid"},
                    ),
                    200,
                ).json()
                assert exact_edited["total"] == 1, exact_edited
                assert exact_edited["items"][0]["document_id"] == selected_id
                assert "exact=true" in events["search_requests"][-1]["url"]

                # ES/EN + 360 px Oscuro: checkbox accesible y sin overflow.
                page.set_viewport_size({"width": 360, "height": 800})
                _set_dark(page)
                _set_language(page, "English", "en")
                assert page.get_by_role(
                    "checkbox", name="Exact match (accent-sensitive)", exact=True
                ).count() == 1
                assert page.locator("#search-exact").is_visible()
                overflow = _measure_overflow(page)
                assert overflow <= 0, overflow
                captures["en_360_dark"] = _screenshot(
                    page,
                    f"{EVIDENCE_PREFIX}-ca02-search-exact-360x800-dark-en.png",
                    replacements,
                )
                _set_language(page, "Español", "es")
                assert page.get_by_role(
                    "checkbox", name="Búsqueda exacta (distingue tildes)", exact=True
                ).count() == 1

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
                "total": 24,
                "accented": len(accented_docs),
                "accented_ids": sorted(accented_ids),
                "plain_document_id": plain_doc["document_id"],
                "noise_document_id": noise_doc["document_id"],
                "accented_issuer": _ACCENTED_ISSUER,
                "plain_issuer": _PLAIN_ISSUER,
                "noise_issuer": _NOISE_ISSUER,
            },
            "api_exact": {
                "total": api_exact["total"],
                "only_accented": True,
                "excludes_plain": True,
                "excludes_noise": True,
            },
            "ui": {
                "checkbox_es": "Búsqueda exacta (distingue tildes)",
                "checkbox_en": "Exact match (accent-sensitive)",
                "keyboard_toggle": True,
                "exact_query": _ACCENTED_ISSUER,
                "exact_total": 22,
                "exact_excludes_plain_and_noise": True,
                "resaltado_solo_con_tilde": True,
                "persistence_back_exact_checked": True,
                "persistence_back_results": "20 de 22 en pagina 1",
                "filter_type_boleta_total": 1,
                "filter_date_range_total": 6,
                "filter_amount_range_total": 4,
                "pagination_page1": 20,
                "pagination_page2": 2,
                "non_exact_query_total": non_exact_total,
                "non_exact_includes_plain_and_noise": True,
                "bulk_edit": {
                    "selected_document_id": selected_id,
                    "new_issuer": new_issuer,
                    "updated_ids": bulk_body["updated_ids"],
                    "one_updated_only": True,
                    "other_unchanged": True,
                    "exact_search_after_bulk_total": exact_after_bulk["total"],
                    "exact_search_new_issuer_total": exact_edited["total"],
                },
                "en_360_dark_overflow": overflow,
            },
            "browser": {
                "page_errors": events["page_errors"],
                "server_errors": events["server_errors"],
                "console_errors_expected_4xx": len(events["console_errors"]),
                "search_requests": len(events["search_requests"]),
            },
            "captures": captures,
        }
        _write_evidence(
            f"{EVIDENCE_PREFIX}-ca02-exact-search.json", details, replacements
        )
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


@pytest.mark.skipif(
    not _WINDOWS_READY,
    reason="Actualizacion real aislada CA-01/CA-03 solo disponible en Windows",
)
def test_imp24_ca01_ca03_real_update_v105_to_v106_progress_360_dark_en() -> None:
    port = _free_port()
    workdir = TESTS_TMP / f"imp24-ca03-{uuid4().hex[:10]}"
    origin = f"http://127.0.0.1:{port}"
    replacements: dict[str, str] = {}
    root: dict[str, Any] | None = None
    old_pid = 0
    try:
        repo_python = imp23b._repo_python()
        root = imp23b._prepare_final_install(workdir, port, repo_python)
        app_root: Path = root["app_root"]
        replacements = {
            str(PROJECT_ROOT): "<PROJECT_ROOT>",
            PROJECT_ROOT.as_posix(): "<PROJECT_ROOT>",
            str(app_root): "<ISO_ROOT>",
            app_root.as_posix(): "<ISO_ROOT>",
            str(workdir): "<WORKDIR>",
            workdir.as_posix(): "<WORKDIR>",
            origin: "<ISO_ORIGIN>",
        }
        env_file: Path = root["env_file"]
        sentinel: Path = root["sentinel"]
        storage: Path = root["storage"]
        backups: Path = root["backups"]
        env_before = env_file.read_bytes()
        sentinel_before = sentinel.read_bytes()
        seed_before = root["seed_doc"].read_bytes()
        preexisting_backup_before = (backups / "doclenz-backup-20260101-01.zip").read_bytes()
        with zipfile.ZipFile(root["update_copy"]) as update_archive:
            update_manifest = json.loads(update_archive.read("manifest.json").decode("utf-8"))
        expected_file_count = len(update_manifest["files"])
        expected_total_bytes = sum(int(item["size"]) for item in update_manifest["files"])
        assert expected_file_count == 117
        assert expected_total_bytes > 0

        child_env = imp23b._child_env(root["env_values"])
        imp23b._migrate_and_seed(root, child_env)
        launch = imp23b._launch_vbs(root, workdir, child_env)
        health_before, launch_health_seconds = imp23b._wait_health(
            origin, _EXPECTED_VERSION_BEFORE, 90.0
        )
        assert health_before == {
            "status": "ok",
            "db_backend": "sqlite",
            "llm_enabled": False,
            "version": _EXPECTED_VERSION_BEFORE,
        }, health_before
        pids = _netstat_listening_pids(port)
        assert pids, "VBS launcher did not start listening server"
        old_pid = min(pids)
        assert imp23b._main_window_handle(old_pid) == 0
        log_path = app_root / "data" / "logs" / "doclenz.log"
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            if log_path.is_file() and log_path.stat().st_size > 0:
                break
            time.sleep(0.25)
        assert log_path.is_file() and log_path.stat().st_size > 0

        admin = ApiClient.login(origin, ADMIN_USERNAME, imp23b._ADMIN_PASSWORD)
        user = ApiClient.login(origin, USER_USERNAME, imp23b._USER_PASSWORD)
        assert user.request("GET", "/api/v1/auth/me").status == 200
        users_before = expect(admin.request("GET", "/api/v1/users"), 200).json()
        documents_before = expect(admin.request("GET", "/api/v1/documents"), 200).json()
        assert documents_before["total"] == 1
        seed_detail_before = expect(
            admin.request("GET", "/api/v1/documents/doc-imp23b-seed"), 200
        ).json()
        accent_pair = imp23b._create_accent_pair(admin)
        documents_with_accents = expect(admin.request("GET", "/api/v1/documents"), 200).json()
        assert documents_with_accents["total"] == 3
        accent_details_before = {
            key: expect(
                admin.request("GET", f"/api/v1/documents/{entry['document_id']}"), 200
            ).json()
            for key, entry in accent_pair.items()
        }

        installed_worker = app_root / "tools" / "dist" / "apply-update.ps1"
        assert installed_worker.is_file()
        with zipfile.ZipFile(root["update_copy"]) as update_archive:
            expected_worker = update_archive.read("tools/dist/apply-update.ps1")
            expected_tools_dist = {
                name: update_archive.read(name)
                for name in update_archive.namelist()
                if name.startswith("tools/dist/")
            }
        assert expected_worker != imp23b._CENTINELA_SCRIPT.encode("utf-8")
        assert "tools/dist/README-INSTALACION.txt" in expected_tools_dist
        installed_worker.write_text(imp23b._CENTINELA_SCRIPT, encoding="utf-8")
        worker_marker = app_root / "data" / "installed-worker-used.txt"
        assert not worker_marker.exists()

        events: dict[str, list[Any]] = {}
        captures: dict[str, Any] = {}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)
            context, page, events = _new_tracked_page(
                browser,
                viewport={"width": 360, "height": 800},
                theme="dark",
                locale="es-ES",
            )
            try:
                page.goto(origin + "/login", wait_until="domcontentloaded")
                page.wait_for_selector("footer.footer", timeout=30_000)
                _set_language(page, "English", "en")
                page.wait_for_function(
                    """(wanted) => document.querySelector('[data-testid="footer-version"]')
                        ?.textContent?.trim() === wanted""",
                    arg=f"DocLenz v{_EXPECTED_VERSION_BEFORE}",
                    timeout=30_000,
                )
                login_footer = page.locator('[data-testid="footer-version"]').inner_text().strip()
                assert login_footer == f"DocLenz v{_EXPECTED_VERSION_BEFORE}", login_footer
                assert _measure_overflow(page) <= 0
                _login_ui(page, origin, ADMIN_USERNAME, imp23b._ADMIN_PASSWORD)
                page.wait_for_function(
                    """(wanted) => document.querySelector('[data-testid="footer-version"]')
                        ?.textContent?.trim() === wanted""",
                    arg=f"DocLenz v{_EXPECTED_VERSION_BEFORE}",
                    timeout=30_000,
                )
                page.goto(origin + "/settings", wait_until="domcontentloaded")
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                assert page.locator("html").get_attribute("lang") == "en"
                assert page.locator("html").get_attribute("data-theme") == "dark"
                page.locator("#settings-tab-system").click()
                page.locator("#settings-panel-system").wait_for(state="visible", timeout=30_000)
                update_section = page.locator('[data-testid="settings-update-section"]')
                update_section.wait_for(state="visible", timeout=30_000)
                current_version = page.locator('[data-testid="update-current-version"]')
                current_version.wait_for(state="visible", timeout=30_000)
                page.wait_for_function(
                    """(wanted) => document.querySelector('[data-testid="update-current-version"]')
                        ?.textContent?.trim() === wanted""",
                    arg=f"Current version: v{_EXPECTED_VERSION_BEFORE}",
                    timeout=30_000,
                )
                assert _measure_overflow(page) <= 0
                captures["system_before_360_dark_en"] = _screenshot(
                    page,
                    f"{EVIDENCE_PREFIX}-ca01-system-v105-360x800-dark-en.png",
                    replacements,
                )

                page.evaluate(imp23b._PROGRESS_OBSERVER_JS)
                file_input = page.locator('[data-testid="settings-update-file"]')
                apply_button = page.locator('[data-testid="update-apply"]')
                with page.expect_response(
                    lambda response: "/api/v1/settings/update/inspect" in response.url
                    and response.request.method == "POST",
                    timeout=120_000,
                ) as inspect_response:
                    file_input.set_input_files(str(root["update_copy"]))
                inspected = inspect_response.value
                assert inspected.status == 200, inspected.text()
                inspect_body = inspected.json()
                assert inspect_body == {
                    "valid": True,
                    "current_version": _EXPECTED_VERSION_BEFORE,
                    "target_version": _EXPECTED_VERSION_AFTER,
                    "file_count": expected_file_count,
                    "total_bytes": expected_total_bytes,
                    "sha256_verified": True,
                    "is_same_version": False,
                    "is_downgrade": False,
                }, inspect_body
                card = page.locator('[data-testid="update-inspect-card"]')
                card.wait_for(state="visible", timeout=30_000)
                card_text = card.inner_text()
                assert _FINAL_UPDATE_NAME in card_text, card_text
                assert (
                    f"v{_EXPECTED_VERSION_BEFORE} \u2192 v{_EXPECTED_VERSION_AFTER}" in card_text
                ), card_text
                assert f"{expected_file_count} files" in card_text, card_text
                assert "SHA-256 integrity verified" in card_text, card_text
                assert apply_button.is_enabled()
                assert _measure_overflow(page) <= 0, "overflow en tarjeta inspect a 360 px"
                captures["inspect_card_360_dark_en"] = _screenshot(
                    page,
                    f"{EVIDENCE_PREFIX}-ca01-update-inspect-360x800-dark-en.png",
                    replacements,
                )

                apply_button.click()
                dialog = page.locator('[data-testid="settings-update-confirm-dialog"]')
                dialog.wait_for(state="visible", timeout=30_000)
                assert dialog.get_attribute("role") == "dialog"
                assert dialog.get_attribute("aria-modal") == "true"
                assert "preventive backup" in dialog.inner_text().lower(), dialog.inner_text()
                apply_started = time.monotonic()
                with page.expect_response(
                    lambda response: "/api/v1/settings/update/apply" in response.url
                    and response.request.method == "POST",
                    timeout=180_000,
                ) as apply_response:
                    dialog.locator('[data-testid="update-confirm-apply"]').click()
                applied_response = apply_response.value
                apply_seconds = round(time.monotonic() - apply_started, 3)
                assert applied_response.status == 200, applied_response.text()
                apply_body = applied_response.json()
                assert apply_body == {
                    "status": "restarting",
                    "previous_version": _EXPECTED_VERSION_BEFORE,
                    "target_version": _EXPECTED_VERSION_AFTER,
                    "backup_created": True,
                    "restart_required": True,
                }, apply_body

                page.wait_for_selector(
                    '[data-testid="update-restarting"][data-stage="waiting"]',
                    state="visible",
                    timeout=60_000,
                )
                waiting_metrics = page.evaluate(
                    """() => {
                        const box = document.querySelector('[data-testid="update-restarting"]');
                        const bar = box.querySelector('[data-testid="update-progress-bar"]');
                        const applyBtn = document.querySelector('[data-testid="update-apply"]');
                        return {
                            stage: box.getAttribute('data-stage'),
                            value: Number(bar.value),
                            max: Number(bar.max),
                            ariaNow: bar.getAttribute('aria-valuenow'),
                            ariaMin: bar.getAttribute('aria-valuemin'),
                            ariaMax: bar.getAttribute('aria-valuemax'),
                            ariaLabel: bar.getAttribute('aria-label'),
                            role: box.getAttribute('role'),
                            live: box.getAttribute('aria-live'),
                            label: box.querySelector('[data-testid="update-progress-label"]').textContent.trim(),
                            applyDisabled: applyBtn ? applyBtn.disabled : false,
                            overflow: Math.max(
                                document.documentElement.scrollWidth - document.documentElement.clientWidth,
                                document.body.scrollWidth - document.body.clientWidth,
                            ),
                        };
                    }"""
                )
                assert waiting_metrics["stage"] == "waiting", waiting_metrics
                assert 45 <= waiting_metrics["value"] <= 90, waiting_metrics
                assert waiting_metrics["max"] == 100 and waiting_metrics["ariaMax"] == "100"
                assert waiting_metrics["ariaMin"] == "0"
                assert waiting_metrics["ariaNow"] == str(waiting_metrics["value"])
                assert waiting_metrics["ariaLabel"] == "Update progress"
                assert waiting_metrics["role"] == "status"
                assert waiting_metrics["live"] == "polite"
                assert (
                    f"Waiting for server reconnection\u2026 ({waiting_metrics['value']} %)"
                    in waiting_metrics["label"]
                ), waiting_metrics["label"]
                assert waiting_metrics["applyDisabled"] is True
                assert waiting_metrics["overflow"] <= 0, waiting_metrics
                captures["progress_waiting_360_dark_en"] = _screenshot(
                    page,
                    f"{EVIDENCE_PREFIX}-ca01-progress-waiting-360x800-dark-en.png",
                    replacements,
                )

                death_started = time.monotonic()
                death_deadline = death_started + 15.0
                while time.monotonic() < death_deadline:
                    if not imp23b._process_exists(old_pid):
                        break
                    time.sleep(0.15)
                old_process_exit_seconds = round(time.monotonic() - death_started, 3)
                assert not imp23b._process_exists(old_pid), "old server PID did not exit"
                assert not _port_open(port) or _netstat_listening_pids(port) != {old_pid}

                health_after, relaunch_seconds = imp23b._wait_health(
                    origin, _EXPECTED_VERSION_AFTER, 90.0
                )
                assert health_after == {
                    "status": "ok",
                    "db_backend": "sqlite",
                    "llm_enabled": False,
                    "version": _EXPECTED_VERSION_AFTER,
                }, health_after
                new_pids = _netstat_listening_pids(port)
                assert new_pids and old_pid not in new_pids, (old_pid, new_pids)
                new_pid = min(new_pids)
                main_window_handle = imp23b._main_window_handle(new_pid)
                assert main_window_handle == 0

                page.wait_for_selector(
                    '[data-testid="update-applied"]', state="visible", timeout=120_000
                )
                page.wait_for_function(
                    """() => {
                        const bar = document.querySelector('[data-testid="update-progress-bar"]');
                        return !!bar && Number(bar.value) === 100
                            && bar.getAttribute('aria-valuenow') === '100';
                    }""",
                    timeout=30_000,
                )
                completed_metrics = page.evaluate(
                    """() => {
                        const box = document.querySelector('[data-testid="update-restarting"]');
                        const bar = box.querySelector('[data-testid="update-progress-bar"]');
                        const applied = document.querySelector('[data-testid="update-applied"]');
                        const applyBtn = document.querySelector('[data-testid="update-apply"]');
                        return {
                            stage: box.getAttribute('data-stage'),
                            value: Number(bar.value),
                            max: Number(bar.max),
                            ariaNow: bar.getAttribute('aria-valuenow'),
                            ariaMin: bar.getAttribute('aria-valuemin'),
                            ariaMax: bar.getAttribute('aria-valuemax'),
                            ariaLabel: bar.getAttribute('aria-label'),
                            role: box.getAttribute('role'),
                            live: box.getAttribute('aria-live'),
                            label: box.querySelector('[data-testid="update-progress-label"]').textContent.trim(),
                            banner: applied ? applied.textContent.trim() : '',
                            applyDisabled: applyBtn ? applyBtn.disabled : false,
                            overflow: Math.max(
                                document.documentElement.scrollWidth - document.documentElement.clientWidth,
                                document.body.scrollWidth - document.body.clientWidth,
                            ),
                        };
                    }"""
                )
                assert completed_metrics["stage"] == "completed", completed_metrics
                assert completed_metrics["value"] == 100
                assert completed_metrics["max"] == 100
                assert completed_metrics["ariaNow"] == "100"
                assert completed_metrics["ariaMin"] == "0"
                assert completed_metrics["ariaMax"] == "100"
                assert completed_metrics["ariaLabel"] == "Update progress"
                assert completed_metrics["role"] == "status"
                assert completed_metrics["live"] == "polite"
                assert completed_metrics["label"] == "Update completed (100 %)."
                assert completed_metrics["banner"] == (
                    f"Update applied. New version: v{_EXPECTED_VERSION_AFTER}."
                ), completed_metrics
                assert completed_metrics["applyDisabled"] is True
                assert completed_metrics["overflow"] <= 0, completed_metrics
                assert apply_button.is_disabled()

                progress_log = page.evaluate("() => window.__imp24Progress || []")
                assert progress_log, "progress observer captured no mutations"
                for entry in progress_log:
                    assert entry["role"] == "status" and entry["live"] == "polite", entry
                    assert entry["max"] == 100 and entry["maxAttr"] == "100", entry
                    assert entry["ariaMin"] == "0" and entry["ariaMax"] == "100", entry
                    assert str(entry["ariaNow"]) == str(entry["value"]), entry
                validating = [entry for entry in progress_log if entry["stage"] == "validating"]
                applying = [entry for entry in progress_log if entry["stage"] == "applying"]
                waiting = [entry for entry in progress_log if entry["stage"] == "waiting"]
                completed = [entry for entry in progress_log if entry["stage"] == "completed"]
                assert validating and validating[0]["value"] == 15, validating
                assert "Validating package and creating preventive backup" in validating[0]["label"]
                assert applying and applying[0]["value"] == 40, applying
                assert "Applying update and restarting DocLenz" in applying[0]["label"]
                waiting_values = [entry["value"] for entry in waiting]
                assert waiting, progress_log
                assert min(waiting_values) >= 45 and max(waiting_values) <= 90, waiting_values
                assert waiting_values == sorted(waiting_values), waiting_values
                assert any(
                    "Waiting for server reconnection" in entry["label"]
                    and f"({entry['value']} %)" in entry["label"]
                    for entry in waiting
                ), waiting
                assert completed and completed[-1]["value"] == 100, completed
                assert completed[-1]["label"] == "Update completed (100 %)."
                assert completed[-1]["applied"] is True
                assert completed[-1]["applyDisabled"] is True
                idx15 = progress_log.index(validating[0])
                idx40 = progress_log.index(applying[0])
                idx_wait = progress_log.index(waiting[0])
                idx100 = progress_log.index(completed[-1])
                assert idx15 < idx40 < idx_wait < idx100, (idx15, idx40, idx_wait, idx100)
                captures["progress_completed_360_dark_en"] = _screenshot(
                    page,
                    f"{EVIDENCE_PREFIX}-ca01-progress-completed-360x800-dark-en.png",
                    replacements,
                )

                page.wait_for_function(
                    """(wanted) => document.querySelector('[data-testid="footer-version"]')
                        ?.textContent?.trim() === wanted""",
                    arg=f"DocLenz v{_EXPECTED_VERSION_AFTER}",
                    timeout=30_000,
                )
                footer_after_no_reload = (
                    page.locator('[data-testid="footer-version"]').inner_text().strip()
                )
                assert footer_after_no_reload == f"DocLenz v{_EXPECTED_VERSION_AFTER}"
                page.wait_for_function(
                    """(wanted) => document.querySelector('[data-testid="update-current-version"]')
                        ?.textContent?.trim() === wanted""",
                    arg=f"Current version: v{_EXPECTED_VERSION_AFTER}",
                    timeout=30_000,
                )
                system_after = current_version.inner_text().strip()
                assert system_after == f"Current version: v{_EXPECTED_VERSION_AFTER}"

                # Comprobacion en Claro/ES a 1440 del bloque completado.
                page.set_viewport_size({"width": 1440, "height": 900})
                theme_switch = page.locator("button.theme-switch")
                if theme_switch.get_attribute("aria-checked") == "true":
                    theme_switch.click()
                page.wait_for_function(
                    "() => document.documentElement.getAttribute('data-theme') === 'light'"
                )
                _set_language(page, "Español", "es")
                page.wait_for_function(
                    """() => document.querySelector('[data-testid="update-progress-label"]')
                        ?.textContent?.trim() === 'Actualización completada (100 %).'"""
                )
                light_metrics = page.evaluate(
                    """() => {
                        const box = document.querySelector('[data-testid="update-restarting"]');
                        const bar = box.querySelector('[data-testid="update-progress-bar"]');
                        const applied = document.querySelector('[data-testid="update-applied"]');
                        return {
                            value: Number(bar.value),
                            ariaNow: bar.getAttribute('aria-valuenow'),
                            ariaLabel: bar.getAttribute('aria-label'),
                            banner: applied ? applied.textContent.trim() : '',
                            overflow: Math.max(
                                document.documentElement.scrollWidth - document.documentElement.clientWidth,
                                document.body.scrollWidth - document.body.clientWidth,
                            ),
                        };
                    }"""
                )
                assert light_metrics["value"] == 100 and light_metrics["ariaNow"] == "100"
                assert light_metrics["ariaLabel"] == "Progreso de la actualización"
                assert light_metrics["banner"] == (
                    f"Actualización aplicada. Nueva versión: v{_EXPECTED_VERSION_AFTER}."
                )
                assert light_metrics["overflow"] <= 0
                captures["progress_completed_1440_light_es"] = _screenshot(
                    page,
                    f"{EVIDENCE_PREFIX}-ca01-progress-completed-1440x900-light-es.png",
                    replacements,
                )

                # --- Verificaciones de disco / datos / reinicio ---
                assert not worker_marker.exists(), "installed worker centinela was executed"
                assert installed_worker.read_bytes() == expected_worker
                for relative, content in expected_tools_dist.items():
                    target = app_root / Path(*relative.split("/"))
                    assert target.is_file(), relative
                    assert target.read_bytes() == content, relative
                for excluded_name in imp23b._EXCLUDED_DIST_BASENAMES:
                    assert not (app_root / "tools" / "dist" / excluded_name).exists()
                assert (app_root / "VERSION").read_text(encoding="utf-8") == "1.0.6\n"
                staging = app_root / ".update-staging"
                assert not staging.exists() or list(staging.iterdir()) == []
                assert list(app_root.rglob("update-error.log")) == []
                assert json.loads(
                    (app_root / ".update-status.json").read_text(encoding="utf-8")
                ) == {"status": "applied"}

                assert env_file.read_bytes() == env_before
                assert sentinel.read_bytes() == sentinel_before
                assert root["seed_doc"].read_bytes() == seed_before
                assert (
                    backups / "doclenz-backup-20260101-01.zip"
                ).read_bytes() == preexisting_backup_before
                backups_after = sorted(backups.glob("doclenz-backup-*.zip"))
                assert any(
                    path.name != "doclenz-backup-20260101-01.zip" for path in backups_after
                )
                assert len(backups_after) >= 2

                status_after = expect(
                    admin.request("GET", "/api/v1/settings/update/status"), 200
                ).json()
                assert status_after == {
                    "current_version": _EXPECTED_VERSION_AFTER,
                    "update_supported": True,
                    "last_update_status": "applied",
                }, status_after
                assert expect(admin.request("GET", "/api/v1/users"), 200).json() == users_before
                assert (
                    expect(admin.request("GET", "/api/v1/documents"), 200).json()
                    == documents_with_accents
                )
                assert (
                    expect(
                        admin.request("GET", "/api/v1/documents/doc-imp23b-seed"), 200
                    ).json()
                    == seed_detail_before
                )
                for key, entry in accent_pair.items():
                    assert (
                        expect(
                            admin.request(
                                "GET", f"/api/v1/documents/{entry['document_id']}"
                            ),
                            200,
                        ).json()
                        == accent_details_before[key]
                    )

                exact_accented = expect(
                    admin.request(
                        "POST",
                        "/api/v1/search?exact=true",
                        json_body={"query": _ACCENTED_ISSUER, "mode": "hybrid"},
                    ),
                    200,
                ).json()
                assert exact_accented["total"] == 1, exact_accented
                assert [
                    item["document_id"] for item in exact_accented["items"]
                ] == [accent_pair["accented"]["document_id"]], exact_accented
                exact_plain = expect(
                    admin.request(
                        "POST",
                        "/api/v1/search?exact=true",
                        json_body={"query": _PLAIN_ISSUER, "mode": "hybrid"},
                    ),
                    200,
                ).json()
                assert exact_plain["total"] == 1, exact_plain
                assert [
                    item["document_id"] for item in exact_plain["items"]
                ] == [accent_pair["plain"]["document_id"]], exact_plain
                non_exact = expect(
                    admin.request(
                        "POST",
                        "/api/v1/search",
                        json_body={"query": "BOTICA", "mode": "lexical"},
                    ),
                    200,
                ).json()
                non_exact_ids = {item["document_id"] for item in non_exact["items"]}
                assert {
                    accent_pair["accented"]["document_id"],
                    accent_pair["plain"]["document_id"],
                } <= non_exact_ids, non_exact

                # IMP24B: busqueda por campo y exacta sobre el servicio actualizado.
                field_exact = expect(
                    admin.request(
                        "POST",
                        "/api/v1/search?exact=true&field=issuer_name",
                        json_body={"query": _ACCENTED_ISSUER, "mode": "hybrid"},
                    ),
                    200,
                ).json()
                assert field_exact["total"] == 1, field_exact
                assert [
                    item["document_id"] for item in field_exact["items"]
                ] == [accent_pair["accented"]["document_id"]], field_exact
                assert _ACCENTED_ISSUER in field_exact["items"][0]["title"]
                assert "PROCERES" not in field_exact["items"][0]["title"]
                assert _ACCENTED_ISSUER in field_exact["items"][0]["citation"]
                field_normalized = expect(
                    admin.request(
                        "POST",
                        "/api/v1/search?field=issuer_name",
                        json_body={"query": _PLAIN_ISSUER, "mode": "hybrid"},
                    ),
                    200,
                ).json()
                assert field_normalized["total"] == 2, field_normalized
                assert {item["document_id"] for item in field_normalized["items"]} == {
                    accent_pair["accented"]["document_id"],
                    accent_pair["plain"]["document_id"],
                }
                field_items_isolated = expect(
                    admin.request(
                        "POST",
                        "/api/v1/search?exact=true&field=items",
                        json_body={"query": _ACCENTED_ISSUER, "mode": "hybrid"},
                    ),
                    200,
                ).json()
                assert field_items_isolated["total"] == 0, field_items_isolated

                connection = sqlite3.connect(
                    f"file:{root['db_file'].as_posix()}?mode=ro", uri=True
                )
                try:
                    users_rows = connection.execute(
                        "SELECT username, role, is_active FROM users ORDER BY username"
                    ).fetchall()
                    documents_rows = connection.execute(
                        "SELECT id FROM documents ORDER BY id"
                    ).fetchall()
                    receipts_rows = connection.execute(
                        "SELECT id FROM receipts ORDER BY id"
                    ).fetchall()
                finally:
                    connection.close()
                assert users_rows == [("admin", "admin", 1), ("user", "user", 1)], users_rows
                assert len(documents_rows) == 3, documents_rows
                assert len(receipts_rows) == 3, receipts_rows

                log_deadline = time.monotonic() + 10.0
                while time.monotonic() < log_deadline:
                    if log_path.is_file() and log_path.stat().st_size > 0:
                        break
                    time.sleep(0.25)
                assert log_path.is_file() and log_path.stat().st_size > 0
                log_text = log_path.read_text(encoding="utf-8", errors="replace")
                assert "Uvicorn running" in log_text or "Application startup complete" in log_text

                desktop_written = imp23b._read_shortcut(root["desktop_dir"] / "DocLenz.lnk")
                assert desktop_written["target"].lower().endswith("wscript.exe")
                assert "Iniciar-DocLenz.vbs" in desktop_written["arguments"]
                start_written = imp23b._read_shortcut(
                    root["programs_dir"] / "DocLenz" / "DocLenz.lnk"
                )
                assert start_written["target"].lower().endswith("wscript.exe")
                assert "Iniciar-DocLenz.vbs" in start_written["arguments"]
                stop_written = imp23b._read_shortcut(
                    root["programs_dir"] / "DocLenz" / "Detener DocLenz.lnk"
                )
                assert stop_written["target"].lower().endswith("detener-doclenz.bat")

                page.reload(wait_until="domcontentloaded")
                page.wait_for_selector("footer.footer", timeout=30_000)
                page.wait_for_function(
                    """(wanted) => document.querySelector('[data-testid="footer-version"]')
                        ?.textContent?.trim() === wanted""",
                    arg=f"DocLenz v{_EXPECTED_VERSION_AFTER}",
                    timeout=30_000,
                )
                footer_after = page.locator('[data-testid="footer-version"]').inner_text().strip()
                assert footer_after == f"DocLenz v{_EXPECTED_VERSION_AFTER}", footer_after
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                page.locator("#settings-tab-system").click()
                page.locator("#settings-panel-system").wait_for(state="visible", timeout=30_000)
                current_version.wait_for(state="visible", timeout=30_000)
                page.wait_for_function(
                    """(wanted) => document.querySelector('[data-testid="update-current-version"]')
                        ?.textContent?.trim() === wanted""",
                    arg=f"Versión actual: v{_EXPECTED_VERSION_AFTER}",
                    timeout=30_000,
                )

                # IMP24B: busqueda por campo/exacta y resaltado de frase completa
                # sobre la UI real servida por el servicio reiniciado v1.0.6.
                page.goto(origin + "/search", wait_until="domcontentloaded")
                page.wait_for_selector(".search-form", timeout=30_000)
                assert page.locator("#search-field").is_visible()
                assert page.locator("#search-exact").is_visible()
                page.select_option("#search-field", "issuer_name")
                page.fill("#search-query", _ACCENTED_ISSUER)
                page.check("#search-exact")
                with page.expect_response(
                    lambda response: "/api/v1/search" in response.url
                    and response.request.method == "POST"
                    and "exact=true" in response.url
                    and "field=issuer_name" in response.url,
                    timeout=90_000,
                ) as field_ui_info:
                    _submit_search(page)
                field_ui_response = field_ui_info.value
                assert field_ui_response.status == 200, field_ui_response.text()[:400]
                field_ui_body = field_ui_response.json()
                assert field_ui_body["total"] == 1, field_ui_body
                assert [
                    item["document_id"] for item in field_ui_body["items"]
                ] == [accent_pair["accented"]["document_id"]], field_ui_body
                _wait_card_count(page, 1)
                field_marks = [
                    text.casefold()
                    for text in page.locator(
                        '[data-testid="search-result-list"] mark'
                    ).all_inner_texts()
                ]
                assert field_marks, "no marks rendered after update"
                assert all(mark == _ACCENTED_ISSUER.casefold() for mark in field_marks), (
                    field_marks
                )
                assert not any(mark in {"botica", "farma"} for mark in field_marks)
                field_card_text = page.locator(
                    '[data-testid="search-result-list"]'
                ).inner_text()
                assert _ACCENTED_ISSUER in field_card_text
                assert _PLAIN_ISSUER not in field_card_text
                assert events["page_errors"] == [], events["page_errors"]
                assert events["server_errors"] == [], events["server_errors"]
            finally:
                context.close()
                browser.close()

        stop = imp23b._stop_via_bat(root, workdir, child_env)
        assert stop["returncode"] == 0, stop
        assert "DocLenz detenido" in stop["stdout"], stop
        _wait_port_closed(port)
        assert _netstat_listening_pids(port) == set()
        assert log_path.is_file() and log_path.stat().st_size > 0

        assert root["installer_source"].stat().st_size == _FINAL_INSTALLER_BYTES
        assert (
            _sha256_bytes(root["installer_source"].read_bytes()) == _FINAL_INSTALLER_SHA256
        )
        assert root["update_source"].stat().st_size == _FINAL_UPDATE_BYTES
        assert _sha256_bytes(root["update_source"].read_bytes()) == _FINAL_UPDATE_SHA256

        details = {
            "workdir": workdir.relative_to(PROJECT_ROOT).as_posix(),
            "instalacion": "aislada-equivalente-v1.0.5-desde-payload-embebido-instalador-final",
            "installer_zip": {
                "name": _FINAL_INSTALLER_NAME,
                "bytes": _FINAL_INSTALLER_BYTES,
                "sha256": _FINAL_INSTALLER_SHA256,
                "embedded_payload": {
                    "name": _FINAL_UPDATE_NAME,
                    "bytes": _FINAL_UPDATE_BYTES,
                    "sha256": _FINAL_UPDATE_SHA256,
                    "manifest_version": _EXPECTED_VERSION_AFTER,
                    "entries": 118,
                    "files": 117,
                    "identical_to_update": True,
                },
            },
            "update_zip": {
                "name": _FINAL_UPDATE_NAME,
                "bytes": _FINAL_UPDATE_BYTES,
                "sha256": _FINAL_UPDATE_SHA256,
                "manifest_version": _EXPECTED_VERSION_AFTER,
                "entries": 118,
                "files": 117,
            },
            "models": {
                "ocr_preseeded_hashes": imp23b._OCR_SHA256,
                "embeddings_cache_copied_to_iso_root": True,
                "hf_hub_offline": True,
            },
            "launcher_before": {
                **launch,
                "health": health_before,
                "health_seconds": launch_health_seconds,
                "main_window_handle": 0,
                "server_pid": old_pid,
                "port": port,
                "log_created": True,
            },
            "update_apply": {
                "status": applied_response.status,
                "body": apply_body,
                "request_seconds": apply_seconds,
                "inspect_body": inspect_body,
                "old_pid": old_pid,
                "old_process_gone": True,
                "old_process_exit_seconds": old_process_exit_seconds,
                "new_pid": new_pid,
                "new_pid_main_window_handle": main_window_handle,
                "relaunch_health_seconds": relaunch_seconds,
                "health_after": health_after,
                "status_after": status_after,
                "log_created": True,
            },
            "progress_bar": {
                "waiting_metrics_360_dark_en": waiting_metrics,
                "completed_metrics_360_dark_en": completed_metrics,
                "completed_metrics_1440_light_es": light_metrics,
                "observed_log": progress_log,
                "stages": ["validating:15", "applying:40", "waiting:45-90", "completed:100"],
                "aria_role_status_live_polite": True,
                "progress_value_max_aria_consistent": True,
                "button_disabled_after_success": True,
                "overflow_360_dark_en": 0,
            },
            "system_and_footer": {
                "login_footer_before": login_footer,
                "system_before": f"Current version: v{_EXPECTED_VERSION_BEFORE}",
                "footer_after_no_reload": footer_after_no_reload,
                "system_after_no_reload": system_after,
                "footer_after_reload": footer_after,
            },
            "exact_search_after_update": {
                "accented_total": exact_accented["total"],
                "accented_document_id": accent_pair["accented"]["document_id"],
                "plain_total": exact_plain["total"],
                "plain_document_id": accent_pair["plain"]["document_id"],
                "non_exact_ids_contains_pair": True,
                "field_issuer_name_exact_total": field_exact["total"],
                "field_issuer_name_exact_title_coherent": True,
                "field_issuer_name_normalized_total": field_normalized["total"],
                "field_items_isolated_total": field_items_isolated["total"],
                "ui_field_exact_after_update_total": field_ui_body["total"],
                "ui_full_phrase_marks_only": True,
            },
            "payload_worker": {
                "installed_worker_replaced_by_payload": True,
                "installed_worker_sentinel_absent": True,
                "tools_dist_files_copied_equal_zip": len(expected_tools_dist),
                "tools_dist_readme_copied": True,
                "excluded_tools_dist_absent": True,
                "job_staging_clean": True,
                "update_error_log_absent": True,
            },
            "data_integrity": {
                "env_preserved_exact": True,
                "sentinel_preserved": True,
                "seed_document_preserved": True,
                "preexisting_backup_preserved": True,
                "preventive_backups_total": len(backups_after),
                "users_preserved": True,
                "documents_preserved": True,
                "receipts_preserved": True,
                "users_rows": [list(row) for row in users_rows],
                "documents_count": len(documents_rows),
                "receipts_count": len(receipts_rows),
                "shortcuts_wscript_vbs_and_detener": True,
            },
            "browser": {
                "page_errors": events["page_errors"],
                "server_errors": events["server_errors"],
                "console_errors_expected_4xx": len(events["console_errors"]),
            },
            "stop": stop,
            "port_closed_after_stop": True,
            "captures": captures,
        }
        _write_evidence(
            f"{EVIDENCE_PREFIX}-ca01-ca03-real-update.json", details, replacements
        )
    finally:
        if root is not None:
            launch_env = imp23b._child_env(root["env_values"])
            try:
                imp23b._stop_via_bat(root, workdir, launch_env)
            except Exception:
                pass
        _cleanup_workdir(workdir, port)
