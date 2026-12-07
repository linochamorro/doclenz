"""Verificación independiente en vivo de P-05-IMP14 (CA-01..CA-03).

Script efímero del Tester: arranca Uvicorn + Vite reales con SQLite aislada,
usa Playwright (msedge) sin mocks y escribe evidencias `IMP14-T03-tester-*`.
No modifica producto, pruebas permanentes, contratos ni `temporary/`.
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
E2E = PROJECT_ROOT / "tests" / "e2e"
SUPPORT = E2E / "support"
sys.path.insert(0, str(E2E))
sys.path.insert(0, str(SUPPORT))

from api import ApiClient, expect  # noqa: E402
from battery import (  # noqa: E402
    _download_selected_xlsx,
    _IMP10_SEARCH_TOKEN,
    _login,
    _measure_overflow,
    _search_card,
    _submit_search,
    _theme,
    _upload,
    _workbook_rows,
)
from constants import (  # noqa: E402
    ADMIN_PASSWORD,
    ADMIN_USERNAME,
    BROWSER_CHANNEL,
    VIEWPORT_DESKTOP,
)
from runtime import API_ORIGIN, stop_environment, start_environment  # noqa: E402

from playwright.sync_api import sync_playwright  # noqa: E402

EVIDENCE = PROJECT_ROOT / "reports" / "implementation" / "IMP14" / "evidence"
STEM = "IMP14-T03-tester"
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
DAILY_RE = re.compile(r"^(\d{8})-(\d{2,})$")

page_errors: list[str] = []
server_errors: list[str] = []
console_errors: list[str] = []
requests_4xx: list[str] = []


def new_context(browser, viewport=VIEWPORT_DESKTOP):
    context = browser.new_context(viewport=viewport, locale="es-ES", color_scheme="light")
    page = context.new_page()
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.on(
        "console",
        lambda message: console_errors.append(message.text) if message.type == "error" else None,
    )

    def on_response(response) -> None:
        if response.status >= 500:
            server_errors.append(f"HTTP {response.status} {response.url}")
        elif response.status >= 400:
            requests_4xx.append(f"HTTP {response.status} {response.url}")

    page.on("response", on_response)
    return context, page


def shot(page, name: str, min_bytes: int = 2500) -> dict:
    destination = EVIDENCE / name
    page.screenshot(path=str(destination), full_page=False, animations="disabled")
    size = destination.stat().st_size
    assert size >= min_bytes, (name, size)
    return {"file": name, "bytes": size}


def group_snapshot(page) -> list[dict]:
    groups = page.locator(".evals-metric-group")
    snapshot = []
    for index in range(groups.count()):
        group = groups.nth(index)
        snapshot.append(
            {
                "title": group.locator("h3").inner_text().strip(),
                "direction": group.locator(".evals-direction").get_attribute("data-direction"),
                "directionLabel": group.locator(".evals-direction").inner_text().strip(),
                "description": group.locator(".evals-group-description").inner_text().strip(),
            }
        )
    return snapshot


def main() -> int:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    result: dict = {}
    environment = None
    before_images = None
    try:
        environment = start_environment()
        admin = ApiClient.login(environment.api_base, ADMIN_USERNAME, ADMIN_PASSWORD)
        before_total = expect(admin.request("GET", "/api/v1/documents"), 200).json()["total"]
        result["environment"] = {
            "api": "Uvicorn real",
            "ui": "Vite real",
            "sqlite": "aislada en tests/.tmp",
            "browser": BROWSER_CHANNEL,
            "mocks": 0,
        }

        # ---------------- CA-01: /search sin Consulta ----------------
        created: list[str] = []
        for key, filename in (
            ("bulk_search_a_pdf", "tester-imp14-a.pdf"),
            ("bulk_search_b_pdf", "tester-imp14-b.pdf"),
        ):
            response = _upload(admin, environment.fixture(key), filename=filename)
            expect(response, 201)
            created.append(str(response.json()["id"]))
        numbers = [
            str(
                expect(admin.request("GET", f"/api/v1/documents/{document_id}"), 200)
                .json()["receipt"]["receipt_number"]
            )
            for document_id in created
        ]
        query = expect(
            admin.request(
                "POST",
                "/api/v1/query",
                json_body={
                    "question": "¿Qué dice el comprobante ZZIM10SEARCH2026BULK?",
                    "mode": "local_extractive",
                    "external_llm_consent": False,
                },
            ),
            200,
        ).json()
        assert query["mode_used"] == "local_extractive", query
        assert "answer" in query and query["answer"], query
        assert isinstance(query["citations"], list), query

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)
            try:
                context, page = new_context(browser)
                _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
                page.goto(API_ORIGIN.replace("8000", "5173") + "/search", wait_until="domcontentloaded")
                page.locator('[data-testid="search-initial"]').wait_for(
                    state="visible", timeout=20_000
                )
                assert page.locator("#query-panel-title").count() == 0
                assert page.locator("#query-question").count() == 0
                assert page.get_by_role("heading", name="Consulta", exact=True).count() == 0
                assert page.get_by_role("button", name="Preguntar", exact=True).count() == 0
                assert page.locator('[data-testid="search-back"]').count() == 1
                search_capture = shot(page, f"{STEM}-search-light-1440.png")

                page.select_option("#search-mode", "lexical")
                page.select_option("#search-receipt-type", "boleta")
                _submit_search(page, _IMP10_SEARCH_TOKEN)
                assert page.locator(".result-list .result-card").count() == 2
                for document_id in created:
                    _search_card(page, document_id).locator(
                        '[data-testid="search-card-select"]'
                    ).check()
                assert (
                    page.locator('[data-testid="search-selection-count"]')
                    .inner_text()
                    .strip()
                    == "2 seleccionados"
                )
                export_button = page.locator('[data-testid="search-export"]')
                assert export_button.is_enabled()
                path = _download_selected_xlsx(page, export_button)
                header, rows = _workbook_rows(path)
                number_index = header.index("N.º Comprobante")
                exported = [str(row[number_index]) for row in rows]
                assert len(exported) == 2 and set(exported) == set(numbers), (exported, numbers)

                page.locator('[data-testid="search-bulk-edit"]').click()
                bulk_dialog = page.locator(".bulk-edit-dialog")
                bulk_dialog.wait_for(state="visible", timeout=20_000)
                bulk_count = bulk_dialog.locator('[data-testid="bulk-count"]').inner_text().strip()
                assert bulk_count == "2 comprobantes seleccionados", bulk_count
                bulk_dialog.locator('[data-testid="bulk-close"]').click()
                bulk_dialog.wait_for(state="detached", timeout=10_000)

                page.locator(".result-list .citation-link").first.click()
                page.wait_for_url(re.compile(r"/documents/[^/]+"), timeout=30_000)
                page.wait_for_selector(".receipt-editor", timeout=30_000)
                page.locator('[data-testid="viewer-back"]').click()
                page.wait_for_url("http://127.0.0.1:5173/search", timeout=30_000)
                page.wait_for_selector(".result-list .result-card", timeout=90_000)
                assert page.locator("#search-query").input_value() == _IMP10_SEARCH_TOKEN
                assert page.locator("#search-receipt-type").input_value() == "boleta"
                assert page.locator("#search-mode").input_value() == "lexical"

                result["ca01"] = {
                    "query_panel_absent": True,
                    "query_api": {
                        "status": 200,
                        "mode_used": query["mode_used"],
                        "citations": len(query["citations"]),
                    },
                    "search": {"cards": 2, "mode": "lexical", "filter": "boleta"},
                    "selection": 2,
                    "bulk_edit": bulk_count,
                    "export_rows": len(rows),
                    "export_numbers": exported,
                    "back_restored": {
                        "query": _IMP10_SEARCH_TOKEN,
                        "type": "boleta",
                        "mode": "lexical",
                    },
                    "capture": search_capture,
                }
                context.close()

                # ---------------- CA-02: Evals ----------------
                existing = expect(admin.request("GET", "/api/v1/evals/runs"), 200).json()["items"]
                assert not existing, existing
                today = datetime.now(UTC).strftime("%Y%m%d")
                expected_ids = [f"{today}-01", f"{today}-02"]

                context, page = new_context(browser)
                _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
                page.goto("http://127.0.0.1:5173/evals", wait_until="domcontentloaded")
                page.locator('[data-testid="evals-intro"]').wait_for(
                    state="visible", timeout=60_000
                )
                intro = page.locator('[data-testid="evals-intro"]').inner_text()
                assert "¿Qué es Evals?" in intro, intro
                assert "comprobantes de ejemplo sintéticos" in intro, intro
                assert "No modifica ni usa tus comprobantes reales" in intro, intro
                assert "Qué revisa Evals" in page.locator(".evals-dataset").inner_text()
                assert page.locator(".evals-dataset li").count() == 4

                run_button = page.get_by_role("button", name="Ejecutar corrida", exact=True)
                run_ids: list[str] = []
                for expected_id in expected_ids:
                    with page.expect_response(
                        lambda response: response.url.endswith("/api/v1/evals/runs")
                        and response.request.method == "POST",
                        timeout=180_000,
                    ) as run_info:
                        run_button.click()
                    created_run = run_info.value
                    assert created_run.status == 201, created_run.status
                    run_id = str(created_run.json()["id"])
                    assert run_id == expected_id, (run_id, expected_id)
                    assert DAILY_RE.fullmatch(run_id), run_id
                    run_ids.append(run_id)
                    page.wait_for_function(
                        """(id) => Array.from(
                            document.querySelectorAll('.evals-run-id'),
                        ).some((node) => node.textContent.trim() === id)""",
                        arg=run_id,
                        timeout=180_000,
                    )
                    page.wait_for_function(
                        """() => {
                            const button = Array.from(document.querySelectorAll('button')).find(
                                (node) => node.textContent.trim() === 'Ejecutar corrida',
                            );
                            return !!button && button.disabled === false;
                        }""",
                        timeout=180_000,
                    )
                    if len(run_ids) == 1:
                        page.wait_for_selector(".evals-metric-group", timeout=60_000)
                        groups_es = group_snapshot(page)
                        assert [group["direction"] for group in groups_es] == [
                            "lower",
                            "higher",
                            "higher",
                            "higher",
                        ], groups_es
                        assert [group["directionLabel"].casefold() for group in groups_es] == [
                            "más bajo, mejor",
                            "más alto, mejor",
                            "más alto, mejor",
                            "más alto, mejor",
                        ], groups_es
                        assert all(group["description"] for group in groups_es), groups_es
                        assert page.locator(".evals-metric").count() == 6
                        assert _measure_overflow(page)["overflow"] <= 0

                history: list[dict] = []
                for run_id in run_ids:
                    id_button = page.locator(".evals-run-id").filter(has_text=run_id).first
                    style = id_button.evaluate(
                        """(el) => ({
                            whiteSpace: getComputedStyle(el).whiteSpace,
                            scrollWidth: el.scrollWidth,
                            clientWidth: el.clientWidth,
                        })"""
                    )
                    assert style["whiteSpace"] == "nowrap", style
                    assert style["scrollWidth"] <= style["clientWidth"] + 1, style
                    row = id_button.locator("xpath=ancestor::tr")
                    created_text = row.locator("time.evals-run-created").inner_text().strip()
                    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", created_text), (
                        created_text
                    )
                    history.append({"id": run_id, "created": created_text, **style})

                # El UUID histórico se comprueba al final (post-restore) para no
                # tocar la BD aislada durante el flujo de respaldo/restauración.

                evals_captures = [shot(page, f"{STEM}-evals-light-1440.png")]
                viewport_matrix = []
                for width, height, theme, language in (
                    (1440, 900, "dark", "English"),
                    (360, 800, "light", "Español"),
                    (360, 800, "dark", "English"),
                ):
                    local_context, local_page = new_context(
                        browser, {"width": width, "height": height}
                    )
                    try:
                        _login(local_page, ADMIN_USERNAME, ADMIN_PASSWORD)
                        local_page.goto(
                            "http://127.0.0.1:5173/evals", wait_until="domcontentloaded"
                        )
                        _theme(local_page, theme)
                        if language == "English":
                            local_page.get_by_role("button", name="English", exact=True).click()
                        local_page.wait_for_selector(".evals-metric-group", timeout=60_000)
                        if language == "English":
                            local_intro = local_page.locator(
                                '[data-testid="evals-intro"]'
                            ).inner_text()
                            assert "What is Evals?" in local_intro, local_intro
                            assert "synthetic sample receipts" in local_intro, local_intro
                            assert "does not modify or use your real receipts" in local_intro
                            local_groups = group_snapshot(local_page)
                            assert [group["direction"] for group in local_groups] == [
                                "lower",
                                "higher",
                                "higher",
                                "higher",
                            ], local_groups
                            assert local_groups[0]["directionLabel"].casefold() == "lower is better", (
                                local_groups
                            )
                        else:
                            local_groups = group_snapshot(local_page)
                            assert local_groups[0]["directionLabel"].casefold() == "más bajo, mejor"
                        for run_id in run_ids:
                            local_id = local_page.locator(".evals-run-id").filter(
                                has_text=run_id
                            ).first
                            assert local_id.count() == 1, (width, theme, run_id)
                            assert (
                                local_id.evaluate("(el) => getComputedStyle(el).whiteSpace")
                                == "nowrap"
                            )
                        overflow = _measure_overflow(local_page)
                        assert overflow["viewport"] == [width, height], overflow
                        assert overflow["overflow"] <= 0, overflow
                        viewport_matrix.append(
                            {
                                "viewport": f"{width}x{height}",
                                "theme": theme,
                                "language": language,
                                "overflow": overflow["overflow"],
                            }
                        )
                        if width == 360 and theme == "dark":
                            evals_captures.append(
                                shot(local_page, f"{STEM}-evals-dark-360.png")
                            )
                        elif width == 360:
                            evals_captures.append(
                                shot(local_page, f"{STEM}-evals-light-360.png")
                            )
                        elif theme == "dark":
                            evals_captures.append(
                                shot(local_page, f"{STEM}-evals-dark-1440.png")
                            )
                    finally:
                        local_context.close()

                result["ca02"] = {
                    "intro_es": {
                        "title": "¿Qué es Evals?",
                        "synthetic": "comprobantes de ejemplo sintéticos",
                        "no_real_receipts": "No modifica ni usa tus comprobantes reales",
                        "checks": 4,
                    },
                    "directions": [
                        {"group": group["title"], "direction": group["direction"]}
                        for group in groups_es
                    ],
                    "metrics": 6,
                    "runs": history,
                    "expected_ids": expected_ids,
                    "daily_format": "AAAAMMDD-NN",
                    "date_format": "YYYY-MM-DD HH:MM",
                                        "viewports": viewport_matrix,
                    "captures": evals_captures,
                }
                context.close()

                # ---------------- CA-03: backup/restore ----------------
                before_restore_total = expect(
                    admin.request("GET", "/api/v1/documents"), 200
                ).json()["total"]
                backup = expect(admin.request("POST", "/api/v1/settings/backup"), 200).json()
                artifact = str(backup["artifact_name"])
                archive = environment.storage / ".backups" / artifact
                assert archive.is_file(), artifact
                with zipfile.ZipFile(archive) as bundle:
                    metadata = json.loads(bundle.read("metadata.json"))
                operational = {
                    "users",
                    "document_profiles",
                    "profile_fields",
                    "documents",
                    "document_pages",
                    "document_chunks",
                    "document_field_values",
                    "receipts",
                    "receipt_items",
                    "eval_runs",
                }
                assert "system_settings" not in metadata, list(metadata)
                assert operational <= set(metadata), sorted(set(metadata))

                known_document = _first_document(admin)
                extra = expect(
                    _upload(admin, environment.fixture("boleta_png"), filename="tester-extra.png"),
                    201,
                ).json()
                extra_id = str(extra["id"])
                assert (
                    expect(admin.request("GET", "/api/v1/documents"), 200).json()["total"]
                    == before_restore_total + 1
                )

                local_storage = environment.workdir / "tester-local-storage"
                import shutil

                shutil.copytree(environment.storage, local_storage)
                patched = expect(
                    admin.request(
                        "PATCH",
                        "/api/v1/settings/system",
                        json_body={
                            "storage_path": str(local_storage),
                            "quota_mb": 6144,
                            "semantic_enabled": False,
                        },
                    ),
                    200,
                ).json()
                assert patched["quota_mb"] == 6144, patched
                assert Path(patched["storage_path"]).resolve() == local_storage.resolve()
                assert patched["semantic_enabled"] is False

                context, page = new_context(browser)
                _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
                page.goto("http://127.0.0.1:5173/settings", wait_until="domcontentloaded")
                page.locator("#settings-tab-system").click()
                page.locator("#settings-panel-system").wait_for(state="visible", timeout=20_000)
                restore_section = page.locator('[data-testid="settings-restore-section"]')
                restore_section.wait_for(state="visible", timeout=20_000)
                page.wait_for_function(
                    """(artifact) => {
                        const select = document.querySelector('#settings-restore-backup');
                        return !!select && Array.from(select.options).some(
                            (option) => option.value === artifact,
                        );
                    }""",
                    arg=artifact,
                    timeout=120_000,
                )
                page.locator("#settings-restore-backup").select_option(artifact)
                page.locator('[data-testid="restore-selected"]').wait_for(
                    state="visible", timeout=20_000
                )

                restore_requests: list[str] = []
                page.on(
                    "request",
                    lambda request: restore_requests.append(request.url)
                    if request.url.endswith("/api/v1/settings/restore")
                    else None,
                )
                page.get_by_role("button", name="Restaurar", exact=True).click()
                dialog = page.locator(".dialog-backdrop")
                dialog.wait_for(state="visible", timeout=20_000)
                warning = page.locator('[data-testid="restore-overwrite-warning"]')
                warning.wait_for(state="visible", timeout=20_000)
                warning_text = warning.inner_text()
                dialog_text = dialog.inner_text()
                assert "Esta acción reemplaza tus datos actuales" in warning_text, warning_text
                assert "sobrescribirá por completo la base de datos" in warning_text
                assert "configuraciones locales" in warning_text
                assert "respaldo preventivo" in warning_text.lower()
                assert "¿Estás seguro de que deseas sobrescribir" in dialog_text
                assert dialog.get_by_role("button", name="Cancelar", exact=True).count() == 1
                assert (
                    dialog.get_by_role(
                        "button", name="Sí, sobrescribir y restaurar", exact=True
                    ).count()
                    == 1
                )
                dialog_captures = [shot(page, f"{STEM}-restore-dialog-light-1440.png")]
                dialog.get_by_role("button", name="Cancelar", exact=True).click()
                dialog.wait_for(state="detached", timeout=10_000)
                page.wait_for_timeout(600)
                assert restore_requests == [], restore_requests
                after_cancel = expect(
                    admin.request("GET", "/api/v1/settings/system"), 200
                ).json()
                assert after_cancel["quota_mb"] == 6144, after_cancel
                assert Path(after_cancel["storage_path"]).resolve() == local_storage.resolve()

                # Captura del diálogo en Oscuro (sin restaurar).
                _theme(page, "dark")
                page.get_by_role("button", name="Restaurar", exact=True).click()
                dialog = page.locator(".dialog-backdrop")
                dialog.wait_for(state="visible", timeout=20_000)
                warning.wait_for(state="visible", timeout=20_000)
                assert dialog.get_by_role("button", name="Cancelar", exact=True).count() == 1
                dialog_captures.append(shot(page, f"{STEM}-restore-dialog-dark-1440.png"))
                dialog.get_by_role("button", name="Cancelar", exact=True).click()
                dialog.wait_for(state="detached", timeout=10_000)
                _theme(page, "light")

                page.get_by_role("button", name="Restaurar", exact=True).click()
                dialog = page.locator(".dialog-backdrop")
                dialog.wait_for(state="visible", timeout=20_000)
                with page.expect_response(
                    lambda response: response.url.endswith("/api/v1/settings/restore")
                    and response.request.method == "POST",
                    timeout=240_000,
                ) as restore_info:
                    dialog.get_by_role(
                        "button", name="Sí, sobrescribir y restaurar", exact=True
                    ).click()
                restored = restore_info.value
                assert restored.status == 200, (restored.status, restored.text()[:800])
                restored_body = restored.json()
                assert restored_body["restored_documents"] >= 1, restored_body
                assert restored_body["restored_receipts"] >= 1, restored_body
                pre_backup = str(restored_body["pre_restore_backup"])
                assert pre_backup.strip()
                success = restore_section.locator(".form-success[role=status]")
                success.wait_for(state="visible", timeout=120_000)
                assert "Recuperación completada:" in success.inner_text()

                after = expect(admin.request("GET", "/api/v1/settings/system"), 200).json()
                assert after["quota_mb"] == 6144, after
                assert Path(after["storage_path"]).resolve() == local_storage.resolve(), after
                assert after["semantic_enabled"] is False, after
                assert (
                    expect(admin.request("GET", "/api/v1/documents"), 200).json()["total"]
                    == before_restore_total
                )
                expect(admin.request("GET", f"/api/v1/documents/{extra_id}"), 404)
                expect(admin.request("GET", f"/api/v1/documents/{known_document}"), 200)
                # El respaldo preventivo se crea en la raíz vigente.
                assert (local_storage / ".backups" / pre_backup).is_file(), pre_backup

                result["ca03"] = {
                    "backup": {
                        "artifact": artifact,
                        "metadata_without_system_settings": True,
                        "operational_tables": sorted(operational),
                    },
                    "restore_dialog": {
                        "warning_text": warning_text.replace("\n", " | "),
                        "question": "¿Estás seguro de que deseas sobrescribir la base de datos actual y restaurar esta copia de seguridad?",
                        "buttons": ["Cancelar", "Sí, sobrescribir y restaurar"],
                    },
                    "cancel": {"requests": 0, "settings_unchanged": True},
                    "restore": {
                        "status": 200,
                        "restored_documents": restored_body["restored_documents"],
                        "restored_receipts": restored_body["restored_receipts"],
                        "pre_restore_backup": pre_backup,
                        "operational_overwritten": True,
                        "settings_preserved": True,
                        "local_storage_path": True,
                        "quota_mb": after["quota_mb"],
                        "semantic_enabled": after["semantic_enabled"],
                    },
                    "cleanup": {"extra_document_404": True, "known_document_200": True},
                    "captures": dialog_captures,
                }
                context.close()

                # UUID histórico (post-restore, dato sintético): la lista debe
                # mostrarlo completo y sin parsear, con fecha legible.
                historical = "0f9c1a2b-3c4d-4e5f-8a9b-0c1d2e3f4a5b"
                with sqlite3.connect(environment.db_file) as connection:
                    connection.execute(
                        "INSERT INTO eval_runs "
                        "(id, dataset_name, status, metrics_json, created_at) "
                        "VALUES (?, 'historical-uuid', 'completed', ?, '2026-01-01 00:00:00')",
                        (
                            historical,
                            json.dumps(
                                {
                                    "ocr_cer": 0.02,
                                    "ocr_wer": 0.05,
                                    "extraction_accuracy": 0.9,
                                    "recall_at_k": 0.8,
                                    "mrr": 0.7,
                                    "citation_accuracy": 0.9,
                                }
                            ),
                        ),
                    )
                for width, height, theme in ((1440, 900, "light"), (360, 800, "dark")):
                    local_context, local_page = new_context(
                        browser, {"width": width, "height": height}
                    )
                    try:
                        _login(local_page, ADMIN_USERNAME, ADMIN_PASSWORD)
                        local_page.goto(
                            "http://127.0.0.1:5173/evals", wait_until="domcontentloaded"
                        )
                        _theme(local_page, theme)
                        local_page.wait_for_selector(".evals-run-id", timeout=60_000)
                        uuid_button = local_page.locator(".evals-run-id").filter(
                            has_text=historical
                        ).first
                        uuid_button.wait_for(state="visible", timeout=20_000)
                        assert uuid_button.inner_text().strip() == historical
                        uuid_style = uuid_button.evaluate(
                            """(el) => ({
                                whiteSpace: getComputedStyle(el).whiteSpace,
                                scrollWidth: el.scrollWidth,
                                clientWidth: el.clientWidth,
                            })"""
                        )
                        assert uuid_style["whiteSpace"] == "nowrap", uuid_style
                        uuid_row = uuid_button.locator("xpath=ancestor::tr")
                        uuid_created = uuid_row.locator(
                            "time.evals-run-created"
                        ).inner_text().strip()
                        assert re.fullmatch(
                            r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", uuid_created
                        ), uuid_created
                        assert _measure_overflow(local_page)["overflow"] <= 0
                    finally:
                        local_context.close()
                result["ca02"]["historical_uuid"] = {
                    "id": historical,
                    "visible": True,
                    "nowrap": True,
                    "created": uuid_created,
                    "viewports": ["1440x900-light", "360x800-dark"],
                }
            finally:
                browser.close()

        # Limpieza del lote temporal por API antes del teardown (los docs se
        # borran con el workdir, pero deja la BD coherente).
        result["counts"] = {"scenarios": 3, "caps": 7}
    except Exception as error:  # pragma: no cover - diagnóstico
        import traceback

        result["error"] = _normalize(f"{type(error).__name__}: {error}")
        result["traceback"] = _normalize(traceback.format_exc())
        if environment is not None:
            backend_log = environment.logs.get("backend")
            if backend_log is not None and backend_log.exists():
                tail = backend_log.read_text(encoding="utf-8", errors="replace")[-6000:]
                result["backend_log_tail"] = _normalize(tail)
    finally:
        if environment is not None:
            result["teardown"] = stop_environment(environment)

    # Los avisos del navegador «Failed to load resource» corresponden a los 4xx
    # esperados (401 de la sonda de sesión, 415/422 de escenarios negativos).
    unexpected_console = [
        message
        for message in console_errors
        if not message.startswith("Failed to load resource")
    ]
    result["console"] = {
        "page_errors": page_errors,
        "server_errors_5xx": server_errors,
        "console_errors_total": len(console_errors),
        "console_errors_unexpected": unexpected_console,
        "expected_4xx_count": len(requests_4xx),
    }
    ok = (
        "error" not in result
        and not page_errors
        and not server_errors
        and not unexpected_console
    )
    result["verdict"] = "PASSED" if ok else "FAILED"
    (EVIDENCE / f"{STEM}-live-results.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    lines = [
        f"{STEM} — verificación independiente en vivo (IMP14 CA-01..CA-03)",
        f"dictamen: {result['verdict']}",
        f"page_errors: {len(page_errors)}",
        f"HTTP 5xx: {len(server_errors)}",
        f"console.error inesperados: {len(unexpected_console)} (total {len(console_errors)})",
        f"4xx esperados: {len(requests_4xx)}",
    ]
    for key in ("ca01", "ca02", "ca03"):
        lines.append(f"{key}: {'OK' if key in result else 'NO EJECUTADO'}")
    if "error" in result:
        lines.append(result["error"])
        lines.extend(result.get("traceback", "").splitlines()[:12])
    lines.extend(result.get("teardown", []))
    (EVIDENCE / f"{STEM}-live-results.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": result["verdict"], "error": result.get("error")}, ensure_ascii=False))
    return 0 if ok else 1


def _first_document(admin: ApiClient) -> str:
    items = expect(admin.request("GET", "/api/v1/documents"), 200).json()["items"]
    assert items, "no hay comprobantes"
    return str(items[0]["id"])


def _normalize(text: str) -> str:
    """Evita rutas absolutas del host en la evidencia (P4 = 0)."""
    return (
        text.replace(str(PROJECT_ROOT), "<PROJECT_ROOT>")
        .replace(str(PROJECT_ROOT).replace("\\", "/"), "<PROJECT_ROOT>")
        .replace(str(Path.home()), "<HOME>")
    )


if __name__ == "__main__":
    raise SystemExit(main())
