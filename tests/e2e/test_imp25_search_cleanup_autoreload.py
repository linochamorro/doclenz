"""IMP25-T03 (CA-01..CA-05): E2E real de /search simplificado, «Limpiar filtros»,
Cache-Control de index.html, recarga automatica tras actualizar y ciclo real
aislado v1.0.6 -> v1.0.7 con el payload embebido del instalador final.

Playwright real (Edge/Chromium headless) sin mocks de API ni `page.route`;
100 % datos sinteticos bajo `tests/.tmp`; teardown completo sin tocar la
instalacion real de Lino ni el puerto 8000 preexistente.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from playwright.sync_api import sync_playwright

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_HERE / "support"))

from api import ApiClient, expect  # noqa: E402
from constants import (
    ADMIN_PASSWORD,
    ADMIN_USERNAME,
    BROWSER_CHANNEL,
    USER_USERNAME,
)  # noqa: E402

import test_imp23b_clean_install_update as imp23b  # noqa: E402
import test_imp24_progress_exact_search as imp24  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TESTS_TMP = PROJECT_ROOT / "tests" / ".tmp"

_ACCENTED_ISSUER = "BOTICA PRÓCERES FARMA"
_NOISE_ISSUER = "EMISOR DISTINTO S.A.C."
_NO_CACHE = "no-cache, no-store, must-revalidate"
_OPTIONS_ES = [
    "all",
    "issuer_name",
    "issuer_ruc",
    "customer_name",
    "customer_doc_number",
    "receipt_number",
    "items",
]
_WINDOWS_READY = (
    os.name == "nt"
    and shutil.which("powershell.exe") is not None
    and shutil.which("wscript.exe") is not None
)


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _raw_http(
    port: int, method: str, path: str
) -> tuple[int, dict[str, str], bytes]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    try:
        connection.request(method, path)
        response = connection.getresponse()
        body = response.read()
        headers = {key.lower(): value for key, value in response.getheaders()}
        return response.status, headers, body
    finally:
        connection.close()


def _clean_search_form(page: Any) -> None:
    page.wait_for_function(
        """() => {
            const query = document.querySelector('#search-query');
            const field = document.querySelector('#search-field');
            const exact = document.querySelector('#search-exact');
            const type = document.querySelector('#search-receipt-type');
            const from = document.querySelector('#search-date-from');
            const to = document.querySelector('#search-date-to');
            const min = document.querySelector('#search-amount-min');
            const max = document.querySelector('#search-amount-max');
            const clear = document.querySelector('[data-testid="search-clear-filters"]');
            const initial = document.querySelector('[data-testid="search-initial"]');
            return !!query && !!field && !!exact && !!type && !!from && !!to
                && !!min && !!max && !!clear && !!initial
                && query.value === '' && field.value === 'all'
                && !exact.checked && type.value === '' && from.value === ''
                && to.value === '' && min.value === '' && max.value === ''
                && clear.disabled === true;
        }""",
        timeout=30_000,
    )
    assert page.evaluate("() => sessionStorage.getItem('doclenz.searchState.v1')") is None


def _no_removed_search_controls(page: Any, *, english: bool = False) -> None:
    assert page.locator("#search-phrase").count() == 0
    assert page.locator("#search-mode").count() == 0
    view_text = page.locator(".view").inner_text()
    banned = ("Exact phrase", "Mode") if english else ("Frase exacta", "Modo")
    for text in banned:
        assert text not in view_text, (text, view_text[:300])
    option_texts = [
        text.strip()
        for text in page.locator(".search-form select option").all_inner_texts()
    ]
    for removed_option in (
        "Híbrido",
        "Léxico",
        "Semántico",
        "Hybrid",
        "Lexical",
        "Semantic",
    ):
        assert removed_option not in option_texts, (removed_option, option_texts)


def _login_ui(page: Any, origin: str) -> None:
    page.goto(origin + "/login", wait_until="domcontentloaded")
    page.wait_for_selector("footer.footer", timeout=30_000)
    page.fill("#login-username", ADMIN_USERNAME)
    page.fill("#login-password", ADMIN_PASSWORD)
    page.locator(".login-form button[type=submit]").click()
    page.wait_for_url(origin + "/", timeout=30_000)
    page.wait_for_selector(".app-shell .topbar", timeout=30_000)


def _wait_search_response(page: Any, action: Any) -> tuple[Any, dict[str, Any]]:
    with page.expect_response(
        lambda response: "/api/v1/search" in response.url
        and response.request.method == "POST",
        timeout=90_000,
    ) as response_info:
        action()
    response = response_info.value
    assert response.status == 200, (response.status, response.text()[:400])
    return response, response.json()


@pytest.mark.skipif(
    not _WINDOWS_READY,
    reason="E2E real con backend/frontend aislados solo disponible en Windows",
)
def test_imp25_search_cleanup_clear_filters_and_cache_live_playwright() -> None:
    port = imp24._free_port()
    workdir = TESTS_TMP / f"imp25-search-{uuid4().hex[:14]}"
    workdir.mkdir(parents=True)
    server: dict[str, Any] | None = None
    try:
        server = imp24._seed_isolated_production(workdir, port=port)
        origin: str = server["origin"]
        admin = ApiClient.login(origin, ADMIN_USERNAME, ADMIN_PASSWORD)
        real_doc = imp24._upload_synthetic_receipt(
            admin,
            key="imp25-botica",
            receipt_type="factura",
            issuer_name=_ACCENTED_ISSUER,
            issue_date="2026-06-15",
            total_amount="118.00",
        )
        noise_doc = imp24._upload_synthetic_receipt(
            admin,
            key="imp25-ruido",
            receipt_type="boleta",
            issuer_name=_NOISE_ISSUER,
            issue_date="2026-06-20",
            total_amount="45.00",
        )
        assert real_doc["document_id"] != noise_doc["document_id"]

        # --- Cache-Control real de index.html y assets con hash ------------
        status, headers, index_body = _raw_http(port, "GET", "/")
        assert status == 200 and "text/html" in headers.get("content-type", "")
        assert headers.get("cache-control") == _NO_CACHE, headers
        assert headers.get("x-content-type-options") == "nosniff", headers
        index_text = index_body.decode("utf-8")
        for spa_path in ("/search", "/settings", "/library", "/index.html"):
            status, spa_headers, spa_body = _raw_http(port, "GET", spa_path)
            assert status == 200, spa_path
            assert spa_headers.get("cache-control") == _NO_CACHE, (spa_path, spa_headers)
            assert spa_body == index_body, spa_path
            head_status, head_headers, head_body = _raw_http(port, "HEAD", spa_path)
            assert head_status == 200, spa_path
            assert head_body == b"", spa_path
            assert head_headers.get("cache-control") == _NO_CACHE, (spa_path, head_headers)
            assert int(head_headers.get("content-length", "0")) == len(index_body), spa_path
        asset_paths = re.findall(r'(?:src|href)="(/assets/[^"]+)"', index_text)
        assert len(asset_paths) >= 2, asset_paths
        for asset_path in asset_paths:
            status, asset_headers, asset_body = _raw_http(port, "GET", asset_path)
            assert status == 200 and asset_body, asset_path
            cache = asset_headers.get("cache-control", "").lower()
            assert "no-store" not in cache and "no-cache" not in cache, (
                asset_path,
                asset_headers,
            )
            head_status, head_headers, head_body = _raw_http(port, "HEAD", asset_path)
            assert head_status == 200 and head_body == b"", asset_path
            head_cache = head_headers.get("cache-control", "").lower()
            assert "no-store" not in head_cache and "no-cache" not in head_cache, (
                asset_path,
                head_headers,
            )

        events: dict[str, list[Any]] = {}
        captures: dict[str, Any] = {}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)
            context, page, events = imp24._new_tracked_page(
                browser,
                viewport={"width": 1440, "height": 900},
                theme="light",
                locale="es-ES",
            )
            try:
                _login_ui(page, origin)
                page.goto(origin + "/search", wait_until="domcontentloaded")
                page.wait_for_selector(".search-form", timeout=30_000)
                page.locator('[data-testid="search-initial"]').wait_for(
                    state="visible", timeout=20_000
                )
                _clean_search_form(page)
                _no_removed_search_controls(page)

                # Controles permitidos y 7 opciones de «Buscar en:».
                assert page.locator("#search-query").count() == 1
                assert page.locator("#search-field").count() == 1
                option_values = page.locator("#search-field option").evaluate_all(
                    "(options) => options.map((option) => option.value)"
                )
                assert option_values == _OPTIONS_ES, option_values
                assert page.locator("#search-field option").count() == 7
                assert page.locator("#search-exact").count() == 1
                assert page.locator("#search-exact").is_checked() is False
                for selector in (
                    "#search-receipt-type",
                    "#search-date-from",
                    "#search-date-to",
                    "#search-amount-min",
                    "#search-amount-max",
                ):
                    assert page.locator(selector).count() == 1, selector
                    assert page.locator(selector).is_visible(), selector
                assert page.get_by_role("button", name="Buscar", exact=True).count() == 1
                clear = page.locator('[data-testid="search-clear-filters"]')
                assert clear.inner_text().strip() == "Limpiar filtros"
                assert clear.is_disabled() is True

                # «Limpiar filtros» se habilita con texto y limpia sin buscar.
                page.fill("#search-query", "BORRADOR SINTETICO")
                assert clear.is_enabled() is True
                before_clear_requests = len(events["search_requests"])
                clear.click()
                _clean_search_form(page)
                page.wait_for_timeout(400)
                assert len(events["search_requests"]) == before_clear_requests

                # Se habilita con cada filtro visible, campo y exacta.
                trigger_cases: list[tuple[str, Any]] = [
                    ("tipo", lambda: page.select_option("#search-receipt-type", "boleta")),
                    ("fecha_desde", lambda: page.fill("#search-date-from", "2026-01-01")),
                    ("fecha_hasta", lambda: page.fill("#search-date-to", "2026-12-31")),
                    ("monto_min", lambda: page.fill("#search-amount-min", "10")),
                    ("monto_max", lambda: page.fill("#search-amount-max", "200")),
                    ("campo", lambda: page.select_option("#search-field", "issuer_name")),
                    ("exacta", lambda: page.check("#search-exact")),
                ]
                for label, trigger in trigger_cases:
                    trigger()
                    assert clear.is_enabled() is True, label
                    clear.click()
                    _clean_search_form(page)

                # Error de validación + limpieza de errores.
                page.get_by_role("button", name="Buscar", exact=True).click()
                error = page.get_by_role("alert")
                error.wait_for(state="visible", timeout=10_000)
                assert "Escribe un texto o activa al menos un filtro." in error.inner_text()
                page.fill("#search-query", "error temporal")
                assert clear.is_enabled() is True
                clear.click()
                _clean_search_form(page)
                assert page.get_by_role("alert").count() == 0

                # Búsqueda real con todos los filtros, selección y cola activa.
                page.fill("#search-query", _ACCENTED_ISSUER)
                page.select_option("#search-field", "issuer_name")
                page.check("#search-exact")
                page.select_option("#search-receipt-type", "factura")
                page.fill("#search-date-from", "2026-06-01")
                page.fill("#search-date-to", "2026-06-30")
                page.fill("#search-amount-min", "100")
                page.fill("#search-amount-max", "120")
                response, body = _wait_search_response(
                    page,
                    lambda: page.get_by_role("button", name="Buscar", exact=True).click(),
                )
                assert "exact=true" in response.url and "field=issuer_name" in response.url
                assert body["total"] == 1, body
                assert [item["document_id"] for item in body["items"]] == [
                    real_doc["document_id"]
                ]
                imp24._wait_card_count(page, 1)
                stored = page.evaluate(
                    "() => sessionStorage.getItem('doclenz.searchState.v1')"
                )
                assert stored is not None
                stored_payload = json.loads(stored)
                stored_text = json.dumps(stored_payload, ensure_ascii=False)
                assert _ACCENTED_ISSUER in stored_text
                assert "issuer_name" in stored_text
                assert "exact" in stored_text
                assert '"mode"' not in stored_text and '"phrase"' not in stored_text

                card = page.locator(
                    f'.result-card:has(a[href^="/documents/{real_doc["document_id"]}"])'
                ).first
                card.wait_for(state="visible", timeout=30_000)
                card.locator('[data-testid="search-card-select"]').check()
                assert (
                    page.locator('[data-testid="search-selection-count"]')
                    .inner_text()
                    .strip()
                    == "1 seleccionados"
                )
                page.locator('[data-testid="search-view-selected"]').click()
                page.locator('[data-testid="search-queue"]').wait_for(
                    state="visible", timeout=20_000
                )
                assert (
                    page.locator('[data-testid="search-queue"] .selection-queue-position')
                    .inner_text()
                    .strip()
                    == "1 de 1"
                )

                # Limpiar filtros con selección/cola activa: todo vuelve a cero
                # y NO se emite una nueva búsqueda.
                before_clear = len(events["search_requests"])
                clear.click()
                _clean_search_form(page)
                assert page.locator('[data-testid="search-queue"]').count() == 0
                assert page.locator('[data-testid="search-selection-bar"]').count() == 0
                assert page.locator(".result-list .result-card").count() == 0
                page.wait_for_timeout(500)
                assert len(events["search_requests"]) == before_clear
                assert page.evaluate(
                    "() => sessionStorage.getItem('doclenz.searchState.v1')"
                ) is None

                # Tras limpiar, volver a buscar funciona normal.
                page.fill("#search-query", _ACCENTED_ISSUER)
                page.select_option("#search-field", "issuer_name")
                page.check("#search-exact")
                page.select_option("#search-receipt-type", "factura")
                page.fill("#search-date-from", "2026-06-01")
                page.fill("#search-date-to", "2026-06-30")
                page.fill("#search-amount-min", "100")
                page.fill("#search-amount-max", "120")
                response, body = _wait_search_response(
                    page,
                    lambda: page.get_by_role("button", name="Buscar", exact=True).click(),
                )
                assert body["total"] == 1, body
                imp24._wait_card_count(page, 1)
                assert page.locator(
                    f'.result-card:has(a[href^="/documents/{real_doc["document_id"]}"])'
                ).count() == 1
                assert page.locator(
                    f'.result-card:has(a[href^="/documents/{noise_doc["document_id"]}"])'
                ).count() == 0
                marks = [
                    mark.casefold()
                    for mark in page.locator(
                        '[data-testid="search-result-list"] mark'
                    ).all_inner_texts()
                ]
                assert marks and all(mark == _ACCENTED_ISSUER.casefold() for mark in marks)

                # Persistencia con «← Atrás» conservando todos los controles.
                page.locator('[data-testid="search-result-list"] .citation-link').first.click()
                page.wait_for_url("**/documents/*", timeout=30_000)
                page.wait_for_selector(".viewer-grid", timeout=60_000)
                page.locator('[data-testid="viewer-back"]').click()
                page.wait_for_url("**/search", timeout=30_000)
                imp24._wait_card_count(page, 1)
                assert page.locator("#search-query").input_value() == _ACCENTED_ISSUER
                assert page.locator("#search-field").input_value() == "issuer_name"
                assert page.locator("#search-exact").is_checked() is True
                assert page.locator("#search-receipt-type").input_value() == "factura"
                assert page.locator("#search-date-from").input_value() == "2026-06-01"
                assert page.locator("#search-date-to").input_value() == "2026-06-30"
                assert page.locator("#search-amount-min").input_value() == "100"
                assert page.locator("#search-amount-max").input_value() == "120"
                _no_removed_search_controls(page)
                assert page.locator(
                    f'.result-card:has(a[href^="/documents/{real_doc["document_id"]}"])'
                ).count() == 1
                captures["persisted_back"] = {
                    "query": _ACCENTED_ISSUER,
                    "field": "issuer_name",
                    "exact": True,
                    "cards": 1,
                }

                # ES -> EN real y ausencia de controles/textos retirados.
                imp24._set_language(page, "English", "en")
                _no_removed_search_controls(page, english=True)
                assert (
                    page.locator('[data-testid="search-clear-filters"]').inner_text().strip()
                    == "Clear filters"
                )
                assert page.get_by_role("button", name="Search", exact=True).count() == 1
                clear_en = page.locator('[data-testid="search-clear-filters"]')
                clear_en.click()
                _clean_search_form(page)
                imp24._set_language(page, "Español", "es")

                # 360x800 Claro/Oscuro ES/EN sin overflow horizontal.
                page.set_viewport_size({"width": 360, "height": 800})
                for theme in ("light", "dark"):
                    if theme == "dark":
                        switch = page.locator("button.theme-switch")
                        if switch.get_attribute("aria-checked") != "true":
                            switch.click()
                        page.wait_for_function(
                            "() => document.documentElement.getAttribute('data-theme') === 'dark'"
                        )
                    else:
                        page.wait_for_function(
                            "() => document.documentElement.getAttribute('data-theme') === 'light'"
                        )
                    for label, code, english in (
                        ("Español", "es", False),
                        ("English", "en", True),
                    ):
                        imp24._set_language(page, label, code)
                        _no_removed_search_controls(page, english=english)
                        assert imp24._measure_overflow(page) <= 0, (theme, code)
                        for selector in (
                            "#search-query",
                            "#search-field",
                            "#search-exact",
                            "#search-receipt-type",
                            "#search-date-from",
                            "#search-date-to",
                            "#search-amount-min",
                            "#search-amount-max",
                        ):
                            assert page.locator(selector).is_visible(), (theme, code, selector)
                        assert (
                            page.locator('[data-testid="search-clear-filters"]').is_visible()
                        )

                assert events["page_errors"] == [], events["page_errors"]
                assert events["server_errors"] == [], events["server_errors"]
                assert all("HTTP 5" not in entry for entry in events["server_errors"])
            finally:
                context.close()
                browser.close()
    finally:
        if server is not None:
            process = server["process"]
            if process.poll() is None:
                imp24._kill_tree(process.pid)
                try:
                    process.wait(timeout=10.0)
                except subprocess.TimeoutExpired:
                    process.kill()
            server["log_handle"].close()
        imp24._cleanup_workdir(workdir, port)


@pytest.mark.skipif(
    not _WINDOWS_READY,
    reason="Ciclo real aislado con wscript/PowerShell solo disponible en Windows",
)
def test_imp25_real_managed_update_v106_to_v107_autoreload() -> None:
    port = imp24._free_port()
    origin = f"http://127.0.0.1:{port}"
    workdir = TESTS_TMP / f"imp25-update-{uuid4().hex[:14]}"
    workdir.mkdir(parents=True)
    root: dict[str, Any] | None = None
    old_pid = 0
    try:
        repo_python = imp23b._repo_python()
        root = imp23b._prepare_final_install(workdir, port, repo_python)
        app_root: Path = root["app_root"]
        env_file: Path = root["env_file"]
        sentinel: Path = root["sentinel"]
        storage: Path = root["storage"]
        backups: Path = root["backups"]
        seed_doc: Path = root["seed_doc"]
        update_copy: Path = root["update_copy"]
        installer_source: Path = root["installer_source"]
        update_source: Path = root["update_source"]
        assert update_copy.stat().st_size == imp23b._FINAL_UPDATE_BYTES
        assert _sha256_bytes(update_copy.read_bytes()) == imp23b._FINAL_UPDATE_SHA256
        assert update_copy.read_bytes() == installer_payload(installer_source)
        with zipfile.ZipFile(update_copy) as archive:
            manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
            assert manifest["version"] == "1.0.7"
            assert archive.read("VERSION") == b"1.0.7\n"
            assert len(archive.namelist()) == 118 and len(manifest["files"]) == 117
            expected_worker = archive.read("tools/dist/apply-update.ps1")
            expected_tools_dist = {
                name: archive.read(name)
                for name in archive.namelist()
                if name.startswith("tools/dist/")
            }
        assert len(expected_tools_dist) == 5, sorted(expected_tools_dist)
        expected_files = len(manifest["files"])
        expected_bytes = sum(int(item["size"]) for item in manifest["files"])

        env_before = env_file.read_bytes()
        sentinel_before = sentinel.read_bytes()
        seed_before = seed_doc.read_bytes()
        preexisting_backup_before = (
            backups / "doclenz-backup-20260101-01.zip"
        ).read_bytes()
        assert (app_root / "VERSION").read_text(encoding="utf-8") == "1.0.6\n"

        child_env = imp23b._child_env(root["env_values"])
        assert child_env.get("HF_HUB_OFFLINE") == "1"
        assert child_env.get("DOCLENZ_MANAGED_RESTART") == "1"
        imp23b._migrate_and_seed(root, child_env)

        launch = imp23b._launch_vbs(root, workdir, child_env)
        health_before, health_before_seconds = imp23b._wait_health(
            origin, "1.0.6", 90.0
        )
        assert health_before == {
            "status": "ok",
            "db_backend": "sqlite",
            "llm_enabled": False,
            "version": "1.0.6",
        }, health_before
        pids = imp23b._netstat_listening_pids(port)
        assert pids, "el lanzador VBS no inicio el servidor"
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
        assert documents_before["items"][0]["id"] == "doc-imp23b-seed"
        seed_detail_before = expect(
            admin.request("GET", "/api/v1/documents/doc-imp23b-seed"), 200
        ).json()
        assert seed_detail_before["receipt"]["receipt_number"] == "B020-00000077"

        installed_worker = app_root / "tools" / "dist" / "apply-update.ps1"
        assert installed_worker.is_file()
        assert installed_worker.read_bytes() == expected_worker
        installed_worker.write_text(imp23b._CENTINELA_SCRIPT, encoding="utf-8")
        worker_marker = app_root / "data" / "installed-worker-used.txt"
        assert not worker_marker.exists()

        events: dict[str, list[str]] = {
            "page_errors": [],
            "console_errors": [],
            "server_errors": [],
        }
        captures: dict[str, Any] = {}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)
            context, page = imp23b._new_page(browser, origin, events)
            try:
                page.goto(origin + "/login", wait_until="domcontentloaded")
                page.wait_for_selector("footer.footer", timeout=30_000)
                assert (
                    page.locator('[data-testid="footer-version"]').inner_text().strip()
                    == "DocLenz v1.0.6"
                )
                imp23b._login_ui(page, origin)
                page.wait_for_function(
                    """() => document.querySelector('[data-testid="footer-version"]')
                        ?.textContent?.trim() === 'DocLenz v1.0.6'""",
                    timeout=30_000,
                )
                page.goto(origin + "/settings", wait_until="domcontentloaded")
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                page.locator("#settings-tab-system").click()
                page.locator("#settings-panel-system").wait_for(
                    state="visible", timeout=30_000
                )
                current_version = page.locator('[data-testid="update-current-version"]')
                current_version.wait_for(state="visible", timeout=30_000)
                page.wait_for_function(
                    """() => document.querySelector('[data-testid="update-current-version"]')
                        ?.textContent?.trim() === 'Versión actual: v1.0.6'""",
                    timeout=30_000,
                )
                assert current_version.inner_text().strip() == "Versión actual: v1.0.6"

                # La UI de /search ya es la nueva (sin controles retirados).
                page.goto(origin + "/search", wait_until="domcontentloaded")
                page.wait_for_selector(".search-form", timeout=30_000)
                assert page.locator("#search-field").is_visible()
                assert page.locator("#search-exact").is_visible()
                assert page.locator('[data-testid="search-clear-filters"]').is_visible()
                assert page.locator("#search-phrase").count() == 0
                assert page.locator("#search-mode").count() == 0
                assert "Frase exacta" not in page.locator(".view").inner_text()
                assert "Modo" not in page.locator(".view").inner_text()

                # Actualización real gestionada v1.0.6 -> v1.0.7 en un paso.
                page.goto(origin + "/settings", wait_until="domcontentloaded")
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                page.locator("#settings-tab-system").click()
                page.locator("#settings-panel-system").wait_for(
                    state="visible", timeout=30_000
                )
                update_section = page.locator('[data-testid="settings-update-section"]')
                update_section.wait_for(state="visible", timeout=30_000)
                current_version.wait_for(state="visible", timeout=30_000)
                page.evaluate(imp23b._PROGRESS_OBSERVER_JS)
                page.add_init_script(
                    "sessionStorage.setItem('doclenz.e2eReloadCount', "
                    "String(Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0') + 1));"
                )
                file_input = page.locator('[data-testid="settings-update-file"]')
                apply_button = page.locator('[data-testid="update-apply"]')
                with page.expect_response(
                    lambda response: "/api/v1/settings/update/inspect" in response.url
                    and response.request.method == "POST",
                    timeout=120_000,
                ) as inspect_info:
                    file_input.set_input_files(str(update_copy))
                inspected = inspect_info.value
                assert inspected.status == 200, inspected.text()
                inspect_body = inspected.json()
                assert inspect_body == {
                    "valid": True,
                    "current_version": "1.0.6",
                    "target_version": "1.0.7",
                    "file_count": expected_files,
                    "total_bytes": expected_bytes,
                    "sha256_verified": True,
                    "is_same_version": False,
                    "is_downgrade": False,
                }, inspect_body
                card = page.locator('[data-testid="update-inspect-card"]')
                card.wait_for(state="visible", timeout=30_000)
                card_text = card.inner_text()
                assert "doclenz-update-v1.0.7.zip" in card_text
                assert "v1.0.6 → v1.0.7" in card_text
                assert f"{expected_files} archivos" in card_text
                assert "Integridad SHA-256 verificada" in card_text
                assert apply_button.is_enabled() is True

                apply_button.click()
                dialog = page.locator('[data-testid="settings-update-confirm-dialog"]')
                dialog.wait_for(state="visible", timeout=30_000)
                assert dialog.get_attribute("role") == "dialog"
                assert dialog.get_attribute("aria-modal") == "true"
                assert "respaldo preventivo" in dialog.inner_text().lower()
                apply_started = time.monotonic()
                with page.expect_response(
                    lambda response: "/api/v1/settings/update/apply" in response.url
                    and response.request.method == "POST",
                    timeout=180_000,
                ) as apply_info:
                    dialog.locator('[data-testid="update-confirm-apply"]').click()
                applied_response = apply_info.value
                apply_seconds = round(time.monotonic() - apply_started, 3)
                assert applied_response.status == 200, applied_response.text()
                applied_body = applied_response.json()
                assert applied_body == {
                    "status": "restarting",
                    "previous_version": "1.0.6",
                    "target_version": "1.0.7",
                    "backup_created": True,
                    "restart_required": True,
                }, applied_body

                # Barra de progreso visible (waiting 45-90 %) antes del reinicio.
                page.wait_for_selector(
                    '[data-testid="update-restarting"][data-stage="waiting"]',
                    state="visible",
                    timeout=60_000,
                )
                waiting_metrics = page.evaluate(
                    """() => {
                        const box = document.querySelector('[data-testid="update-restarting"]');
                        const bar = box.querySelector('[data-testid="update-progress-bar"]');
                        return {
                            stage: box.getAttribute('data-stage'),
                            value: Number(bar.value),
                            max: Number(bar.max),
                            ariaNow: bar.getAttribute('aria-valuenow'),
                            ariaMin: bar.getAttribute('aria-valuemin'),
                            ariaMax: bar.getAttribute('aria-valuemax'),
                            role: box.getAttribute('role'),
                            live: box.getAttribute('aria-live'),
                            label: box.querySelector('[data-testid="update-progress-label"]')
                                .textContent.trim(),
                        };
                    }"""
                )
                assert waiting_metrics["stage"] == "waiting", waiting_metrics
                assert 45 <= waiting_metrics["value"] <= 90, waiting_metrics
                assert waiting_metrics["max"] == 100
                assert waiting_metrics["ariaMax"] == "100"
                assert waiting_metrics["ariaMin"] == "0"
                assert waiting_metrics["ariaNow"] == str(waiting_metrics["value"])
                assert waiting_metrics["role"] == "status"
                assert waiting_metrics["live"] == "polite"
                assert "Esperando reconexión del servidor" in waiting_metrics["label"]

                death_started = time.monotonic()
                death_deadline = death_started + 15.0
                while time.monotonic() < death_deadline:
                    if not imp23b._process_exists(old_pid):
                        break
                    time.sleep(0.15)
                old_process_exit_seconds = round(time.monotonic() - death_started, 3)
                assert not imp23b._process_exists(old_pid), "old server PID did not exit"
                health_after, relaunch_seconds = imp23b._wait_health(
                    origin, "1.0.7", 90.0
                )
                assert health_after == {
                    "status": "ok",
                    "db_backend": "sqlite",
                    "llm_enabled": False,
                    "version": "1.0.7",
                }, health_after
                new_pids = imp23b._netstat_listening_pids(port)
                assert new_pids and old_pid not in new_pids, (old_pid, new_pids)
                new_pid = min(new_pids)
                assert imp23b._main_window_handle(new_pid) == 0

                # Recarga automática real sin Ctrl+F5 y banner restaurado.
                page.wait_for_function(
                    "() => Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0') >= 1",
                    timeout=90_000,
                )
                assert int(
                    page.evaluate(
                        "() => Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0')"
                    )
                ) >= 1
                page.wait_for_load_state("domcontentloaded", timeout=60_000)
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                assert page.url == origin + "/settings", page.url
                page.locator("#settings-tab-system").click()
                page.locator("#settings-panel-system").wait_for(
                    state="visible", timeout=30_000
                )
                applied_banner = page.locator('[data-testid="update-applied"]')
                applied_banner.wait_for(state="visible", timeout=60_000)
                assert applied_banner.inner_text().strip() == (
                    "Actualización aplicada. Nueva versión: v1.0.7."
                )
                assert page.locator('[data-testid="update-apply"]').is_disabled() is True
                assert page.locator('[data-testid="update-progress-bar"]').count() == 0
                assert page.evaluate(
                    "() => sessionStorage.getItem('doclenz.updateAppliedNotice.v1')"
                ) is None
                page.wait_for_function(
                    """() => document.querySelector('[data-testid="update-current-version"]')
                        ?.textContent?.trim() === 'Versión actual: v1.0.7'""",
                    timeout=30_000,
                )
                assert current_version.inner_text().strip() == "Versión actual: v1.0.7"
                page.wait_for_function(
                    """() => document.querySelector('[data-testid="footer-version"]')
                        ?.textContent?.trim() === 'DocLenz v1.0.7'""",
                    timeout=30_000,
                )
                assert (
                    page.locator('[data-testid="footer-version"]').inner_text().strip()
                    == "DocLenz v1.0.7"
                )

                # Progreso real 15 -> 40 -> 45-90 -> 100 observado y persistido
                # a través de la recarga automática.
                progress_log = page.evaluate(
                    "(key) => JSON.parse(sessionStorage.getItem(key) || '[]')",
                    imp23b._PROGRESS_LOG_KEY,
                )
                assert progress_log, "progress observer captured no mutations"
                for entry in progress_log:
                    assert entry["role"] == "status" and entry["live"] == "polite", entry
                    assert entry["max"] == 100 and entry["maxAttr"] == "100", entry
                    assert entry["ariaMin"] == "0" and entry["ariaMax"] == "100", entry
                    assert str(entry["ariaNow"]) == str(entry["value"]), entry
                validating = [
                    entry for entry in progress_log if entry["stage"] == "validating"
                ]
                applying = [
                    entry for entry in progress_log if entry["stage"] == "applying"
                ]
                waiting = [
                    entry for entry in progress_log if entry["stage"] == "waiting"
                ]
                completed = [
                    entry for entry in progress_log if entry["stage"] == "completed"
                ]
                assert validating and validating[0]["value"] == 15, validating
                assert "Validando paquete y creando respaldo preventivo" in validating[0]["label"]
                assert applying and applying[0]["value"] == 40, applying
                assert "reiniciando DocLenz" in applying[0]["label"]
                waiting_values = [entry["value"] for entry in waiting]
                assert waiting and min(waiting_values) >= 45 and max(waiting_values) <= 90
                assert waiting_values == sorted(waiting_values), waiting_values
                assert any(
                    "Esperando reconexión del servidor" in entry["label"]
                    and f"({entry['value']} %)" in entry["label"]
                    for entry in waiting
                ), waiting
                assert completed and completed[-1]["value"] == 100, completed
                assert completed[-1]["label"] == "Actualización completada (100 %)."
                assert completed[-1]["applied"] is True
                assert completed[-1]["applyDisabled"] is True
                idx15 = progress_log.index(validating[0])
                idx40 = progress_log.index(applying[0])
                idx_wait = progress_log.index(waiting[0])
                idx100 = progress_log.index(completed[-1])
                assert idx15 < idx40 < idx_wait < idx100

                # Nueva UI servida tras la recarga automática (sin F5 manual).
                page.locator(".sidebar").get_by_role("link", name="Búsqueda", exact=True).click()
                page.wait_for_url(origin + "/search", timeout=30_000)
                page.wait_for_selector(".search-form", timeout=30_000)
                assert page.locator("#search-field").is_visible()
                assert page.locator("#search-exact").is_visible()
                assert page.locator("#search-phrase").count() == 0
                assert page.locator("#search-mode").count() == 0
                assert "Frase exacta" not in page.locator(".view").inner_text()
                assert "Modo" not in page.locator(".view").inner_text()
                assert page.locator('[data-testid="search-clear-filters"]').is_visible()
                assert page.locator('[data-testid="search-clear-filters"]').is_disabled() is True
                assert events["page_errors"] == [], events["page_errors"]
                assert events["server_errors"] == [], events["server_errors"]
            finally:
                context.close()
                browser.close()

        # --- Verificaciones de disco, datos, respaldos y RBAC/teardown ----
        assert not worker_marker.exists(), "el centinela del worker instalado se ejecutó"
        assert installed_worker.read_bytes() == expected_worker
        tools_dist_files = sorted(
            path.relative_to(app_root / "tools" / "dist").as_posix()
            for path in (app_root / "tools" / "dist").rglob("*")
            if path.is_file()
        )
        assert len(tools_dist_files) == 5, tools_dist_files
        for relative, content in expected_tools_dist.items():
            target = app_root / Path(*relative.split("/"))
            assert target.is_file(), relative
            assert target.read_bytes() == content, relative
        for excluded_name in imp23b._EXCLUDED_DIST_BASENAMES:
            assert not (app_root / "tools" / "dist" / excluded_name).exists(), excluded_name
        assert (app_root / "VERSION").read_text(encoding="utf-8") == "1.0.7\n"
        staging = app_root / ".update-staging"
        assert not staging.exists() or list(staging.iterdir()) == []
        assert list(app_root.rglob("update-error.log")) == []
        assert json.loads(
            (app_root / ".update-status.json").read_text(encoding="utf-8")
        ) == {"status": "applied"}

        assert env_file.read_bytes() == env_before
        assert sentinel.read_bytes() == sentinel_before
        assert seed_doc.read_bytes() == seed_before
        assert (
            backups / "doclenz-backup-20260101-01.zip"
        ).read_bytes() == preexisting_backup_before
        backups_after = sorted(backups.glob("doclenz-backup-*.zip"))
        new_backups = [
            path for path in backups_after if path.name != "doclenz-backup-20260101-01.zip"
        ]
        assert len(new_backups) == 1, [path.name for path in backups_after]
        preventive = new_backups[0]
        assert re.fullmatch(r"doclenz-backup-\d{8}-\d{2,}\.zip", preventive.name)
        assert preventive.is_file() and preventive.stat().st_size > 512
        with zipfile.ZipFile(preventive) as backup_archive:
            assert backup_archive.testzip() is None
            assert "metadata.json" in backup_archive.namelist()

        status_after = expect(
            admin.request("GET", "/api/v1/settings/update/status"), 200
        ).json()
        assert status_after == {
            "current_version": "1.0.7",
            "update_supported": True,
            "last_update_status": "applied",
        }, status_after
        assert expect(admin.request("GET", "/api/v1/users"), 200).json() == users_before
        assert expect(admin.request("GET", "/api/v1/documents"), 200).json() == (
            documents_before
        )
        assert expect(
            admin.request("GET", "/api/v1/documents/doc-imp23b-seed"), 200
        ).json() == seed_detail_before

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
        assert documents_rows == [("doc-imp23b-seed",)], documents_rows
        assert receipts_rows == [("receipt-imp23b-seed",)], receipts_rows

        stop = imp23b._stop_via_bat(root, workdir, child_env)
        assert stop["returncode"] == 0, stop
        assert "DocLenz detenido" in stop["stdout"], stop
        imp23b._wait_port_closed(port)
        assert imp23b._netstat_listening_pids(port) == set()
        assert imp23b._related_process_pids(workdir, port) == set()
        assert installer_source.stat().st_size == imp23b._FINAL_INSTALLER_BYTES
        assert _sha256_bytes(installer_source.read_bytes()) == (
            imp23b._FINAL_INSTALLER_SHA256
        )
        assert update_source.stat().st_size == imp23b._FINAL_UPDATE_BYTES
        assert _sha256_bytes(update_source.read_bytes()) == imp23b._FINAL_UPDATE_SHA256
    finally:
        if root is not None:
            launch_env = imp23b._child_env(root["env_values"])
            try:
                imp23b._stop_via_bat(root, workdir, launch_env)
            except Exception:
                pass
        imp23b._cleanup_workdir(workdir, port)


def installer_payload(installer: Path) -> bytes:
    """Extrae el payload embebido verificando las 4 entradas del instalador."""

    with zipfile.ZipFile(installer) as archive:
        names = set(archive.namelist())
        assert names == {
            "Instalar-DocLenz.bat",
            "scripts/install-doclenz.ps1",
            "README-INSTALACION.txt",
            "doclenz-update-v1.0.7.zip",
        }, sorted(names)
        return archive.read("doclenz-update-v1.0.7.zip")
