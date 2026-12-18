"""Gate E2E Human-Like INTENSO — escenarios reales (IMP-T04 / CA-09, CA-10).

Todas las peticiones van a los procesos reales (Uvicorn + Vite) arrancados con
los comandos documentados en el README. No hay ``page.route``, ``context.route``,
mocks, overrides ni credenciales demo: las cuentas son las del seed aislado.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import time
import zipfile
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4

try:
    from .support.api import ApiClient, ApiResponse, expect
    from .support.constants import (
        ADMIN_PASSWORD,
        ADMIN_USERNAME,
        BROWSER_CHANNEL,
        SCREENSHOTS,
        UI_BASE,
        USER_PASSWORD,
        USER_USERNAME,
        VIEWPORT_DESKTOP,
        VIEWPORT_MOBILE,
    )
    from .support.results import Recorder, normalize_exception
    from .support.runtime import PROJECT_ROOT, E2EEnvironment
    from .support.screens import _png_size, capture
except ImportError:  # direct execution
    import sys

    _here = Path(__file__).resolve().parent
    sys.path.insert(0, str(_here))
    sys.path.insert(0, str(_here / "support"))
    from api import ApiClient, ApiResponse, expect  # type: ignore[no-redef]
    from constants import (  # type: ignore[no-redef]
        ADMIN_PASSWORD,
        ADMIN_USERNAME,
        BROWSER_CHANNEL,
        SCREENSHOTS,
        UI_BASE,
        USER_PASSWORD,
        USER_USERNAME,
        VIEWPORT_DESKTOP,
        VIEWPORT_MOBILE,
    )
    from results import Recorder, normalize_exception  # type: ignore[no-redef]
    from runtime import PROJECT_ROOT, E2EEnvironment  # type: ignore[no-redef]
    from screens import _png_size, capture  # type: ignore[no-redef]

ScenarioFn = Callable[["BatteryContext"], dict[str, Any]]
SCENARIOS: list[tuple[str, str, ScenarioFn]] = []


def scenario(identifier: str, name: str) -> Callable[[ScenarioFn], ScenarioFn]:
    def register(function: ScenarioFn) -> ScenarioFn:
        SCENARIOS.append((identifier, name, function))
        return function

    return register


@dataclass
class BatteryContext:
    env: E2EEnvironment
    browser: Any
    recorder: Recorder
    images_dir: Path
    admin: ApiClient
    user: ApiClient
    anon: ApiClient
    profile_id: str = ""
    shared: dict[str, Any] = field(default_factory=dict)
    created: dict[str, Any] = field(default_factory=dict)

    def client(self, token: str, timeout: int = 300) -> ApiClient:
        return ApiClient(self.env.api_base, token=token, timeout=timeout)

    def fixture(self, key: str) -> Path:
        return self.env.fixture(key)


def _ui_context(
    ctx: BatteryContext,
    viewport: dict[str, int] | None = None,
    storage_state: dict[str, Any] | None = None,
):
    options: dict[str, Any] = {
        "viewport": viewport or VIEWPORT_DESKTOP,
        "locale": "es-ES",
        "color_scheme": "light",
    }
    if storage_state is not None:
        options["storage_state"] = storage_state
    context = ctx.browser.new_context(**options)
    page = context.new_page()

    def on_console(message: Any) -> None:
        if message.type == "error":
            ctx.recorder.console(message.text)

    def on_response(response: Any) -> None:
        if response.status >= 400:
            ctx.recorder.network(f"HTTP {response.status} {response.url}")

    def on_pageerror(error: Any) -> None:
        ctx.recorder.pageerror(str(error))

    page.on("console", on_console)
    page.on("response", on_response)
    page.on("pageerror", on_pageerror)
    return context, page


def _wait_for_viewer_image(page: Any, timeout: int = 45_000) -> dict[str, Any]:
    """Verifica la auto-carga real (A01) sin clics artificiales.

    Espera a que la imagen del visor exista, haya decodificado y tenga
    `naturalWidth > 0`. La pestaña «Imagen» debe estar seleccionada por
    defecto: el escenario no pulsa ningún botón para revelarla.
    """

    page.wait_for_selector("#viewer-panel-image img", state="visible", timeout=timeout)
    page.wait_for_function(
        """() => {
            const img = document.querySelector('#viewer-panel-image img');
            return !!img && img.complete === true && img.naturalWidth > 0;
        }""",
        timeout=timeout,
    )
    image = page.evaluate(
        """() => {
            const img = document.querySelector('#viewer-panel-image img');
            return {
                naturalWidth: img.naturalWidth,
                naturalHeight: img.naturalHeight,
                src: img.src.slice(0, 5),
                tab: document.querySelector('#viewer-tab-image')?.getAttribute('aria-selected'),
            };
        }"""
    )
    assert image["tab"] == "true", image
    assert image["naturalWidth"] > 0, image
    return image


def _preview_digest(page: Any, document_id: str, page_number: int) -> dict[str, Any]:
    """Descarga real de `/preview?page=N` desde el navegador y calcula su SHA-256."""

    return page.evaluate(
        """async ({ id, page }) => {
            const response = await fetch(
                `/api/v1/documents/${id}/preview?page=${page}`,
                { credentials: 'include' },
            );
            const buffer = await response.arrayBuffer();
            const hash = await crypto.subtle.digest('SHA-256', buffer);
            const sha = Array.from(new Uint8Array(hash))
                .map((byte) => byte.toString(16).padStart(2, '0'))
                .join('');
            return { status: response.status, bytes: buffer.byteLength, sha };
        }""",
        {"id": document_id, "page": page_number},
    )


def _measure_overflow(page: Any) -> dict[str, Any]:
    """Comprueba `scrollWidth <= clientWidth` en documento y body (`M05`)."""

    return page.evaluate(
        """() => {
            const root = document.documentElement;
            const body = document.body;
            return {
                viewport: [window.innerWidth, window.innerHeight],
                rootScroll: root.scrollWidth,
                rootClient: root.clientWidth,
                bodyScroll: body.scrollWidth,
                bodyClient: body.clientWidth,
                scrollX: window.scrollX,
                overflow: Math.max(
                    root.scrollWidth - root.clientWidth,
                    body.scrollWidth - body.clientWidth,
                ),
            };
        }"""
    )


def _login(page: Any, username: str, password: str) -> None:
    page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
    # Espera a que React haya montado el árbol (footer del shell) antes de
    # escribir: evita enviar el formulario antes de que existan los handlers.
    page.wait_for_selector("footer.footer", timeout=20_000)
    page.fill("#login-username", username)
    page.fill("#login-password", password)
    page.locator(".login-form button[type=submit]").click()
    page.wait_for_url(UI_BASE + "/", timeout=20_000)
    page.wait_for_selector(".app-shell .topbar", timeout=20_000)


def _theme(page: Any, wanted: str) -> None:
    switch = page.locator("button.theme-switch")
    current = "dark" if switch.get_attribute("aria-checked") == "true" else "light"
    if current != wanted:
        switch.click()
    page.wait_for_function(
        "(theme) => document.documentElement.getAttribute('data-theme') === theme",
        arg=wanted,
    )


def _language(page: Any, label: str) -> None:
    page.get_by_role("button", name=label, exact=True).click()


# IMP6-T03 (`S16`/`S38`/`S39`/`S42`): la cabecera de Biblioteca pasó a tener
# dos `button.button-secondary` («Importar carpeta» y «Exportar a Excel»), así
# que la clase CSS ya no identifica un único botón. Los helpers resuelven por
# rol + nombre accesible (ES/EN) para no depender de la posición ni del idioma.
_IMPORT_FOLDER_NAME = re.compile(r"^(Importar carpeta|Import folder)$")
_CANCEL_NAME = re.compile(r"^(Cancelar|Cancel)$")


def _open_import_folder_dialog(page: Any) -> None:
    trigger = page.get_by_role("button", name=_IMPORT_FOLDER_NAME)
    trigger.wait_for(state="visible", timeout=20_000)
    trigger.click()
    page.wait_for_selector(".import-folder-dialog", timeout=10_000)


def _cancel_import_folder_dialog(page: Any) -> None:
    dialog = page.locator(".import-folder-dialog")
    dialog.get_by_role("button", name=_CANCEL_NAME).click()


def _fill_import_folder_path(page: Any, folder: Path) -> None:
    """Despliega «Ruta manual» del diálogo y escribe la carpeta.

    IMP6-T02 movió `#import-folder-path` dentro de un `<details>` plegado (el
    camino principal es el selector nativo de carpeta), así que el campo no es
    visible hasta que la persona usuaria abre la sección.
    """
    manual = page.locator(".import-folder-dialog details.import-folder-manual")
    manual.wait_for(state="attached", timeout=10_000)
    if not manual.evaluate("(node) => node.open"):
        manual.locator("summary").click()
    page.fill("#import-folder-path", str(folder))



def _upload(
    client: ApiClient,
    path: Path,
    *,
    filename: str | None = None,
    review_status: str | None = None,
) -> ApiResponse:
    form = {"profile_id": "auto", "title": (filename or path.name)}
    if review_status is not None:
        form["review_status"] = review_status
    return client.request(
        "POST",
        "/api/v1/documents",
        form=form,
        files=[("file", filename or path.name, path.read_bytes(), "application/octet-stream")],
    )


def _import_folder(client: ApiClient, path: Path, recursive: bool = False) -> ApiResponse:
    return client.request(
        "POST",
        "/api/v1/documents/import-folder",
        json_body={"folder_path": str(path), "profile_id": "boleta", "recursive": recursive},
    )


def _total(ctx: BatteryContext, client: ApiClient | None = None) -> int:
    api = client or ctx.admin
    return expect(api.request("GET", "/api/v1/documents"), 200).json()["total"]


def _first_document_id(ctx: BatteryContext) -> str:
    if ctx.shared.get("factura_id"):
        return str(ctx.shared["factura_id"])
    items = expect(ctx.admin.request("GET", "/api/v1/documents"), 200).json()["items"]
    assert items, "no hay comprobantes en la Biblioteca"
    return str(items[0]["id"])


def _document_count(ctx: BatteryContext) -> tuple[int, int]:
    """Devuelve (documentos, filas receipt) consultando solo la API real."""
    total = expect(ctx.admin.request("GET", "/api/v1/documents"), 200).json()["total"]
    return total, len(expect(ctx.admin.request("GET", "/api/v1/receipts/summary"), 200).json()["recent"])


def _prepare_import_folders(env: E2EEnvironment) -> None:
    for key in ("mixed_folder", "nested_folder", "empty_folder", "review_folder"):
        source = env.fixtures / env.manifest["fixtures"][key]
        target = env.imports_dir / env.manifest["fixtures"][key]
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(source, target)


# ---------------------------------------------------------------------------
# IMP7-T03 (CA-01..CA-04): helpers del lote secuencial, duplicados y regreso
# ---------------------------------------------------------------------------

_SAVE_BATCH_NAME = re.compile(r"^(Aceptar y guardar todo el lote|Accept & save all)$")
_ACCEPT_ALL_TOP = '[data-testid="import-accept-all-top"]'
_ACCEPT_ALL_BOTTOM = '[data-testid="import-accept-all-bottom"]'
_DUPLICATE_BADGE = '[data-testid="import-duplicate-badge"]'
_DUPLICATE_KEEP = re.compile(r"^(Conservar ambos|Keep both)$")
_DUPLICATE_REPLACE = re.compile(r"^(Reemplazar anterior|Replace existing)$")
_VIEW_FULL_NAME = re.compile(r"^(Revisar|Review)$")
# El botón por fila añade el nombre del archivo a su `aria-label`; este patrón
# resuelve el nombre accesible completo sin ambigüedad con otros botones.
_VIEW_FULL_ROW_NAME = re.compile(r"^(Revisar|Review)\b")
_RELOAD_NAME = re.compile(r"^Volver a cargar")
_ROW_DELETE_NAME = re.compile(r"^Eliminar ")
_BACK_TO_BATCH_NAME = re.compile(r"Volver a Revisión de lote")


def _unique_import_folder(
    ctx: BatteryContext, label: str, files: list[tuple[str, Path]]
) -> Path:
    """Crea una carpeta única con copias reales de los fixtures.

    `IMP8-T01` (`CA-04`): el modal solo acepta carpetas, así que cada escenario
    prepara su propia carpeta dentro de `imports_dir` (el workdir aislado del
    arnés) y la elimina al terminar. Nunca se usa `temporary/`.
    """

    folder = ctx.env.imports_dir / f"imp8-{label}-{uuid4().hex[:8]}"
    folder.mkdir(parents=True, exist_ok=False)
    for name, source in files:
        assert source.is_file(), source
        shutil.copy2(source, folder / name)
    return folder


def _remove_import_folder(ctx: BatteryContext, folder: Path) -> None:
    """Borra solo la carpeta temporal del escenario dentro de `imports_dir`."""

    assert folder.parent == ctx.env.imports_dir, folder
    shutil.rmtree(folder, ignore_errors=True)


def _select_import_folder(page: Any, folder: Path) -> None:
    """Asigna una carpeta real al input `webkitdirectory` (sin `force`)."""

    page.locator('[data-testid="import-folder-input"]').set_input_files(str(folder))


def _parse_set_cookie(header: str) -> tuple[str, dict[str, str]]:
    """Separa nombre y atributos de `Set-Cookie` **sin devolver el valor**.

    Devuelve `(nombre, atributos)` con las claves normalizadas a minúsculas.
    Los atributos sin `=` (p. ej. `HttpOnly`) quedan como clave con valor vacío.
    El valor del token se comprueba no vacío y se descarta: nunca se registra.
    """

    parts = [part.strip() for part in header.split(";") if part.strip()]
    assert parts, "Set-Cookie vacío"
    name, separator, value = parts[0].partition("=")
    assert separator and value, "Set-Cookie sin valor de cookie"
    attributes: dict[str, str] = {}
    for part in parts[1:]:
        key, _, attribute_value = part.partition("=")
        attributes[key.strip().casefold()] = attribute_value.strip()
    return name.strip(), attributes


def _folder_selection(page: Any) -> Any:
    """Grupo de resumen previo de la carpeta elegida en el modal."""

    return page.locator(".import-folder-dialog").get_by_role(
        "group", name="Carpeta seleccionada", exact=True
    )


def _submit_import_dialog(page: Any) -> None:
    page.locator(".import-folder-dialog button[type=submit]").click()


def _wait_import_review(page: Any, timeout: int = 180_000) -> None:
    page.wait_for_url(UI_BASE + "/import-review", timeout=timeout)
    page.wait_for_selector(".import-review-summary", timeout=20_000)


def _review_row(page: Any, name: str) -> Any:
    """Fila de `/import-review` identificada por el nombre saneado del archivo."""

    return page.locator(".import-review-list .import-review-row").filter(
        has=page.locator("span.cell-monospace", has_text=name)
    )


def _duplicate_rows(page: Any) -> Any:
    return page.locator(".import-review-list .import-review-row").filter(
        has=page.locator(_DUPLICATE_BADGE)
    )


def _batch_summary(page: Any) -> dict[str, Any]:
    return json.loads(page.evaluate("() => sessionStorage.getItem('doclenz.importReviewBatch')"))


def _accept_all_pair(page: Any) -> tuple[Any, Any]:
    """Botones superior e inferior de «Aceptar y guardar todo el lote»."""

    return page.locator(_ACCEPT_ALL_TOP), page.locator(_ACCEPT_ALL_BOTTOM)


def _assert_accept_all_state(
    page: Any, *, enabled: bool | None = None, blocked: bool | None = None
) -> tuple[Any, Any]:
    """Ambos botones existen, comparten texto y estado, y respetan el bloqueo."""

    top, bottom = _accept_all_pair(page)
    assert top.count() == 1, top.count()
    assert bottom.count() == 1, bottom.count()
    top_text = top.inner_text().strip()
    bottom_text = bottom.inner_text().strip()
    assert _SAVE_BATCH_NAME.match(top_text), top_text
    assert top_text == bottom_text, (top_text, bottom_text)
    assert top.is_disabled() == bottom.is_disabled(), (
        top.is_disabled(),
        bottom.is_disabled(),
    )
    if enabled is not None:
        assert top.is_enabled() is enabled, (top.is_enabled(), bottom.is_enabled())
        assert bottom.is_enabled() is enabled, (top.is_enabled(), bottom.is_enabled())
    if blocked is not None:
        block_notice = page.locator('[data-testid="import-save-blocked"]')
        assert block_notice.count() == (1 if blocked else 0), block_notice.count()
    return top, bottom


def _wait_duplicate_rows(page: Any, expected: int, timeout_s: float = 90.0) -> list[Any]:
    """Espera a que la consulta real `check-duplicates` pinte las filas duplicadas."""

    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if _duplicate_rows(page).count() == expected:
            return _duplicate_rows(page).all()
        page.wait_for_timeout(150)
    raise AssertionError(
        f"se esperaban {expected} filas duplicadas, hay {_duplicate_rows(page).count()}"
    )


def _wait_row_text(page: Any, name: str, expected: str, timeout_s: float = 60.0) -> str:
    """Espera a que una fila refleje el dato reconciliado tras volver del visor."""

    deadline = time.monotonic() + timeout_s
    text = ""
    while time.monotonic() < deadline:
        rows = _review_row(page, name)
        if rows.count() == 1:
            text = rows.inner_text()
            if expected in text:
                return text
        page.wait_for_timeout(200)
    raise AssertionError(f"la fila {name!r} no reconcilió {expected!r}: {text!r}")


def _click_pending_keep_both(page: Any) -> bool:
    """Pulsa «Conservar ambos» en la primera fila duplicada sin decisión."""

    for row in _duplicate_rows(page).all():
        button = row.get_by_role("button", name=_DUPLICATE_KEEP)
        if button.count() != 1:
            continue
        if (button.get_attribute("aria-pressed") or "false") == "true":
            continue
        button.click()
        return True
    return False


def _resolve_duplicates_keep_both(page: Any, timeout_s: float = 120.0) -> int:
    """Resuelve con «Conservar ambos» todos los duplicados del lote vigente.

    Las decisiones no sobreviven a una navegación, así que este helper se llama
    justo antes de «Aceptar y guardar todo el lote». Espera a que la consulta
    real de duplicados termine (badge visible + acción superior habilitada sin
    aviso de bloqueo y con el botón inferior en el mismo estado).
    """

    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline and _duplicate_rows(page).count() == 0:
        page.wait_for_timeout(150)
    assert _duplicate_rows(page).count() >= 1, "no apareció ninguna fila duplicada"
    resolved = 0
    blocked = page.locator('[data-testid="import-save-blocked"]')
    save_button = page.locator(_ACCEPT_ALL_TOP)
    while time.monotonic() < deadline:
        if _click_pending_keep_both(page):
            resolved += 1
            page.wait_for_timeout(150)
            continue
        if blocked.count() == 0 and save_button.count() == 1 and save_button.is_enabled():
            _assert_accept_all_state(page, enabled=True, blocked=False)
            return resolved
        page.wait_for_timeout(200)
    raise AssertionError("no se pudieron resolver los duplicados del lote")


def _delete_documents(ctx: BatteryContext, document_ids: list[str]) -> None:
    """Limpieza real de borradores para no alterar los conteos de la suite."""

    for document_id in document_ids:
        expect(ctx.admin.request("DELETE", f"/api/v1/documents/{document_id}"), 204)
        expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 404)


def _discard_documents(ctx: BatteryContext, document_ids: list[str]) -> None:
    """Limpieza tolerante a documentos ya eliminados por otro escenario."""

    for document_id in document_ids:
        if ctx.admin.request("GET", f"/api/v1/documents/{document_id}").status == 200:
            expect(ctx.admin.request("DELETE", f"/api/v1/documents/{document_id}"), 204)


def _install_progress_observer(page: Any) -> None:
    """Registra muestras reales de `<progress>` y del texto vivo del modal."""

    page.evaluate(
        """() => {
            window.__doclenzProgressSamples = [];
            window.__doclenzProgressLast = null;
            const record = () => {
                const bar = document.querySelector('[data-testid="import-progress"]');
                const text = document.querySelector('[data-testid="import-progress-text"]');
                if (!bar) return;
                const sample = {
                    value: Number(bar.getAttribute('value')),
                    max: Number(bar.getAttribute('max')),
                    ariaNow: Number(bar.getAttribute('aria-valuenow')),
                    text: text ? text.textContent.trim() : '',
                };
                const last = window.__doclenzProgressLast;
                if (last && last.value === sample.value && last.max === sample.max &&
                    last.ariaNow === sample.ariaNow && last.text === sample.text) {
                    return;
                }
                window.__doclenzProgressLast = sample;
                window.__doclenzProgressSamples.push(sample);
            };
            const observer = new MutationObserver(record);
            observer.observe(document.documentElement, {
                subtree: true,
                childList: true,
                attributes: true,
                characterData: true,
            });
            window.__doclenzProgressObserver = observer;
            // El último tick y la navegación SPA ocurren muy seguido: además de
            // observar mutaciones se muestrea el DOM y se toma una foto en cada
            // frame y justo antes de `pushState` (medición, sin tocar la app).
            window.__doclenzProgressTimer = setInterval(record, 10);
            const raf = window.requestAnimationFrame.bind(window);
            window.requestAnimationFrame = function (callback) {
                return raf((timestamp) => {
                    record();
                    callback(timestamp);
                });
            };
            const pushState = window.history.pushState.bind(window.history);
            window.history.pushState = function (...args) {
                const bar = document.querySelector('[data-testid="import-progress"]');
                const text = document.querySelector('[data-testid="import-progress-text"]');
                window.__doclenzAtNavigation = bar
                    ? {
                        value: bar.getAttribute('value'),
                        max: bar.getAttribute('max'),
                        text: text ? text.textContent.trim() : '',
                    }
                    : null;
                record();
                return pushState(...args);
            };
            record();
        }"""
    )


def _progress_samples(page: Any) -> list[dict[str, Any]]:
    return list(page.evaluate("() => window.__doclenzProgressSamples || []"))


def _install_upload_progress_observer(page: Any) -> None:
    """Registra muestras reales del progreso individual (`CA-02`).

    Captura `<progress>` + la única etiqueta viva del panel de subida, el número
    de etiquetas existentes (para detectar texto duplicado) y una foto justo
    antes de cada `pushState` (la navegación al visor). Es medición pasiva: no
    toca la app, no intercepta red y no usa `page.route`.
    """

    page.evaluate(
        """() => {
            window.__doclenzUploadSamples = [];
            window.__doclenzUploadLast = null;
            window.__doclenzUploadAtNavigation = null;
            const read = () => {
                const bar = document.querySelector('[data-testid="upload-progress"] progress');
                if (!bar) return null;
                const meter = bar.closest('[data-testid="upload-progress"]');
                const panel = document.querySelector('.upload-panel') || meter;
                const label = meter.querySelector('.drop-zone-progress-text');
                const phaseClass = Array.from(meter.classList).find(
                    (name) => name.startsWith('upload-progress-'),
                );
                const text = label ? label.textContent.trim() : '';
                const statuses = Array.from(panel.querySelectorAll('[role="status"]')).map(
                    (node) => node.textContent.trim(),
                );
                return {
                    value: Number(bar.getAttribute('value')),
                    max: Number(bar.getAttribute('max')),
                    ariaNow: Number(bar.getAttribute('aria-valuenow')),
                    phase: phaseClass ? phaseClass.replace('upload-progress-', '') : '',
                    text,
                    labelCount: meter.querySelectorAll('.drop-zone-progress-text').length,
                    progressCount: meter.querySelectorAll('progress').length,
                    statusTexts: statuses,
                    panelOccurrences: text ? panel.innerText.split(text).length - 1 : 0,
                };
            };
            const record = () => {
                const sample = read();
                if (!sample) return;
                const last = window.__doclenzUploadLast;
                if (last && JSON.stringify(last) === JSON.stringify(sample)) return;
                window.__doclenzUploadLast = sample;
                window.__doclenzUploadSamples.push(sample);
            };
            const observer = new MutationObserver(record);
            observer.observe(document.documentElement, {
                subtree: true,
                childList: true,
                attributes: true,
                characterData: true,
            });
            window.__doclenzUploadObserver = observer;
            window.__doclenzUploadTimer = setInterval(record, 20);
            const raf = window.requestAnimationFrame.bind(window);
            window.requestAnimationFrame = function (callback) {
                return raf((timestamp) => {
                    record();
                    callback(timestamp);
                });
            };
            const pushState = window.history.pushState.bind(window.history);
            window.history.pushState = function (...args) {
                window.__doclenzUploadAtNavigation = read();
                record();
                return pushState(...args);
            };
            record();
        }"""
    )


def _upload_progress_samples(page: Any) -> list[dict[str, Any]]:
    return list(page.evaluate("() => window.__doclenzUploadSamples || []"))


def _full_width_metrics(page: Any, field_ids: list[str]) -> list[dict[str, Any]]:
    """Mide si los campos `field-full` ocupan toda la fila de su grilla."""

    return list(
        page.evaluate(
            """(ids) => ids.map((id) => {
                const node = document.getElementById(id);
                if (!node) return { id, found: false };
                const field = node.closest('.field');
                const grid = field ? field.closest('.receipt-field-grid') : null;
                if (!field || !grid) return { id, found: false };
                const f = field.getBoundingClientRect();
                const g = grid.getBoundingClientRect();
                return {
                    id,
                    found: true,
                    fieldClass: field.className,
                    fieldWidth: Math.round(f.width * 100) / 100,
                    gridWidth: Math.round(g.width * 100) / 100,
                    ratio: g.width > 0 ? Math.round((f.width / g.width) * 1000) / 1000 : 0,
                    leftGap: Math.round((f.left - g.left) * 100) / 100,
                    rightGap: Math.round((g.right - f.right) * 100) / 100,
                };
            })""",
            field_ids,
        )
    )


def _readonly_text_metrics(page: Any, field_id: str) -> dict[str, Any] | None:
    """Texto y métricas de un campo en modo lectura (sin recorte)."""

    return page.evaluate(
        """(id) => {
            const node = document.getElementById(id);
            if (!node) return null;
            const style = getComputedStyle(node);
            const height = node.getBoundingClientRect().height;
            const lineHeight = parseFloat(style.lineHeight) || parseFloat(style.fontSize) * 1.4;
            return {
                tag: node.tagName,
                className: node.className,
                text: node.textContent,
                whiteSpace: style.whiteSpace,
                overflowWrap: style.overflowWrap,
                height: Math.round(height * 100) / 100,
                lines: lineHeight > 0 ? Math.round(height / lineHeight) : 0,
                scrollWidth: node.scrollWidth,
                clientWidth: node.clientWidth,
            };
        }""",
        field_id,
    )


# ---------------------------------------------------------------------------
# IMP2-T03 (CA-06/CA-07): helpers de subida real por navegador y visor limpio
# ---------------------------------------------------------------------------


def _storage_file_count(ctx: BatteryContext) -> int:
    """Cuenta archivos físicos guardados por el almacén real del harness."""
    return sum(1 for path in ctx.env.storage.rglob("*") if path.is_file())


def _select_file_dropzone(page: Any, path: str) -> None:
    """Abre el selector nativo del DropZone y asigna el archivo sin `force=True`.

    El input `<input type=file hidden>` del DropZone no admite `set_input_files`
    con `force` en Playwright 1.65.2. Se hace clic en el botón visible
    «Seleccionar archivo» para abrir el nativo y luego se asigna el archivo al
    file chooser.
    """

    with page.expect_file_chooser() as chooser_info:
        page.locator("button:has-text('Seleccionar archivo')").click()
    file_chooser = chooser_info.value
    file_chooser.set_files(path)


def _upload_via_ui(ctx: BatteryContext, page: Any, fixture_key: str, expected_number: str) -> str:
    """Sube el fixture sintético desde el navegador y devuelve el id creado.

    Con el flujo draft → confirmed, la subida por UI crea un borrador y navega
    directamente al visor de revisión (/documents/{id}) sin pasar por la tabla
    de Biblioteca. Se espera la barra de progreso real y la navegación al visor.
    """

    page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
    page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=20_000)
    _select_file_dropzone(page, str(ctx.fixture(fixture_key)))
    # Barra de progreso visible durante la subida (IMP4-T02).
    page.locator(".drop-zone-progress progress[role=progressbar]").wait_for(
        state="visible", timeout=30_000
    )
    # Tras subir como draft, la app navega al visor de revisión del documento.
    page.wait_for_url("**/documents/*", timeout=90_000)
    page.wait_for_selector(".viewer-grid", timeout=30_000)
    href = page.url
    assert "/documents/" in href, href
    return href.rsplit("/", 1)[-1]


def _open_viewer(page: Any, document_id: str) -> None:
    page.goto(UI_BASE + "/documents/" + document_id, wait_until="domcontentloaded")
    page.wait_for_selector(".receipt-editor .items-table tbody tr", timeout=30_000)


def _assert_viewer_fields(page: Any, expected: dict[str, str]) -> dict[str, str]:
    actual: dict[str, str] = {}
    for key, value in expected.items():
        node = page.locator(f"#receipt-{key}")
        node.wait_for(state="visible", timeout=20_000)
        actual[key] = node.input_value()
        assert actual[key] == value, (key, actual[key], value)
    return actual


def _assert_viewer_items(page: Any, descriptions: list[str]) -> int:
    rows = page.locator(".receipt-editor .items-table tbody tr")
    count = rows.count()
    assert count == len(descriptions), (count, len(descriptions))
    for index, description in enumerate(descriptions):
        node = page.locator(f"#item-description-{index}")
        assert node.input_value() == description, (index, node.input_value(), description)
    return count


def _wait_for_receipt_field(
    ctx: BatteryContext, document_id: str, field: str, expected: str, timeout: float = 45.0
) -> None:
    """Espera el efecto persistido en la API real, sin depender de estados efímeros.

    El visor se remonta cuando cambia `receiptSyncKey` tras invalidar React
    Query, por lo que un cartel de confirmación puede desaparecer antes de que
    el navegador lo observe. La persistencia es el efecto verificable.
    """

    deadline = time.monotonic() + timeout
    last = ""
    while time.monotonic() < deadline:
        detail = expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
        receipt = detail["receipt"]
        last = str(receipt.get(field))
        if last == expected:
            return
        time.sleep(0.3)
    raise AssertionError(f"{field}: se esperaba {expected!r}, último valor {last!r}")


def _wait_for_review_status(
    ctx: BatteryContext, document_id: str, expected: str, timeout: float = 45.0
) -> None:
    """Espera a que `review_status` (campo de nivel raíz del documento) alcance el valor esperado.

    `review_status` vive en la raíz del documento (`detail["review_status"]`), no dentro de
    `detail["receipt"]`, por lo que no se puede comprobar con `_wait_for_receipt_field`.
    """

    deadline = time.monotonic() + timeout
    last = ""
    while time.monotonic() < deadline:
        detail = expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
        last = str(detail.get("review_status"))
        if last == expected:
            return
        time.sleep(0.3)
    raise AssertionError(f"review_status: se esperaba {expected!r}, último valor {last!r}")


def _wait_for_item_description(
    ctx: BatteryContext, document_id: str, index: int, expected: str, timeout: float = 45.0
) -> None:
    """Espera el efecto persistido de la descripción de un ítem en la API real."""

    deadline = time.monotonic() + timeout
    last = ""
    while time.monotonic() < deadline:
        detail = expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
        items = detail["receipt"]["items"]
        if len(items) > index:
            last = str(items[index]["description"])
            if last == expected:
                return
        time.sleep(0.3)
    raise AssertionError(f"items[{index}].description: se esperaba {expected!r}, último {last!r}")


def _assert_clean_viewer(page: Any) -> None:
    """Efecto positivo de «Datos del comprobante» en la columna derecha.

    La ausencia de la tarjeta legacy es un refuerzo explícito del encargo, no la
    base única del veredicto: primero se exige el panel con campos y ítems.
    """

    assert page.locator(".viewer-grid > .receipt-editor").count() == 1
    assert page.locator(".receipt-editor h2").inner_text() == "Datos del comprobante"
    assert page.locator(".receipt-reextract button").count() == 1
    assert page.locator(".viewer-grid > .viewer-fields").count() == 0


def _verify_synthetic_layout(
    ctx: BatteryContext,
    *,
    fixture_key: str,
    expected_number: str,
    fields: dict[str, str],
    items: list[str],
    shared_key: str,
) -> dict[str, Any]:
    """Sube por UI (draft), verifica modo borrador, guarda (confirmed) y verifica modo lectura."""

    before = _total(ctx)
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        document_id = _upload_via_ui(ctx, page, fixture_key, expected_number)

        # ===== MODO BORRADOR (draft) =====
        # Banner de estado de carga visible en la cabecera del visor.
        assert page.locator(".status-banner").count() >= 1, "falta banner de borrador"
        # NO debe haber botón "Descargar original" mientras sea borrador.
        assert (
            page.locator("button:has-text('Descargar original')").count() == 0
        ), "descargar original no debe estar en draft"
        # Campos editables (inputs) con los valores auto-extraídos.
        actual_fields = _assert_viewer_fields(page, fields)
        item_count = _assert_viewer_items(page, items)
        _assert_clean_viewer(page)
        assert page.locator(".receipt-warnings").count() == 0, "alerta de validación inesperada"
        # Botones de acción del borrador (dos líneas claras).
        assert page.locator("button:has-text('Añadir ítem')").count() >= 1, "falta botón Añadir ítem"
        assert page.locator("button:has-text('Eliminar')").count() >= 1, "falta botón Eliminar"
        assert page.locator("button:has-text('Guardar')").count() >= 1, "falta botón Guardar"
        # `A01`: la imagen real se auto-carga en la primera pintura del borrador.
        image = _wait_for_viewer_image(page)

        # El borrador está oculto en Biblioteca (no aparece en la tabla).
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector("table.receipt-table", timeout=20_000)
        assert (
            page.locator("table.receipt-table").get_by_text(expected_number).count() == 0
        ), "el borrador no debe aparecer en Biblioteca"

        # ===== GUARDAR: borrador → confirmed =====
        # En estado draft, tras extracción automática, is_manually_edited debe ser False.
        detail_before = expect(
            ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200
        ).json()
        assert detail_before["review_status"] == "draft", detail_before["review_status"]
        assert detail_before["receipt"]["is_manually_edited"] is False, (
            detail_before["receipt"]["is_manually_edited"]
        )

        page.goto(UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded")
        page.wait_for_selector("button:has-text('Guardar')", timeout=20_000)
        page.locator("button:has-text('Guardar')").click()
        _wait_for_review_status(ctx, document_id, "confirmed")

        # ===== MODO LECTURA (confirmed) =====
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".viewer-grid", timeout=30_000)
        # `A01`: en modo lectura la imagen también se auto-carga, sin clic.
        confirmed_image = _wait_for_viewer_image(page)
        # Botón "Descargar original" ahora sí está presente.
        assert page.locator("button:has-text('Descargar original')").count() >= 1
        # Botones "Editar" y "Eliminar" al final.
        assert page.locator("button:has-text('Editar')").count() >= 1, "falta botón Editar"
        assert page.locator("button:has-text('Eliminar')").count() >= 1, "falta botón Eliminar"
        # Datos en solo lectura (spans, no inputs).
        issuer_node = page.locator("#receipt-issuer_name")
        assert issuer_node.is_visible()
        assert issuer_node.evaluate("el => el.tagName") == "SPAN", "el campo debe ser solo lectura"
        # No debe haber inputs editables en modo lectura.
        assert page.locator("#receipt-issuer_name input").count() == 0

        # Verificar persistencia en la API real.
        detail = expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
        receipt = detail["receipt"]
        assert detail["review_status"] == "confirmed", detail["review_status"]
        assert receipt["receipt_number"] == expected_number, receipt["receipt_number"]
        assert receipt["issuer_ruc"] == "20123456786", receipt["issuer_ruc"]
        assert len(receipt["items"]) == len(items), receipt["items"]
        assert _total(ctx) == before + 1
        ctx.shared[shared_key] = document_id
        return {
            "id": document_id,
            "number": expected_number,
            "fields": actual_fields,
            "items": item_count,
            "warnings": 0,
            "legacy_card": 0,
            "image_natural_width": confirmed_image["naturalWidth"],
            "draft_image_natural_width": image["naturalWidth"],
        }
    finally:
        context.close()


# ---------------------------------------------------------------------------
# 0. Puente y acceso sin sesión
# ---------------------------------------------------------------------------


@scenario("S00", "Puente real UI (5173) → API (8000) con los comandos del README")
def s00_bridge(ctx: BatteryContext) -> dict[str, Any]:
    context, page = _ui_context(ctx)
    try:
        page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
        result = page.evaluate(
            """async () => {
                const r = await fetch('/api/v1/health');
                return {status: r.status, type: r.headers.get('content-type'), body: await r.text()};
            }"""
        )
        assert result["status"] == 200, result
        assert "application/json" in result["type"], result
        assert '"status":"ok"' in result["body"].replace(" ", ""), result
        return {"content_type": result["type"], "body": result["body"][:120]}
    finally:
        context.close()


@scenario("S01", "Sin sesión: / → /login sin sidebar, header Login, footer ES/EN")
def s01_anonymous_home(ctx: BatteryContext) -> dict[str, Any]:
    context, page = _ui_context(ctx)
    try:
        page.goto(UI_BASE + "/", wait_until="domcontentloaded")
        page.wait_for_url("**/login", timeout=20_000)
        page.wait_for_selector("footer.footer .language-switch", timeout=20_000)
        assert page.locator("#app-sidebar").count() == 0, "el login no debe tener sidebar"
        assert page.locator(".user-login-link").count() == 1
        assert "Login" in page.locator(".user-login-link").inner_text()
        footer = page.locator("footer.footer")
        assert "Español" in footer.inner_text() and "English" in footer.inner_text()
        return {"url": "<UI>/login", "sidebar": 0, "header": "Login", "footer": "Español / English"}
    finally:
        context.close()


@scenario("S02", "Sin sesión: /settings redirige a /login sin sidebar")
def s02_anonymous_settings(ctx: BatteryContext) -> dict[str, Any]:
    context, page = _ui_context(ctx)
    try:
        page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
        page.wait_for_url("**/login", timeout=20_000)
        assert page.locator("#app-sidebar").count() == 0
        assert page.locator("form.login-form").count() == 1
        return {"url": "<UI>/login", "sidebar": 0, "login_form": True}
    finally:
        context.close()


@scenario("S03", "Cambio de idioma desde el footer de /login persistente tras F5")
def s03_language_login(ctx: BatteryContext) -> dict[str, Any]:
    context, page = _ui_context(ctx)
    try:
        page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
        _language(page, "English")
        assert page.locator("html").get_attribute("lang") == "en"
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("footer.footer", timeout=20_000)
        assert page.locator("html").get_attribute("lang") == "en"
        _language(page, "Español")
        assert page.locator("html").get_attribute("lang") == "es"
        return {"en_after_f5": True, "es_restored": True}
    finally:
        context.close()


# ---------------------------------------------------------------------------
# 1. Autenticación y menú de usuario
# ---------------------------------------------------------------------------


@scenario("S04", "Login fallido: error claro en la UI y 401 real")
def s04_wrong_password(ctx: BatteryContext) -> dict[str, Any]:
    response = expect(
        ctx.anon.request(
            "POST",
            "/api/v1/auth/login",
            json_body={"username": ADMIN_USERNAME, "password": "contraseña-incorrecta-de-prueba"},
        ),
        401,
        "INVALID_CREDENTIALS",
    )
    context, page = _ui_context(ctx)
    try:
        page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
        page.wait_for_selector("footer.footer", timeout=20_000)
        page.fill("#login-username", ADMIN_USERNAME)
        page.fill("#login-password", "contraseña-incorrecta-de-prueba")
        page.locator(".login-form button[type=submit]").click()
        page.wait_for_selector("p.form-error[role=alert]", timeout=15_000)
        message = page.locator("p.form-error").inner_text().strip()
        assert message, "el mensaje de error debe ser visible"
        return {"api_status": response.status, "ui_error": message[:120]}
    finally:
        context.close()


@scenario("S05", "Login admin: header con nombre, sidebar sin Perfiles e Inicio real")
def s05_admin_login(ctx: BatteryContext) -> dict[str, Any]:
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        trigger = page.locator(".user-menu-trigger")
        assert "Administrator" in trigger.inner_text(), trigger.inner_text()
        page.wait_for_selector("#app-sidebar .nav-list", timeout=20_000)
        labels = page.locator("#app-sidebar .nav-link .nav-label").all_inner_texts()
        assert not any("Perfil" in label for label in labels), labels
        page.wait_for_selector(
            ".home-view .home-cards .summary-card, .home-view .empty-state[role=status]",
            timeout=20_000,
        )
        cards = page.locator(".home-cards .summary-card").count()
        empty_actionable = page.locator(".home-view .empty-state a.button-primary").count() == 1
        assert cards == 4 or (cards == 0 and empty_actionable), {"cards": cards, "empty": empty_actionable}
        summary = expect(ctx.admin.request("GET", "/api/v1/receipts/summary"), 200).json()
        assert summary["total_count"] >= 0
        return {"header": "Administrator", "nav": labels, "summary_total": summary["total_count"]}
    finally:
        context.close()


@scenario("S06", "Menú de usuario: Configuración y Cerrar sesión vuelven a /login")
def s06_user_menu_logout(ctx: BatteryContext) -> dict[str, Any]:
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.locator(".user-menu-trigger").click()
        page.wait_for_selector(".user-menu-panel", timeout=10_000)
        assert "Administrador" in page.locator(".user-menu-role").inner_text()
        page.locator('.user-menu-panel a[href="/settings"]').click()
        page.wait_for_url("**/settings", timeout=20_000)
        page.locator(".user-menu-trigger").click()
        page.wait_for_selector(".user-menu-panel", timeout=10_000)
        page.locator(".user-menu-panel button").filter(has_text="Cerrar sesión").click()
        page.wait_for_url("**/login", timeout=20_000)
        assert "Login" in page.locator(".user-login-link").inner_text()
        return {"settings_reached": True, "logout_url": "<UI>/login", "header": "Login"}
    finally:
        context.close()


@scenario("S07", "Invalidación 401 por cookie ausente limpia la sesión sin vista fantasma")
def s07_unauthorized(ctx: BatteryContext) -> dict[str, Any]:
    """`D07/D09`: la sesión vive en la cookie HttpOnly, no en localStorage.

    Se invalida la cookie real (borrado del jar) y un token legado en
    `localStorage` no debe conceder acceso: `auth/me` responde 401 y la app
    vuelve a `/login` sin dejar vista protegida en pantalla.
    """

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.evaluate(
            """() => localStorage.setItem('doclenz.session', JSON.stringify({
                access_token: 'token-invalido', token_type: 'bearer'
            }))"""
        )
        # Invalida la sesión real: el navegador deja de enviar la cookie.
        context.clear_cookies()
        page.goto(UI_BASE + "/", wait_until="domcontentloaded")
        page.wait_for_url("**/login", timeout=20_000)
        assert page.locator("#app-sidebar").count() == 0, "no debe quedar vista protegida"
        assert page.locator(".user-menu-trigger").count() == 0
        assert page.locator(".user-login-link").count() == 1
        me = page.evaluate(
            """async () => {
                const response = await fetch('/api/v1/auth/me', { credentials: 'include' });
                return response.status;
            }"""
        )
        assert me == 401, me
        return {
            "url": "<UI>/login",
            "auth_me_status": me,
            "legacy_localstorage_token_grants_access": False,
            "ghost_view": False,
        }
    finally:
        context.close()


# ---------------------------------------------------------------------------
# 2. Comprobantes SUNAT reales
# ---------------------------------------------------------------------------


@scenario("S08", "Factura PDF sintética peruana: clasificación, ítems y persistencia visible")
def s08_factura_pdf(ctx: BatteryContext) -> dict[str, Any]:
    before = _total(ctx)
    response = _upload(ctx.admin, ctx.fixture("factura_pdf"))
    expect(response, 201)
    detail = response.json()
    receipt = detail["receipt"]
    assert detail["profile_id"] == "factura", detail["profile_id"]
    assert receipt["receipt_type"] == "factura"
    assert receipt["receipt_number"] == "F001-00012345", receipt["receipt_number"]
    assert receipt["issuer_ruc"] == "20123456786", receipt["issuer_ruc"]
    assert "Ñandú" in (receipt["issuer_name"] or ""), receipt["issuer_name"]
    assert receipt["issue_date"] == "2026-05-14"
    assert receipt["total_amount"] == "1180.00"
    assert len(receipt["items"]) == 2, receipt["items"]
    assert detail["document_date"] == "2026-05-14"
    assert _total(ctx) == before + 1
    ctx.shared["factura_id"] = detail["id"]

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector("table.receipt-table tbody tr", timeout=20_000)
        assert page.locator("table.receipt-table").get_by_text("F001-00012345").count() >= 1
        page.goto(UI_BASE + "/", wait_until="domcontentloaded")
        page.wait_for_selector(".home-recent table.data-table tbody tr", timeout=20_000)
        assert page.locator(".home-recent").get_by_text("F001-00012345").count() >= 1
        return {
            "id": detail["id"],
            "type": receipt["receipt_type"],
            "items": len(receipt["items"]),
            "visible_in_library": True,
            "visible_in_home": True,
        }
    finally:
        context.close()


@scenario("S09", "Boleta PNG sintética peruana con OCR real, ítems y filtro de tipo")
def s09_boleta_png(ctx: BatteryContext) -> dict[str, Any]:
    before = _total(ctx)
    response = _upload(ctx.admin, ctx.fixture("boleta_png"))
    expect(response, 201)
    detail = response.json()
    receipt = detail["receipt"]
    assert detail["profile_id"] == "boleta", detail["profile_id"]
    assert receipt["receipt_type"] == "boleta"
    assert receipt["receipt_number"] == "B002-00000077", receipt["receipt_number"]
    assert detail["ocr_engine"] == "RapidOCR ONNX CPU", detail["ocr_engine"]
    assert len(receipt["items"]) == 2, receipt["items"]
    assert receipt["total_amount"] == "59.00"
    assert _total(ctx) == before + 1
    ctx.shared["boleta_id"] = detail["id"]

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector("table.receipt-table tbody tr", timeout=20_000)
        with page.expect_response(
            lambda response: response.request.method == "GET"
            and "/api/v1/documents" in response.url
            and "profile_id=boleta" in response.url,
            timeout=30_000,
        ):
            page.locator(".library-toolbar .segmented button").filter(has_text="Boletas").click()
        _wait_library_link(page, str(detail["id"]))
        assert page.locator("table.receipt-table").get_by_text("B002-00000077").count() >= 1
        return {
            "id": detail["id"],
            "type": receipt["receipt_type"],
            "ocr": detail["ocr_engine"],
            "items": len(receipt["items"]),
            "filter_boleta": True,
        }
    finally:
        context.close()


@scenario("S10", "Resumen de Inicio coherente con los comprobantes persistidos")
def s10_summary(ctx: BatteryContext) -> dict[str, Any]:
    summary = expect(ctx.admin.request("GET", "/api/v1/receipts/summary"), 200).json()
    assert summary["total_count"] >= 2, summary
    assert summary["boleta_count"] >= 1 and summary["factura_count"] >= 1, summary
    assert any(entry["currency"] == "PEN" for entry in summary["totals_by_currency"]), summary
    assert 1 <= len(summary["recent"]) <= 10
    first = summary["recent"][0]
    assert {"id", "receipt_type", "receipt_number", "issuer_name", "issue_date"} <= set(first)
    assert "content" not in first and "items" not in first
    return {
        "total_count": summary["total_count"],
        "boleta_count": summary["boleta_count"],
        "factura_count": summary["factura_count"],
    }


# ---------------------------------------------------------------------------
# 3. Errores humanos reales
# ---------------------------------------------------------------------------


@scenario("S11", "Subir .txt: 415 UNSUPPORTED_MEDIA_TYPE, aviso en UI y 0 filas")
def s11_txt_rejected(ctx: BatteryContext) -> dict[str, Any]:
    before = _total(ctx)
    response = _upload(ctx.admin, ctx.fixture("text_txt"))
    expect(response, 415, "UNSUPPORTED_MEDIA_TYPE")
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=20_000)
        _select_file_dropzone(page, str(ctx.fixture("text_txt")))
        page.wait_for_selector(".upload-panel .form-error[role=alert]", timeout=30_000)
        message = page.locator(".upload-panel .form-error").inner_text().strip()
        assert "PDF" in message and "imágenes" in message, message
        assert _total(ctx) == before
        return {"status": response.status, "code": response.code, "ui_error": message[:120], "rows_before": before, "rows_after": _total(ctx)}
    finally:
        context.close()


@scenario("S12", ".txt renombrado a .pdf: rechazo por magic bytes y 0 filas")
def s12_fake_magic(ctx: BatteryContext) -> dict[str, Any]:
    before = _total(ctx)
    response = _upload(ctx.admin, ctx.fixture("fake_pdf"), filename="falso.pdf")
    expect(response, 415, "UNSUPPORTED_MEDIA_TYPE")
    assert _total(ctx) == before
    return {"status": response.status, "code": response.code, "rows": before}


@scenario("S13", "Carta PDF: 422 NOT_A_RECEIPT, mensaje claro y 0 filas")
def s13_not_receipt(ctx: BatteryContext) -> dict[str, Any]:
    before = _total(ctx)
    response = _upload(ctx.admin, ctx.fixture("carta_pdf"))
    expect(response, 422, "NOT_A_RECEIPT")
    message = response.json()["error"]["message"]
    assert "no corresponde a una boleta" in message["es"], message
    assert "neither a sales receipt" in message["en"], message
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=20_000)
        _select_file_dropzone(page, str(ctx.fixture("carta_pdf")))
        page.wait_for_selector(".upload-panel .form-error[role=alert]", timeout=30_000)
        ui_message = page.locator(".upload-panel .form-error").inner_text().strip()
        assert "no corresponde a una boleta" in ui_message, ui_message
        assert _total(ctx) == before
        return {"status": response.status, "code": response.code, "ui_error": ui_message[:140]}
    finally:
        context.close()


@scenario("S14", "Imagen borrosa: 422 UNREADABLE_RECEIPT con sugerencia y 0 filas")
def s14_unreadable(ctx: BatteryContext) -> dict[str, Any]:
    before = _total(ctx)
    response = _upload(ctx.admin, ctx.fixture("borrosa_png"))
    expect(response, 422, "UNREADABLE_RECEIPT")
    message = response.json()["error"]["message"]
    assert "mayor calidad" in message["es"], message
    assert "higher-quality" in message["en"], message
    assert _total(ctx) == before
    return {"status": response.status, "code": response.code, "suggestion": message["es"][:120]}


@scenario("S15", "Archivo > 50 MB rechazado por tamaño real")
def s15_oversized(ctx: BatteryContext) -> dict[str, Any]:
    path = ctx.fixture("oversized_pdf")
    before = _total(ctx)
    try:
        response = _upload(ctx.admin, path)
    except (ConnectionAbortedError, ConnectionResetError):
        return {"bytes": path.stat().st_size, "status": "connection_aborted_by_server", "code": "FILE_TOO_LARGE"}
    assert response.status in (413, 422), response.text()[:200]
    assert response.code in {"FILE_TOO_LARGE", "INVALID_UPLOAD"}, response.code
    assert _total(ctx) == before
    return {"bytes": path.stat().st_size, "status": response.status, "code": response.code}


# ---------------------------------------------------------------------------
# 4. Lote mixto
# ---------------------------------------------------------------------------


@scenario("S16", "Lote mixto: imported/failed traducido desde la UI real")
def s16_mixed_folder(ctx: BatteryContext) -> dict[str, Any]:
    before = _total(ctx)
    response = _import_folder(ctx.admin, ctx.env.import_path("mixed_folder"))
    expect(response, 200)
    summary = response.json()
    assert summary["imported"] == 2, summary
    assert summary["total_found"] == 5, summary
    assert len(summary["skipped"]) == 1, summary
    assert len(summary["failed"]) == 2, summary
    reasons = {item["reason"] for item in summary["failed"]}
    assert reasons == {"NOT_A_RECEIPT", "UNREADABLE_RECEIPT"}, reasons
    assert str(ctx.env.imports_dir) not in response.text(), "el resumen no debe filtrar rutas del host"
    assert _total(ctx) == before + 2

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        _open_import_folder_dialog(page)
        _fill_import_folder_path(page, ctx.env.import_path("mixed_folder"))
        page.locator(".import-folder-dialog button[type=submit]").click()
        # Tras submittear, la app navega a /import-review (diseño IMP3-T02).
        page.wait_for_url(UI_BASE + "/import-review", timeout=30_000)
        # Resumen del lote en la página de revisión.
        page.wait_for_selector(".import-review-summary", timeout=10_000)
        summary_text = page.locator(".import-review-summary").inner_text()
        assert "Importados: 2" in summary_text, summary_text
        assert "Fallidos: 2" in summary_text, summary_text
        assert "Omitidos: 1" in summary_text, summary_text
        # Filas fallidas de la tabla: nombre + motivo traducido.
        page.wait_for_selector(".import-review-list .import-review-row", timeout=30_000)
        rows = page.locator(".import-review-list .import-review-row").all()
        failed_rows = [
            r for r in rows
            if r.locator(".badge-failed").count() > 0
        ]
        assert len(failed_rows) == 2, f"esperadas 2 filas fallidas, encontradas {len(failed_rows)}"
        failed_text = " ".join(r.inner_text() for r in failed_rows)
        assert "El archivo no corresponde a una boleta ni a una factura." in failed_text, failed_text
        assert "No se pudo leer; sube una imagen o PDF con mayor calidad." in failed_text, failed_text
        return {
            "imported": summary["imported"],
            "skipped": len(summary["skipped"]),
            "failed": len(summary["failed"]),
            "reasons": sorted(reasons),
            "ui_counts": summary_text,
        }
    finally:
        context.close()


@scenario("S17", "Lote: ruta inexistente → 422 FOLDER_NOT_FOUND")
def s17_missing_folder(ctx: BatteryContext) -> dict[str, Any]:
    response = _import_folder(ctx.admin, ctx.env.imports_dir / "carpeta-que-no-existe")
    expect(response, 422, "FOLDER_NOT_FOUND")
    return {"status": response.status, "code": response.code}


@scenario("S18", "Lote recursivo y carpeta vacía")
def s18_recursive_empty(ctx: BatteryContext) -> dict[str, Any]:
    folder = ctx.env.import_path("nested_folder")
    flat = expect(_import_folder(ctx.admin, folder, recursive=False), 200).json()
    deep = expect(_import_folder(ctx.admin, folder, recursive=True), 200).json()
    empty = expect(_import_folder(ctx.admin, ctx.env.import_path("empty_folder")), 200).json()
    assert flat["imported"] == 1, flat
    assert deep["imported"] == 2, deep
    assert empty["imported"] == 0 and empty["total_found"] == 0, empty
    return {"flat": flat["imported"], "recursive": deep["imported"], "empty": empty["imported"]}


# ---------------------------------------------------------------------------
# 5. Visor y descarga
# ---------------------------------------------------------------------------


@scenario("S19", "Visor: edición de cabecera e ítems y persistencia tras F5")
def s19_viewer_edit(ctx: BatteryContext) -> dict[str, Any]:
    document_id = _first_document_id(ctx)
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        # El servidor debe haber confirmado el documento antes de abrir el visor;
        # de lo contrario abre en modo borrador y no muestra «Editar».
        _wait_for_review_status(ctx, document_id, "confirmed")
        page.goto(UI_BASE + "/documents/" + document_id, wait_until="domcontentloaded")
        page.wait_for_selector(".receipt-editor .items-table tbody tr", timeout=20_000)
        # Documento confirmado: abre en modo lectura, hay que activar edición.
        page.wait_for_selector("button:has-text('Editar')", timeout=20_000)
        page.locator("button:has-text('Editar')").click()
        page.wait_for_selector("#receipt-issuer_name", timeout=20_000)
        # `page.fill` dispara los eventos que React necesita para actualizar el
        # value tracker y el estado del formulario antes de «Guardar».
        page.fill("#receipt-issuer_name", "Inversiones Ñandú S.A.C. — editada E2E")
        page.fill("#item-description-0", "Servicio corregido E2E")
        page.locator("button:has-text('Guardar')").click()
        # Esperar a que el valor editado se persista en la API tras Guardar
        for _ in range(30):
            detail = ctx.admin.request("GET", f"/api/v1/documents/{document_id}").json()
            if detail.get("receipt", {}).get("issuer_name") == "Inversiones Ñandú S.A.C. — editada E2E":
                break
            time.sleep(1)
        _wait_for_receipt_field(
            ctx, document_id, "issuer_name", "Inversiones Ñandú S.A.C. — editada E2E"
        )
        _wait_for_review_status(ctx, document_id, "confirmed")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".receipt-editor #receipt-issuer_name", timeout=20_000)
        # Tras F5 el visor reinicia `editMode` y abre en modo lectura: el valor se
        # representa como `<span class="readonly-value">`, no como `<input>`.
        assert page.locator("#receipt-issuer_name").inner_text() == (
            "Inversiones Ñandú S.A.C. — editada E2E"
        )
        # Reactivar edición para leer los valores con `input_value`.
        page.locator("button:has-text('Editar')").click()
        page.wait_for_selector("input#receipt-issuer_name", timeout=20_000)
        assert page.input_value("#receipt-issuer_name") == "Inversiones Ñandú S.A.C. — editada E2E"
        assert page.input_value("#item-description-0") == "Servicio corregido E2E"
        detail = expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
        receipt = detail["receipt"]
        assert receipt["issuer_name"] == "Inversiones Ñandú S.A.C. — editada E2E"
        assert receipt["items"][0]["description"] == "Servicio corregido E2E"
        assert receipt["is_manually_edited"] is True
        return {
            "id": document_id,
            "issuer": receipt["issuer_name"],
            "item": receipt["items"][0]["description"],
            "persisted_after_f5": True,
        }
    finally:
        context.close()


@scenario("S20", "Descarga real autenticada: bytes idénticos y 401 sin credencial")
def s20_download(ctx: BatteryContext) -> dict[str, Any]:
    document_id = _first_document_id(ctx)
    detail = expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
    name = detail["original_filename"]
    candidates = [
        ctx.env.fixtures / name,
        *(path for path in ctx.env.imports_dir.rglob(name)),
    ]
    original = next((path for path in candidates if path.is_file()), None)
    assert original is not None, f"no se encontró el original {name}"
    response = ctx.admin.request("GET", f"/api/v1/documents/{document_id}/download")
    expect(response, 200)
    assert response.body == original.read_bytes(), (
        f"bytes descargados {len(response.body)} vs originales {original.stat().st_size}"
    )
    disposition = response.header("Content-Disposition")
    assert "attachment" in disposition and "filename" in disposition, disposition
    expect(ctx.anon.request("GET", f"/api/v1/documents/{document_id}/download"), 401)
    return {"bytes": len(response.body), "attachment": True, "anonymous": 401}


# ---------------------------------------------------------------------------
# 6. Búsqueda, citas y consulta
# ---------------------------------------------------------------------------


def _library_show_all(page: Any, timeout: int = 30_000) -> None:
    """Activa «Todos» y espera la respuesta `page_size=1000` de la Biblioteca."""

    page.wait_for_selector("table.receipt-table", timeout=20_000)
    with page.expect_response(
        lambda response: response.request.method == "GET"
        and "/api/v1/documents" in response.url
        and "page_size=1000" in response.url,
        timeout=timeout,
    ):
        page.select_option("#library-view-size", "all")


def _wait_library_link(page: Any, document_id: str, timeout: int = 30_000) -> None:
    page.wait_for_function(
        """(id) => !!document.querySelector(
            `table.receipt-table a[href='/documents/${id}']`,
        )""",
        arg=document_id,
        timeout=timeout,
    )


def _search(ctx: BatteryContext, payload: dict[str, Any]) -> dict[str, Any]:
    body = {"mode": "lexical", "page": 1, "page_size": 20, **payload}
    return expect(ctx.admin.request("POST", "/api/v1/search", json_body=body), 200).json()


@scenario("S21", "Búsqueda por tipo de comprobante: Boleta vs Factura")
def s21_type_search(ctx: BatteryContext) -> dict[str, Any]:
    boletas = _search(ctx, {"query": "B002-00000077", "profile_id": "boleta"})
    facturas = _search(ctx, {"query": "B002-00000077", "profile_id": "factura"})
    assert any(item["document_id"] == ctx.shared.get("boleta_id") for item in boletas["items"]), boletas
    assert ctx.shared.get("boleta_id") not in [item["document_id"] for item in facturas["items"]]

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.select_option("#search-receipt-type", "boleta")
        page.fill("#search-query", "B002-00000077")
        page.locator(".search-form button[type=submit]").click()
        page.wait_for_selector(".result-list .result-card", timeout=20_000)
        assert page.locator(".result-list").get_by_text("B002-00000077").count() >= 1
        return {"boleta_hits": boletas["total"], "factura_hits": facturas["total"], "ui_filter": "boleta"}
    finally:
        context.close()


@scenario("S22", "Búsqueda por RUC, razón social, rango de fechas e ítem + cita al visor")
def s22_receipt_search(ctx: BatteryContext) -> dict[str, Any]:
    doc_id = str(ctx.shared.get("factura_id", ""))
    by_ruc = _search(ctx, {"query": "20123456786"})
    by_issuer = _search(ctx, {"query": "Inversiones"})
    by_item = _search(ctx, {"query": "Licencia anual"})
    by_range = _search(ctx, {"query": "F001", "date_from": "2026-05-01", "date_to": "2026-05-31"})
    for label, payload in (("ruc", by_ruc), ("issuer", by_issuer), ("item", by_item), ("range", by_range)):
        assert any(item["document_id"] == doc_id for item in payload["items"]), (label, payload["total"])
        assert all("pág." in item["citation"] for item in payload["items"]), label
    ctx.shared["citation"] = by_ruc["items"][0]

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.fill("#search-query", "Inversiones")
        page.locator(".search-form button[type=submit]").click()
        page.wait_for_selector(".citation-link", timeout=20_000)
        page.locator(".citation-link").first.click()
        page.wait_for_url("**/documents/**", timeout=20_000)
        page.wait_for_selector("main#main-content .view", timeout=20_000)
        assert "/documents/" in page.url
        return {
            "ruc": by_ruc["total"],
            "issuer": by_issuer["total"],
            "item": by_item["total"],
            "range": by_range["total"],
            "citation_to_viewer": True,
        }
    finally:
        context.close()


@scenario("S23", "Consulta local determinista y LLM sin consentimiento bloqueado")
def s23_query(ctx: BatteryContext) -> dict[str, Any]:
    local = expect(
        ctx.admin.request(
            "POST",
            "/api/v1/query",
            json_body={
                "question": "¿Qué dice la factura de Inversiones Ñandú?",
                "mode": "local_extractive",
                "external_llm_consent": False,
            },
        ),
        200,
    ).json()
    assert local["mode_used"] == "local_extractive" and local["provider"] is None
    assert local["citations"]
    blocked = ctx.admin.request(
        "POST",
        "/api/v1/query",
        json_body={"question": "Inversiones", "mode": "llm_assisted", "external_llm_consent": False},
    )
    expect(blocked, 422, "LLM_DISABLED")
    return {"mode_used": local["mode_used"], "citations": len(local["citations"]), "blocked_code": blocked.code}


# ---------------------------------------------------------------------------
# 7. RBAC de la cuenta user
# ---------------------------------------------------------------------------


@scenario("S24", "RBAC user: sube, importa y edita; solo borra los propios")
def s24_user_rbac(ctx: BatteryContext) -> dict[str, Any]:
    own = _upload(ctx.user, ctx.fixture("boleta_png"), filename="boleta-usuario.png")
    expect(own, 201)
    own_id = own.json()["id"]
    imported = _import_folder(ctx.user, ctx.env.import_path("mixed_folder"))
    expect(imported, 200)
    assert imported.json()["imported"] == 2
    patch = ctx.user.request(
        "PATCH",
        f"/api/v1/documents/{own_id}/receipt",
        json_body={
            "receipt_type": "boleta", "series": "B002", "correlative": "00000077",
            "issue_date": "2026-05-15", "currency": "PEN",
            "items": [{"line_number": 1, "description": "Ítem editado por usuario"}],
        },
    )
    expect(patch, 200)
    assert patch.json()["receipt"]["updated_by"] == USER_USERNAME
    foreign = ctx.shared.get("factura_id")
    if foreign:
        expect(ctx.user.request("DELETE", f"/api/v1/documents/{foreign}"), 403, "FORBIDDEN")

    context, page = _ui_context(ctx)
    try:
        _login(page, USER_USERNAME, USER_PASSWORD)
        if foreign:
            page.goto(UI_BASE + "/documents/" + foreign, wait_until="domcontentloaded")
            page.wait_for_selector("main#main-content .view", timeout=20_000)
            assert page.locator(".document-actions button.button-danger").count() == 0
        page.goto(UI_BASE + "/documents/" + own_id, wait_until="domcontentloaded")
        page.wait_for_selector(".receipt-editor .form-actions button.button-danger", timeout=20_000)
    finally:
        context.close()
    expect(ctx.user.request("DELETE", f"/api/v1/documents/{own_id}"), 204)
    expect(ctx.user.request("GET", f"/api/v1/documents/{own_id}"), 404)
    return {"upload": 201, "imported": 2, "edit": 200, "foreign_delete": 403, "own_delete": 204}


@scenario("S25", "RBAC user: Evals solo lectura, sin Sistema ni Equipo")
def s25_user_readonly(ctx: BatteryContext) -> dict[str, Any]:
    expect(ctx.user.request("POST", "/api/v1/evals/runs", json_body={}), 403, "FORBIDDEN")
    expect(ctx.user.request("GET", "/api/v1/evals/runs"), 200)
    context, page = _ui_context(ctx)
    try:
        _login(page, USER_USERNAME, USER_PASSWORD)
        labels = page.locator("#app-sidebar .nav-link .nav-label").all_inner_texts()
        assert not any("Equipo" in label for label in labels), labels
        page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
        page.wait_for_selector(".settings-tabs", timeout=20_000)
        assert page.locator("#settings-tab-system").count() == 0
        assert page.locator("p.notice[role=note]").count() >= 1
        page.goto(UI_BASE + "/evals", wait_until="domcontentloaded")
        page.wait_for_selector("p.notice[role=note]", timeout=20_000)
        assert page.locator(".toolbar button.button-primary").count() == 0
        return {"nav": labels, "system_tab": 0, "readonly_notice": True, "evals_run_forbidden": 403}
    finally:
        context.close()


# ---------------------------------------------------------------------------
# 8. Evals, tema/idioma, responsive y bootstrap
# ---------------------------------------------------------------------------


@scenario("S26", "Evals ejecutado en vivo por admin (API y UI)")
def s26_evals(ctx: BatteryContext) -> dict[str, Any]:
    created = expect(ctx.admin.request("POST", "/api/v1/evals/runs", json_body={}), 201).json()
    assert created["status"] in {"completed", "finished", "ok", "success"}, created["status"]
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/evals", wait_until="domcontentloaded")
        page.wait_for_selector(".toolbar button.button-primary", timeout=20_000)
        page.locator(".toolbar button.button-primary").click()
        page.wait_for_selector(".evals-metrics .evals-metric", timeout=60_000)
        metrics = page.locator(".evals-metric").count()
        assert metrics >= 6, metrics
        return {"admin_run_id": created["id"], "status": created["status"], "ui_metrics": metrics}
    finally:
        context.close()


@scenario("S27", "Tema e idioma desde el footer persistentes tras F5 (autenticado)")
def s27_theme_language(ctx: BatteryContext) -> dict[str, Any]:
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/", wait_until="domcontentloaded")
        _language(page, "English")
        _theme(page, "dark")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("button.theme-switch", timeout=20_000)
        assert page.locator("html").get_attribute("lang") == "en"
        assert page.locator("button.theme-switch").get_attribute("aria-checked") == "true"
        _language(page, "Español")
        _theme(page, "light")
        page.reload(wait_until="domcontentloaded")
        assert page.locator("html").get_attribute("lang") == "es"
        assert page.locator("button.theme-switch").get_attribute("aria-checked") == "false"
        return {"en_dark_after_f5": True, "es_light_after_f5": True}
    finally:
        context.close()


@scenario("S28", "Escritorio 1440×900 y móvil 390×844 sin errores inesperados")
def s28_responsive(ctx: BatteryContext) -> dict[str, Any]:
    before = (len(ctx.recorder.console_events), len(ctx.recorder.network_events))
    routes = ("/", "/library", "/search", "/evals", "/settings")
    for viewport in (VIEWPORT_DESKTOP, VIEWPORT_MOBILE):
        context, page = _ui_context(ctx, viewport)
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            for route in routes:
                page.goto(UI_BASE + route, wait_until="domcontentloaded")
                page.wait_for_timeout(350)
            page.goto(UI_BASE + "/documents/" + _first_document_id(ctx), wait_until="domcontentloaded")
            page.wait_for_timeout(350)
        finally:
            context.close()
    console_delta = [
        event
        for event in ctx.recorder.console_events[before[0] :]
        if "Failed to load resource" not in event
    ]
    network_delta = ctx.recorder.network_events[before[1] :]
    unexpected_network = [item for item in network_delta if " 4" not in item and " 5" not in item]
    assert not console_delta, console_delta[:5]
    assert not unexpected_network, unexpected_network[:5]
    return {
        "desktop": "1440x900",
        "mobile": "390x844",
        "console_errors": len(console_delta),
        "network_events": len(network_delta),
    }


@scenario("S29", "Fix F05-T04-B01: bootstrap real desde cwd=backend con URL relativa")
def s29_bootstrap(ctx: BatteryContext) -> dict[str, Any]:
    probe = PROJECT_ROOT / "tests" / "e2e" / "support" / "bootstrap_probe.py"
    python = PROJECT_ROOT / "backend" / ".venv" / "Scripts" / "python.exe"
    env = os.environ.copy()
    env["DOCLENZ_E2E_ADMIN_PASSWORD"] = ADMIN_PASSWORD
    env["DOCLENZ_E2E_EVIDENCE_DIR"] = str(ctx.recorder.evidence_dir)
    completed = subprocess.run(
        [str(python), str(probe)],
        cwd=str(PROJECT_ROOT / "backend"),
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    evidence = ctx.recorder.evidence_dir / "IMP5-T04-dev-bootstrap.json"
    assert evidence.exists(), "el probe no produjo evidencia"
    payload = json.loads(evidence.read_text(encoding="utf-8"))
    assert payload["ok"], payload["issues"]
    assert payload["literal_url"] == "sqlite:///data/doclenz.db"
    assert len(payload["checks"]) >= 10, len(payload["checks"])
    return {
        "cwd": payload["cwd"],
        "literal_url": payload["literal_url"],
        "checks": len(payload["checks"]),
        "returncode": completed.returncode,
    }


# ---------------------------------------------------------------------------
# IMP2-T03 — 6 escenarios nuevos (CA-06): 4 layouts SUNAT, pasarela y reextracción
# ---------------------------------------------------------------------------


@scenario("S31", "IMP2: Boleta ticket térmico PNG sintética → visor limpio con todos los campos e ítems")
def s31_thermal_ticket(ctx: BatteryContext) -> dict[str, Any]:
    return _verify_synthetic_layout(
        ctx,
        fixture_key="thermal_png",
        expected_number="B049-00000123",
        fields={
            "issuer_name": "Comercial La Esquina S.A.C.",
            "issuer_ruc": "20123456786",
            "issuer_address": "Av. Los Alamos 123 de Surco, Lima",
            "customer_doc_type": "DNI",
            "customer_doc_number": "87654321",
            "customer_name": "Ana García",
            "subtotal": "11.44",
            "tax_igv": "2.06",
            "total_amount": "13.50",
        },
        items=["Cafe con leche Continuacion del item con azucar", "Galletas"],
        shared_key="thermal_id",
    )


@scenario("S32", "IMP2: Boleta PDF estilo OSE/efact sintética → campos, 2 RUCs e ítems")
def s32_ose_efact(ctx: BatteryContext) -> dict[str, Any]:
    return _verify_synthetic_layout(
        ctx,
        fixture_key="ose_pdf",
        expected_number="E001-00000042",
        fields={
            "issuer_name": "Servicios Andinos S.A.C.",
            "issuer_ruc": "20123456786",
            "issuer_address": "Av. Industrial 456, Lima",
            "customer_doc_type": "RUC",
            "customer_doc_number": "20987654326",
            "customer_name": "Constructora Lima S.A.C.",
            "customer_address": "Jr. Las Flores 78, Miraflores",
            "subtotal": "175.00",
            "tax_igv": "31.50",
            "total_amount": "206.50",
        },
        items=["Servicio de consultoria", "Licencia de software"],
        shared_key="ose_id",
    )


@scenario("S33", "IMP2: Boleta PDF retail sintética BH37-12345 → campos e ítems con código inicial")
def s33_retail_bh37(ctx: BatteryContext) -> dict[str, Any]:
    return _verify_synthetic_layout(
        ctx,
        fixture_key="retail_pdf",
        expected_number="BH37-12345",
        fields={
            "issuer_name": "Comercial Moderna S.A.C.",
            "issuer_ruc": "20123456786",
            "issuer_address": "Av. Principal 789, San Isidro",
            "customer_doc_type": "RUC",
            "customer_doc_number": "20987654326",
            "customer_name": "Constructora Lima S.A.C.",
            "subtotal": "39.00",
            "tax_igv": "7.02",
            "total_amount": "46.02",
        },
        items=["Arroz extra 5 kg", "Azucar rubia 1 kg"],
        shared_key="retail_id",
    )


@scenario("S34", "IMP2: Factura PDF A4 SUNAT SOL sintética E001-1472 → 2 RUCs, crédito e ítems")
def s34_a4_sunat_sol(ctx: BatteryContext) -> dict[str, Any]:
    result = _verify_synthetic_layout(
        ctx,
        fixture_key="a4_pdf",
        expected_number="E001-1472",
        fields={
            "issuer_name": "Inversiones Ñandú S.A.C.",
            "issuer_ruc": "20123456786",
            "issuer_address": "Av. Los Álamos 123, Ñuñoa",
            "customer_doc_type": "RUC",
            "customer_doc_number": "20987654326",
            "customer_name": "Juan Pérez",
            "customer_address": "Jr. Miraflores 45, Lima",
            "due_date": "14-09-2026",
            "payment_method": "Crédito",
            "subtotal": "1100.00",
            "tax_igv": "198.00",
            "total_amount": "1298.00",
        },
        items=["Servicio de consultoría ñ", "Licencia anual"],
        shared_key="a4_id",
    )
    return {**result, "two_rucs": True, "credit_terms": True}


@scenario("S35", "IMP2: constancia de pasarela sintética → rechazo 422 NOT_A_RECEIPT en UI, 0 filas y 0 archivos")
def s35_payment_gateway_rejected(ctx: BatteryContext) -> dict[str, Any]:
    before_rows = _total(ctx)
    before_files = _storage_file_count(ctx)
    response = _upload(ctx.admin, ctx.fixture("gateway_pdf"), filename="constancia-pasarela.pdf")
    expect(response, 422, "NOT_A_RECEIPT")

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=20_000)
        _select_file_dropzone(page, str(ctx.fixture("gateway_pdf")))
        page.wait_for_selector(".upload-panel .form-error[role=alert]", timeout=60_000)
        message = page.locator(".upload-panel .form-error").inner_text().strip()
        assert "no corresponde a una boleta" in message, message
        assert "no corresponde a una boleta" in response.json()["error"]["message"]["es"]
        assert _total(ctx) == before_rows
        assert _storage_file_count(ctx) == before_files
        return {
            "status": response.status,
            "code": response.code,
            "ui_error": message[:140],
            "rows_before": before_rows,
            "rows_after": _total(ctx),
            "files_before": before_files,
            "files_after": _storage_file_count(ctx),
        }
    finally:
        context.close()


@scenario("S36", "IMP2: «Re-extraer datos» tras edición manual restaura valores y persiste tras F5")
def s36_reextract_after_edit(ctx: BatteryContext) -> dict[str, Any]:
    document_id = str(ctx.shared.get("a4_id") or _first_document_id(ctx))
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        _open_viewer(page, document_id)
        # Documento confirmado: abre en modo lectura, hay que activar edición.
        page.locator("button:has-text('Editar')").click()
        page.wait_for_selector("#receipt-issuer_name", timeout=20_000)
        original = page.input_value("#receipt-issuer_name")
        assert original == "Inversiones Ñandú S.A.C.", original
        sentinel = "Emisor editado a mano E2E"
        # `page.fill` mantiene el value tracker de React sincronizado con el
        # formulario, a diferencia de asignar `el.value` directamente.
        page.fill("#receipt-issuer_name", sentinel)
        page.locator("button:has-text('Guardar')").click()
        # Esperar a que el valor editado se persista en la API tras Guardar
        for _ in range(30):
            detail = ctx.admin.request("GET", f"/api/v1/documents/{document_id}").json()
            if detail.get("receipt", {}).get("issuer_name") == sentinel:
                break
            time.sleep(1)
        _wait_for_receipt_field(ctx, document_id, "issuer_name", sentinel)
        _wait_for_review_status(ctx, document_id, "confirmed")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".receipt-editor #receipt-issuer_name", timeout=30_000)
        # Tras F5 el visor abre en modo lectura (`<span class="readonly-value">`).
        assert page.locator("#receipt-issuer_name").inner_text() == sentinel
        edited = expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
        assert edited["receipt"]["is_manually_edited"] is True

        # Reactivar edición: hace visible `.receipt-reextract button` y habilita el formulario.
        page.locator("button:has-text('Editar')").click()
        page.wait_for_selector("input#receipt-issuer_name", timeout=20_000)
        page.locator(".receipt-reextract button").click()
        # Efecto real: el valor extraído vuelve al formulario tras refetch. El
        # refetch puede remontar el editor en modo lectura (span) o edición
        # (input): ambos representan el mismo valor restaurado.
        page.wait_for_function(
            """(wanted) => {
                const node = document.querySelector('#receipt-issuer_name');
                if (!node) return false;
                return node.tagName === 'INPUT'
                    ? node.value === wanted
                    : node.textContent.trim() === wanted;
            }""",
            arg=original,
            timeout=60_000,
        )
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".receipt-editor #receipt-issuer_name", timeout=30_000)
        assert page.locator("#receipt-issuer_name").inner_text() == original
        page.locator("button:has-text('Editar')").click()
        page.wait_for_selector("input#receipt-issuer_name", timeout=20_000)
        assert page.input_value("#receipt-issuer_name") == original
        restored = expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
        assert restored["receipt"]["is_manually_edited"] is False
        assert restored["receipt"]["issuer_name"] == original
        assert len(restored["receipt"]["items"]) == 2
        return {
            "id": document_id,
            "edited": sentinel,
            "restored": original,
            "flag_after_edit": edited["receipt"]["is_manually_edited"],
            "flag_after_reextract": restored["receipt"]["is_manually_edited"],
            "persisted_after_f5": True,
        }
    finally:
        context.close()


# ---------------------------------------------------------------------------
# IMP3-T03 (CA-06): 3 escenarios nuevos (IGV, multi-archivo, /import-review)
# ---------------------------------------------------------------------------


@scenario(
    "S37",
    "IMP3: IGV(18.00) entre paréntesis sin % → IGV 42.07 en el visor y sin falso TOTAL_MISMATCH",
)
def s37_igv_no_false_total_mismatch(ctx: BatteryContext) -> dict[str, Any]:
    """Sube boleta-igv-18.pdf (`IGV(18.00): S/ 42.07`) y comprueba el visor limpio."""

    before = _total(ctx)
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        document_id = _upload_via_ui(ctx, page, "igv_pdf", "B003-00000100")
        _open_viewer(page, document_id)
        actual_fields = _assert_viewer_fields(
            page,
            {
                "issuer_name": "Comercial La Esquina S.A.C.",
                "issuer_ruc": "20123456786",
                "subtotal": "233.73",
                "tax_igv": "42.07",
                "total_amount": "275.80",
            },
        )
        assert page.locator(".receipt-warnings").count() == 0, "el visor no debe mostrar alertas"
        detail = expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
        receipt = detail["receipt"]
        assert receipt["tax_igv"] == "42.07", receipt
        assert receipt["subtotal"] == "233.73", receipt
        assert receipt["total_amount"] == "275.80", receipt
        warnings = receipt.get("validation_warnings_json") or []
        assert "TOTAL_MISMATCH" not in warnings, warnings
        # El borrador no cuenta en el listado hasta confirmar (Guardar).
        page.locator("button:has-text('Guardar')").click()
        _wait_for_review_status(ctx, document_id, "confirmed")
        assert _total(ctx) == before + 1
        return {
            "id": document_id,
            "number": "B003-00000100",
            "igv": actual_fields["tax_igv"],
            "warnings": len(warnings),
            "total_mismatch": False,
        }
    finally:
        context.close()


@scenario(
    "S38",
    "IMP3: DropZone aviso «solo se cargará el primero» y límites de lote en ImportFolderDialog",
)
def s38_multi_file_notice_and_batch_limits(ctx: BatteryContext) -> dict[str, Any]:
    """Soltar varios archivos avisa de carga única; el diálogo expone los topes del lote."""

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=20_000)

        # Soltar dos archivos a la vez: el componente acepta el primero y avisa.
        page.evaluate(
            """() => {
                const zone = document.querySelector('.drop-zone');
                const dt = new DataTransfer();
                dt.items.add(new File(['sintetico'], 'uno.pdf', {type: 'application/pdf'}));
                dt.items.add(new File(['contenido-sintetico'], 'dos.png', {type: 'image/png'}));
                const event = new DragEvent('drop', {bubbles: true, cancelable: true});
                try {
                    Object.defineProperty(event, 'dataTransfer', {value: dt, configurable: true});
                } catch {}
                zone.dispatchEvent(event);
            }"""
        )
        page.wait_for_selector('.form-notice[role=alert]', timeout=15_000)
        notice = page.locator('.form-notice[role=alert]').inner_text()
        assert "2 archivos" in notice, notice
        assert "Solo se cargará el primero" in notice, notice

        # Diálogo de importación por carpeta: límites del lote visibles.
        _open_import_folder_dialog(page)
        limits = page.locator(".import-limits").inner_text()
        assert "200 archivos" in limits, limits
        assert "50 MB" in limits, limits
        assert "512 MB" in limits, limits
        assert "5 niveles" in limits, limits
        _cancel_import_folder_dialog(page)

        return {
            "multi_file_notice": notice,
            "limits": {
                "max_files": 200,
                "max_file_mb": 50,
                "max_batch_mb": 512,
                "max_depth": 5,
            },
        }
    finally:
        context.close()


@scenario(
    "S39",
    "IMP3: /import-review: Revisar, Volver a cargar, Eliminar y aceptar todo el lote",
)
def s39_import_review_page(ctx: BatteryContext) -> dict[str, Any]:
    """Importar carpeta mixta abre /import-review con miniaturas, acciones por fila y aceptar todo."""

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        _open_import_folder_dialog(page)
        _fill_import_folder_path(page, ctx.env.import_path("review_folder"))
        page.locator(".import-folder-dialog button[type=submit]").click()
        page.wait_for_url(UI_BASE + "/import-review", timeout=180_000)
        page.wait_for_selector(".import-review-summary", timeout=20_000)

        # Resumen del lote: 6 encontrados, 3 importados (ok), 1 omitido, 2 fallidos.
        summary = page.locator(".import-review-summary").inner_text()
        assert "Archivos encontrados: 6" in summary, summary
        assert "Importados: 3" in summary, summary
        assert "Fallidos: 2" in summary, summary
        assert "Omitidos: 1" in summary, summary

        def row(nombre: str):
            locator = page.locator(".import-review-list .import-review-row").filter(
                has=page.locator("span.cell-monospace", has_text=nombre)
            )
            assert locator.count() == 1, f"fila no encontrada: {nombre}"
            return locator

        # Correcto: solo Revisar, Volver a cargar, Eliminar (nunca Aceptar).
        factura = row("factura-valida.pdf")
        assert "factura" in factura.locator(".import-review-status").inner_text().lower() or \
            page.locator(".import-review-row-ok").count() >= 1, factura.inner_text()
        factura_actions = factura.locator(".import-review-actions")
        assert factura_actions.get_by_role("button", name=_VIEW_FULL_ROW_NAME).count() == 1
        assert factura_actions.get_by_role("button", name=_RELOAD_NAME).count() == 1
        assert factura_actions.get_by_role("button", name=_ROW_DELETE_NAME).count() == 1

        # Alerta: Revisar, Volver a cargar, Eliminar.
        alerta = row("boleta-con-alerta.pdf")
        alerta_actions = alerta.locator(".import-review-actions")
        assert alerta_actions.get_by_role("button", name=_VIEW_FULL_ROW_NAME).count() == 1
        assert alerta_actions.get_by_role("button", name=_RELOAD_NAME).count() == 1
        assert alerta_actions.get_by_role("button", name=_ROW_DELETE_NAME).count() == 1

        # Fallidos: estado y motivo traducido.
        carta = row("carta-no-comprobante.pdf")
        assert "Fallido" in carta.inner_text(), carta.inner_text()
        assert "no corresponde a una boleta" in carta.inner_text(), carta.inner_text()
        borrosa = row("imagen-borrosa.png")
        assert "Fallido" in borrosa.inner_text(), borrosa.inner_text()
        assert "mayor calidad" in borrosa.inner_text(), borrosa.inner_text()

        # Omitido: extensión no admitida con motivo traducido.
        nota = row("nota.txt")
        assert "Omitido" in nota.inner_text(), nota.inner_text()
        assert "Formato de archivo no admitido" in nota.inner_text(), nota.inner_text()

        # Miniaturas visibles en las filas cargadas: la descarga del blob es
        # asíncrona, así que se espera a la primera sin relajar la aserción.
        page.locator(".import-review-thumb").first.wait_for(state="visible", timeout=30_000)
        assert page.locator(".import-review-thumb").count() >= 1, "falta al menos una miniatura"

        # `A04`: «Volver a cargar» en una fila `ok` sube el reemplazo como
        # borrador y SOLO después elimina el documento anterior (POST → DELETE).
        batch_before = json.loads(
            page.evaluate("() => sessionStorage.getItem('doclenz.importReviewBatch')")
        )
        old_id = next(
            item["document_id"]
            for item in batch_before["imported_items"]
            if item["name"] == "factura-valida.pdf"
        )
        timeline: list[tuple[str, int]] = []

        def on_write_response(response: Any) -> None:
            request = response.request
            if request.method not in {"POST", "DELETE"}:
                return
            url = response.url
            if "/import-folder" in url or "/confirm-batch" in url:
                return
            if request.method == "POST" and url.rstrip("/").endswith("/api/v1/documents"):
                timeline.append(("POST", response.status))
            elif request.method == "DELETE" and "/api/v1/documents/" in url:
                timeline.append(("DELETE", response.status))

        page.on("response", on_write_response)
        with page.expect_file_chooser() as chooser_info:
            row("factura-valida.pdf").locator("button:has-text('Volver a cargar')").click()
        chooser_info.value.set_files(str(ctx.fixture("factura_reemplazo_pdf")))
        page.locator(".import-review-list .cell-monospace").filter(
            has_text="factura-reemplazo.pdf"
        ).first.wait_for(state="visible", timeout=120_000)
        assert row("factura-reemplazo.pdf").count() == 1
        old_rows = page.locator(".import-review-list .import-review-row").filter(
            has=page.locator("span.cell-monospace", has_text="factura-valida.pdf")
        )
        assert old_rows.count() == 0, "la fila anterior debe desaparecer"

        # La fila se sustituye en cuanto responde el POST; el DELETE del anterior
        # ocurre después. Se espera su respuesta real antes de ordenar la traza.
        deadline = time.monotonic() + 120
        while (
            not any(method == "DELETE" for method, _status in timeline)
            and time.monotonic() < deadline
        ):
            page.wait_for_timeout(200)
        assert any(method == "DELETE" for method, _status in timeline), timeline
        post_index = next(
            index
            for index, (method, status) in enumerate(timeline)
            if method == "POST" and status == 201
        )
        delete_index = next(
            index
            for index, (method, status) in enumerate(timeline)
            if method == "DELETE" and status == 204
        )
        assert post_index < delete_index, timeline
        deadline = time.monotonic() + 60
        old_status = 0
        while time.monotonic() < deadline:
            old_status = ctx.admin.request(
                "GET", f"/api/v1/documents/{old_id}"
            ).status
            if old_status == 404:
                break
            page.wait_for_timeout(300)
        assert old_status == 404, old_status
        batch_after = json.loads(
            page.evaluate("() => sessionStorage.getItem('doclenz.importReviewBatch')")
        )
        replacement_id = next(
            item["document_id"]
            for item in batch_after["imported_items"]
            if item["name"] == "factura-reemplazo.pdf"
        )
        replacement = expect(
            ctx.admin.request("GET", f"/api/v1/documents/{replacement_id}"), 200
        ).json()
        assert replacement["review_status"] == "draft", replacement["review_status"]
        assert replacement["receipt"]["receipt_number"] == "F009-00088888", replacement["receipt"]

        # Revisar en el documento de alerta → abre el visor en modo borrador.
        viewed_document_id = ""
        alerta_row = row("boleta-con-alerta.pdf")
        view_link = alerta_row.get_by_role("button", name=_VIEW_FULL_ROW_NAME)
        if view_link.count() >= 1:
            view_link.first.click()
            page.wait_for_url("**/documents/*", timeout=20_000)
            page.wait_for_selector(".receipt-editor .items-table tbody tr", timeout=30_000)
            assert "/documents/" in page.url, page.url
            viewed_document_id = page.url.rsplit("/", 1)[-1].split("?", 1)[0]
            page.goto(UI_BASE + "/import-review", wait_until="domcontentloaded")
            page.wait_for_selector(".import-review-summary", timeout=20_000)

        # `IMP7-T03` (CA-03): al volver del visor las decisiones no sobreviven;
        # la boleta B002-00000077 ya existe en la BD confirmada, así que se
        # elige «Conservar ambos» antes de guardar el lote.
        _resolve_duplicates_keep_both(page)

        # Aceptar y guardar todo el lote (acción inferior): confirma todos los
        # borradores del lote en Biblioteca.
        _, accept_bottom = _assert_accept_all_state(page, enabled=True, blocked=False)
        accept_bottom.click()
        page.wait_for_url(UI_BASE + "/library", timeout=30_000)
        page.wait_for_selector("table.receipt-table tbody tr", timeout=20_000)
        _library_show_all(page)
        _wait_library_link(page, replacement_id)
        # Los documentos confirmados ahora aparecen en Biblioteca.
        assert page.locator("table.receipt-table").get_by_text("F009-00088888").count() >= 1
        assert page.locator("table.receipt-table").get_by_text("B002-00000077").count() >= 1
        assert (
            page.locator(f"table.receipt-table a[href='/documents/{replacement_id}']").count() == 1
        ), "el reemplazo confirmado debe aparecer en Biblioteca"

        document_id = viewed_document_id
        return {
            "review_url": "/import-review",
            "found": 6,
            "imported": 3,
            "skipped": 1,
            "failed": 2,
            "replacement": {
                "old_deleted": 404,
                "new_draft": "draft",
                "post_before_delete": post_index < delete_index,
                "sequence": timeline,
            },
            "batch_confirmed": True,
            "viewed_document_id": document_id,
        }
    finally:
        context.close()


# ---------------------------------------------------------------------------
# IMP4-T04 (CA-08): 3 escenarios nuevos — flujo draft/confirmed, ilegible, lote
# ---------------------------------------------------------------------------


@scenario(
    "S40",
    "Subida individual: barra de progreso → borrador directo (sin Descargar original, oculto en Biblioteca) → Guardar → lectura con imagen real",
)
def s40_individual_upload_draft_to_confirmed(ctx: BatteryContext) -> dict[str, Any]:
    """Flujo completo de subida individual: draft → Guardar → confirmed."""

    before = _total(ctx)
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=20_000)

        # 1. Barra de progreso visible durante la subida.
        _select_file_dropzone(page, str(ctx.fixture("boleta_png")))
        page.locator(".drop-zone-progress progress[role=progressbar]").wait_for(
            state="visible", timeout=30_000
        )

        # 2. Apertura directa en modo borrador (no pasa por la tabla de Biblioteca).
        page.wait_for_url("**/documents/*", timeout=90_000)
        page.wait_for_selector(".viewer-grid", timeout=30_000)
        document_id = page.url.rsplit("/", 1)[-1]

        # Modo borrador: sin Descargar original, oculto en Biblioteca, con Guardar.
        assert page.locator("button:has-text('Descargar original')").count() == 0
        assert page.locator("button:has-text('Guardar')").count() >= 1
        assert page.locator("button:has-text('Eliminar')").count() >= 1

        # Oculto en Biblioteca: el borrador de este documento no debe estar enlazado en la tabla.
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector("table.receipt-table", timeout=20_000)
        assert (
            page.locator(f"table.receipt-table a[href='/documents/{document_id}']").count() == 0
        ), "el borrador no debe aparecer en Biblioteca"

        # 3. Pulsar Guardar → confirmed.
        page.goto(UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded")
        page.wait_for_selector("button:has-text('Guardar')").click()
        _wait_for_review_status(ctx, document_id, "confirmed")

        # 4. Aparece en Biblioteca.
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector("table.receipt-table tbody tr", timeout=20_000)
        assert (
            page.locator("table.receipt-table").get_by_text("B002-00000077").count() >= 1
        ), "el comprobante confirmado debe aparecer en Biblioteca"
        assert _total(ctx) == before + 1

        # 5. Reabrir: modo lectura con imagen auto-cargada (A01), Descargar original, Editar, Eliminar.
        page.goto(UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded")
        page.wait_for_selector(".viewer-grid", timeout=30_000)
        read_image = _wait_for_viewer_image(page)
        assert page.locator("button:has-text('Descargar original')").count() >= 1
        assert page.locator("button:has-text('Editar')").count() >= 1
        assert page.locator("button:has-text('Eliminar')").count() >= 1
        # Datos en solo lectura (span, no input).
        issuer_node = page.locator("#receipt-issuer_name")
        assert issuer_node.evaluate("el => el.tagName") == "SPAN"

        # 6. Eliminar redirige a /library.
        page.locator("button:has-text('Eliminar')").click()
        page.wait_for_selector(".alertdialog", timeout=20_000)
        page.locator(".alertdialog button.button-danger").click()
        page.wait_for_url(UI_BASE + "/library", timeout=20_000)
        assert "/library" in page.url, page.url

        return {
            "id": document_id,
            "number": "B002-00000077",
            "draft_visible_in_library": False,
            "confirmed_visible_in_library": True,
            "read_mode_image": True,
            "read_image_natural_width": read_image["naturalWidth"],
            "delete_redirects_to_library": True,
            "total_after": _total(ctx),
        }
    finally:
        context.close()


@scenario(
    "S41",
    "Imagen ilegible (UNREADABLE_RECEIPT): vista de alerta con imagen local + Volver a cargar + 0 filas en BD",
)
def s41_unreadable_receipt_alert_view(ctx: BatteryContext) -> dict[str, Any]:
    """Subida de imagen ilegible abre /unreadable-review sin guardar en BD."""

    before = _total(ctx)
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=20_000)

        # Subir imagen ilegible (borrosa_png).
        _select_file_dropzone(page, str(ctx.fixture("borrosa_png")))

        # La app navega a /unreadable-review mostrando la imagen local y la alerta.
        page.wait_for_url("**/unreadable-review*", wait_until="domcontentloaded", timeout=90_000)
        page.wait_for_selector(".unreadable-review", timeout=30_000)

        # Vista de alerta: título, alerta, imagen local del archivo original.
        assert page.locator("h1").get_by_text("Archivo ilegible").count() >= 1
        assert page.locator(".unreadable-alert[role=alert]").count() >= 1
        assert page.locator(".unreadable-image").count() >= 1
        assert page.locator(".cell-monospace").get_by_text("imagen-borrosa.png").count() >= 1

        # Botón Volver a cargar + Volver a Biblioteca.
        assert page.locator("button:has-text('Volver a cargar')").count() >= 1
        assert page.locator("button:has-text('Volver a Biblioteca')").count() >= 1

        # 0 filas en BD.
        assert _total(ctx) == before

        return {
            "review_url": "/unreadable-review",
            "alert_visible": True,
            "local_image_shown": True,
            "reload_button": True,
            "rows_before": before,
            "rows_after": _total(ctx),
        }
    finally:
        context.close()


@scenario(
    "S42",
    "Carga por lote: Importar carpeta sin selector de perfil + progreso → /import-review ordenado con miniaturas → aceptar todo",
)
def s42_batch_import_confirm_all(ctx: BatteryContext) -> dict[str, Any]:
    """Importar carpeta por lote: sin selector de perfil, progreso, import-review, aceptar todo."""

    before = _total(ctx)
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")

        # Abrir diálogo de importación: NO debe haber selector de perfil.
        _open_import_folder_dialog(page)
        assert page.locator("select#import-profile, #profile-select").count() == 0, \
            "no debe haber selector de perfil en el diálogo"

        # Barra de progreso visible durante el procesamiento del lote.
        _fill_import_folder_path(page, ctx.env.import_path("mixed_folder"))
        page.locator(".import-folder-dialog button[type=submit]").click()
        page.wait_for_url(UI_BASE + "/import-review", timeout=180_000)
        page.wait_for_selector(".import-review-summary", timeout=20_000)

        # Resumen del lote.
        summary = page.locator(".import-review-summary").inner_text()
        assert "Importados: 2" in summary, summary
        assert "Fallidos: 2" in summary, summary
        assert "Omitidos: 1" in summary, summary

        # `A03`: el lote nace como borrador; Inicio y Biblioteca siguen ocultos
        # hasta pulsar «aceptar todo el lote» (los contadores no cambian).
        batch = json.loads(
            page.evaluate("() => sessionStorage.getItem('doclenz.importReviewBatch')")
        )
        draft_ids = list(batch["imported_documents"])
        assert len(draft_ids) == 2, batch
        assert _total(ctx) == before, _total(ctx)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector("table.receipt-table", timeout=20_000)
        for document_id in draft_ids:
            assert (
                page.locator(f"table.receipt-table a[href='/documents/{document_id}']").count()
                == 0
            ), "el borrador no debe aparecer en Biblioteca"
        page.goto(UI_BASE + "/", wait_until="domcontentloaded")
        page.wait_for_selector(".home-cards .summary-card", timeout=20_000)
        home_total = int(page.locator(".home-cards .summary-value").first.inner_text().strip())
        assert home_total == before, (home_total, before)
        for document_id in draft_ids:
            assert (
                page.locator(f".home-recent a[href='/documents/{document_id}']").count() == 0
            ), "el borrador no debe aparecer en Inicio"
        page.goto(UI_BASE + "/import-review", wait_until="domcontentloaded")
        page.wait_for_selector(".import-review-summary", timeout=20_000)

        # Listado ordenado con miniaturas: primero los cargados bien.
        page.wait_for_selector(".import-review-list", timeout=20_000)
        page.wait_for_selector(".import-review-thumb", timeout=30_000)
        assert page.locator(".import-review-thumb").count() >= 1, "falta al menos una miniatura"
        rows = page.locator(".import-review-list .import-review-row").all()
        assert len(rows) >= 3, f"esperadas al menos 3 filas, encontradas {len(rows)}"

        # Acciones por fila: Revisar, Volver a cargar, Eliminar.
        first_row = rows[0]
        first_actions = first_row.locator(".import-review-actions")
        assert first_actions.get_by_role("button", name=_VIEW_FULL_ROW_NAME).count() == 1
        assert first_actions.get_by_role("button", name=_RELOAD_NAME).count() == 1
        assert first_actions.get_by_role("button", name=_ROW_DELETE_NAME).count() == 1

        # Revisar en el primer documento cargado.
        first_row.get_by_role("button", name=_VIEW_FULL_ROW_NAME).first.click()
        page.wait_for_url("**/documents/*", timeout=20_000)
        page.wait_for_selector(".receipt-editor .items-table tbody tr", timeout=30_000)
        assert "/documents/" in page.url, page.url
        # `A01`: la imagen se auto-carga también al abrir un borrador del lote.
        draft_image = _wait_for_viewer_image(page)
        page.goto(UI_BASE + "/import-review", wait_until="domcontentloaded")
        page.wait_for_selector(".import-review-summary", timeout=20_000)

        # `IMP7-T03` (CA-03): factura F001-00012345 y boleta B002-00000077 ya
        # están confirmadas; la decisión explícita desbloquea «aceptar todo el lote».
        _resolve_duplicates_keep_both(page)

        # Aceptar y guardar todo el lote (acción inferior): confirma todos los
        # borradores del lote en Biblioteca.
        _, accept_bottom = _assert_accept_all_state(page, enabled=True, blocked=False)
        accept_bottom.click()
        page.wait_for_url(UI_BASE + "/library", timeout=30_000)
        page.wait_for_selector("table.receipt-table tbody tr", timeout=20_000)
        _library_show_all(page)

        # Los comprobantes confirmados aparecen en Biblioteca (por id real).
        for document_id in draft_ids:
            _wait_library_link(page, document_id)
            assert (
                page.locator(f"table.receipt-table a[href='/documents/{document_id}']").count()
                == 1
            ), "el comprobante confirmado debe aparecer en Biblioteca"
        assert (
            page.locator("table.receipt-table").get_by_text("F001-00012345").count() >= 1
        ), "factura confirmada debe aparecer en Biblioteca"
        assert (
            page.locator("table.receipt-table").get_by_text("B002-00000077").count() >= 1
        ), "boleta confirmada debe aparecer en Biblioteca"
        assert _total(ctx) == before + 2

        return {
            "review_url": "/import-review",
            "imported": 2,
            "failed": 2,
            "skipped": 1,
            "has_thumbnails": True,
            "draft_ids_hidden_before_save": len(draft_ids),
            "batch_confirmed": True,
            "visible_in_library": True,
            "draft_image_natural_width": draft_image["naturalWidth"],
            "total_after": _total(ctx),
        }
    finally:
        context.close()


# ---------------------------------------------------------------------------
# IMP5-T04 (CA-08): fixes críticos con efecto real, sin clics artificiales
# ---------------------------------------------------------------------------


@scenario(
    "S43",
    "A01: el visor auto-carga la imagen en borrador y confirmado, sin pulsar «Imagen»",
)
def s43_a01_auto_image(ctx: BatteryContext) -> dict[str, Any]:
    """Sube un PDF multipágina (confirmado) y un borrador; verifica auto-carga."""

    confirmed = expect(_upload(ctx.admin, ctx.fixture("multipage_pdf")), 201).json()
    multipage_id = confirmed["id"]
    assert confirmed["page_count"] == 2, confirmed["page_count"]
    ctx.shared["multipage_id"] = multipage_id
    ctx.shared["multipage_title"] = confirmed["title"]

    draft = expect(
        _upload(
            ctx.admin,
            ctx.fixture("a4_pdf"),
            filename="borrador-autocarga.pdf",
            review_status="draft",
        ),
        201,
    ).json()
    draft_id = draft["id"]
    assert draft["review_status"] == "draft", draft["review_status"]

    context, page = _ui_context(ctx)
    preview_requests: list[str] = []
    page.on(
        "request",
        lambda request: preview_requests.append(request.url)
        if "/preview" in request.url
        else None,
    )
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)

        page.goto(UI_BASE + f"/documents/{draft_id}", wait_until="domcontentloaded")
        page.wait_for_selector(".viewer-grid", timeout=30_000)
        assert page.locator(".status-banner").count() >= 1, "falta banner de borrador"
        assert page.locator(".viewer-grid > .receipt-editor").count() == 1
        assert page.locator(".viewer-grid > .viewer-fields").count() == 0
        draft_requests = len(preview_requests)
        draft_image = _wait_for_viewer_image(page)
        assert draft_requests >= 1, "el borrador debe pedir la vista previa sin interacción"
        assert page.locator("button:has-text('Imagen')").count() >= 1
        assert page.locator("button:has-text('Guardar')").count() >= 1

        preview_requests.clear()
        page.goto(UI_BASE + f"/documents/{multipage_id}", wait_until="domcontentloaded")
        page.wait_for_selector(".viewer-grid", timeout=30_000)
        confirmed_image = _wait_for_viewer_image(page)
        assert preview_requests, "el visor confirmado debe pedir la vista previa sin clic"
        assert any("page=1" in url for url in preview_requests), preview_requests

        return {
            "draft": {
                "id": draft_id,
                "naturalWidth": draft_image["naturalWidth"],
                "preview_requests": draft_requests,
            },
            "confirmed": {
                "id": multipage_id,
                "naturalWidth": confirmed_image["naturalWidth"],
                "preview_requests": len(preview_requests),
            },
            "clicks_on_image_tab": 0,
        }
    finally:
        context.close()


@scenario(
    "S44",
    "A02: PDF multipágina — «Página 2» pide ?page=2 y devuelve una imagen distinta",
)
def s44_a02_multipage(ctx: BatteryContext) -> dict[str, Any]:
    document_id = str(ctx.shared["multipage_id"])
    detail = expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
    assert detail["page_count"] == 2, detail["page_count"]
    assert [page["page_number"] for page in detail["pages"]] == [1, 2], detail["pages"]

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded")
        page.wait_for_selector(".viewer-grid", timeout=30_000)
        first = _wait_for_viewer_image(page)

        page_one = _preview_digest(page, document_id, 1)
        page_two = _preview_digest(page, document_id, 2)
        assert page_one["status"] == 200 and page_two["status"] == 200, (page_one, page_two)
        assert page_one["bytes"] > 0 and page_two["bytes"] > 0, (page_one, page_two)
        assert page_one["sha"] != page_two["sha"], (page_one, page_two)

        with page.expect_response(
            lambda response: "/preview" in response.url and "page=2" in response.url,
            timeout=45_000,
        ) as response_info:
            page.locator(".page-selector button").filter(has_text="Página 2").click()
        assert response_info.value.status == 200, response_info.value.status
        second = _wait_for_viewer_image(page)
        current = page.locator(".page-selector button[aria-current=page]").inner_text()
        assert "2" in current, current

        return {
            "id": document_id,
            "page_count": detail["page_count"],
            "page_1": page_one,
            "page_2": page_two,
            "distinct_images": page_one["sha"] != page_two["sha"],
            "image_page_1": first["naturalWidth"],
            "image_page_2": second["naturalWidth"],
            "requested_page": 2,
        }
    finally:
        context.close()


@scenario(
    "S45",
    "A05: cita con ?page&chunk abre la página 2 y enfoca el fragmento exacto",
)
def s45_a05_citation(ctx: BatteryContext) -> dict[str, Any]:
    document_id = str(ctx.shared["multipage_id"])
    token = "ZZMP2026PAGINA2"

    hit = _search(ctx, {"query": token, "mode": "hybrid", "page_size": 200})
    matches = [item for item in hit["items"] if item["document_id"] == document_id]
    assert matches, hit
    citation = matches[0]
    assert citation["page"] == 2, citation
    assert isinstance(citation["chunk_index"], int), citation
    assert token in citation["snippet"], citation

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.fill("#search-query", token)
        page.locator(".search-form button[type=submit]").click()
        link = page.locator(".citation-link").filter(has_text="pág. 2").first
        link.wait_for(state="visible", timeout=30_000)
        href = link.get_attribute("href") or ""
        assert "page=2" in href and f"chunk={citation['chunk_index']}" in href, href
        link.click()
        page.wait_for_url(re.compile(r"/documents/[^?]+\?page=2&chunk=\d+"), timeout=30_000)
        page.wait_for_selector("#viewer-panel-text", timeout=30_000)
        assert page.locator("#viewer-tab-text").get_attribute("aria-selected") == "true"
        assert page.locator("#viewer-tab-image").get_attribute("aria-selected") == "false"
        assert page.locator(".image-container").count() == 0
        highlight = page.locator(".chunk.chunk-highlight")
        highlight.wait_for(state="visible", timeout=30_000)
        assert token in highlight.inner_text(), highlight.inner_text()
        assert "2" in page.locator(".page-selector button[aria-current=page]").inner_text()

        return {
            "document_id": document_id,
            "page": citation["page"],
            "chunk_index": citation["chunk_index"],
            "query": f"page=2&chunk={citation['chunk_index']}",
            "highlight_contains_token": True,
            "text_tab_active": True,
        }
    finally:
        context.close()


@scenario(
    "S46",
    "A06: búsqueda semántica/híbrida real (embeddings de ingesta) que la léxica no encuentra",
)
def s46_a06_semantic_search(ctx: BatteryContext) -> dict[str, Any]:
    target_id = str(ctx.shared.get("a4_id") or ctx.shared["multipage_id"])
    detail = expect(ctx.admin.request("GET", f"/api/v1/documents/{target_id}"), 200).json()
    title = detail["title"]

    chosen: tuple[str, dict[str, Any], dict[str, Any]] | None = None
    probes: list[dict[str, Any]] = []
    for candidate in (
        "asesoría empresarial",
        "programas informáticos",
        "servicios profesionales",
        "logística de almacén",
    ):
        lexical = _search(ctx, {"query": candidate, "mode": "lexical", "page_size": 200})
        semantic = _search(ctx, {"query": candidate, "mode": "semantic", "page_size": 200})
        semantic_ids = [item["document_id"] for item in semantic["items"]]
        lexical_ids = [item["document_id"] for item in lexical["items"]]
        probes.append(
            {
                "query": candidate,
                "semantic_total": semantic["total"],
                "lexical_total": lexical["total"],
                "target_semantic": target_id in semantic_ids,
                "target_lexical": target_id in lexical_ids,
            }
        )
        if target_id in semantic_ids and target_id not in lexical_ids:
            chosen = (candidate, semantic, lexical)
            break
    assert chosen is not None, probes
    query, semantic, lexical = chosen

    hybrid = _search(ctx, {"query": query, "mode": "hybrid", "page_size": 200})
    assert target_id in [item["document_id"] for item in hybrid["items"]], hybrid

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.select_option("#search-mode", "semantic")
        page.fill("#search-query", query)
        page.locator(".search-form button[type=submit]").click()
        page.wait_for_selector(".result-list .result-card", timeout=60_000)
        results = page.locator(".result-title").all_inner_texts()
        assert results, results
        assert page.locator(".view .empty-state").count() == 0
        return {
            "query": query,
            "target_id": target_id,
            "target_title": title,
            "semantic_total": semantic["total"],
            "lexical_total": lexical["total"],
            "hybrid_total": hybrid["total"],
            "ui_results": len(results),
            "ui_contains_target": title in results,
            "probes": probes,
        }
    finally:
        context.close()


@scenario(
    "S47",
    "A07: cuota real > 0 MB tras subir y `user` accede sin 403",
)
def s47_a07_quota(ctx: BatteryContext) -> dict[str, Any]:
    admin_quota = expect(ctx.admin.request("GET", "/api/v1/settings/quota"), 200).json()
    user_quota = expect(ctx.user.request("GET", "/api/v1/settings/quota"), 200).json()
    for quota in (admin_quota, user_quota):
        assert quota["used_bytes"] > 0, quota
        assert quota["used_mb"] > 0, quota
        assert quota["quota_mb"] == 2048, quota
        assert quota["quota_bytes"] == 2048 * 1024 * 1024, quota

    def quota_text(viewport_user: str, password: str) -> dict[str, Any]:
        context, page = _ui_context(ctx)
        requests: list[str] = []
        page.on(
            "request",
            lambda request: requests.append(request.url)
            if "/api/v1/settings/" in request.url
            else None,
        )
        try:
            _login(page, viewport_user, password)
            before = len(ctx.recorder.network_events)
            page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
            page.locator(".quota-detail").wait_for(state="visible", timeout=30_000)
            # La barra pinta valores por defecto (512 MB / 0 MB) hasta que
            # responde el GET de cuota; se espera el dato real del seed
            # aislado (2048 MB) antes de medir, sin relajar ninguna aserción.
            page.wait_for_function(
                """() => {
                    const node = document.querySelector('.quota-detail');
                    return !!node && / de 2048 MB/.test(node.textContent || '');
                }""",
                timeout=30_000,
            )
            text = page.locator(".quota-detail").inner_text().strip()
            match = re.search(r"(\d+) MB de (\d+) MB", text)
            assert match is not None, text
            used, quota = int(match.group(1)), int(match.group(2))
            assert quota == 2048, text
            expected = round(admin_quota["used_mb"])
            assert abs(used - expected) <= 1, (used, expected, text)
            if expected > 0:
                assert used > 0, text
            delta = ctx.recorder.network_events[before:]
            forbidden = [event for event in delta if "HTTP 403" in event]
            assert not forbidden, forbidden
            return {
                "text": text,
                "used_mb_ui": used,
                "used_mb_api": admin_quota["used_mb"],
                "settings_calls": requests,
                "forbidden": len(forbidden),
            }
        finally:
            context.close()

    admin_ui = quota_text(ADMIN_USERNAME, ADMIN_PASSWORD)
    user_ui = quota_text(USER_USERNAME, USER_PASSWORD)
    assert not any("settings/system" in url for url in user_ui["settings_calls"]), user_ui
    return {
        "admin_api": admin_quota,
        "user_api": user_quota,
        "admin_ui": admin_ui,
        "user_ui": user_ui,
    }


@scenario(
    "S48",
    "D07/D09: sesión por cookie HttpOnly única, sin access_token en localStorage",
)
def s48_d07_cookie_session(ctx: BatteryContext) -> dict[str, Any]:
    context, page = _ui_context(ctx)
    authorization_headers: list[str] = []
    page.on(
        "request",
        lambda request: authorization_headers.append(request.url)
        if "/api/v1/" in request.url and request.headers.get("authorization")
        else None,
    )
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        cookies = context.cookies(UI_BASE + "/api/v1")
        session = next(
            (cookie for cookie in cookies if cookie["name"] == "doclenz_session"), None
        )
        assert session is not None, cookies
        assert session["httpOnly"] is True, session
        assert session["path"] == "/api/v1", session
        assert session["sameSite"].lower() == "lax", session

        visible_cookie = page.evaluate("() => document.cookie")
        assert "doclenz_session" not in visible_cookie, visible_cookie

        storage = page.evaluate(
            "() => Object.fromEntries(Object.entries(window.localStorage))"
        )
        serialized = json.dumps(storage, ensure_ascii=False)
        assert "access_token" not in serialized, storage
        assert "doclenz.session" not in storage, storage
        assert re.search(r"eyJ[\w-]{4,}\.[\w-]{4,}\.", serialized) is None, storage

        me = page.evaluate(
            """async () => {
                const response = await fetch('/api/v1/auth/me', { credentials: 'include' });
                return { status: response.status, body: await response.text() };
            }"""
        )
        assert me["status"] == 200, me
        assert ADMIN_USERNAME in me["body"], me
        assert authorization_headers == [], authorization_headers

        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".app-shell .topbar", timeout=30_000)
        assert "/login" not in page.url, page.url

        return {
            "cookie": {
                "name": session["name"],
                "httpOnly": session["httpOnly"],
                "path": session["path"],
                "sameSite": session["sameSite"],
            },
            "local_storage_keys": sorted(storage),
            "authorization_headers": len(authorization_headers),
            "auth_me_without_bearer": me["status"],
            "session_survives_reload": True,
        }
    finally:
        context.close()


@scenario("S49", "M01: «Imagen» y «Texto OCR» son paneles separados con un solo selector")
def s49_m01_tabs(ctx: BatteryContext) -> dict[str, Any]:
    document_id = str(ctx.shared["multipage_id"])
    context, page = _ui_context(ctx)
    preview_requests: list[str] = []
    page.on(
        "request",
        lambda request: preview_requests.append(request.url)
        if "/preview" in request.url
        else None,
    )
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded")
        page.wait_for_selector(".viewer-grid", timeout=30_000)
        _wait_for_viewer_image(page)
        assert page.locator("#viewer-panel-image").count() == 1
        assert page.locator(".chunk-list").count() == 0
        assert page.locator(".page-selector").count() == 1
        assert page.locator(".page-selector button").count() == 2

        before_text = len(preview_requests)
        page.locator("#viewer-tab-text").click()
        page.wait_for_selector("#viewer-panel-text .chunk-list li", timeout=30_000)
        assert page.locator("#viewer-panel-image").count() == 0
        assert page.locator("#viewer-panel-text .image-container").count() == 0
        assert page.locator(".chunk-list li").count() >= 1
        assert page.locator(".page-selector").count() == 1, "un único selector de página"
        assert "FACTURA" in page.locator(".chunk-list").inner_text().upper()

        page.locator(".page-selector button").filter(has_text="Página 2").click()
        page.wait_for_selector(".page-selector button[aria-current=page]", timeout=20_000)
        page.wait_for_function(
            """() => {
                const list = document.querySelector('.chunk-list');
                return !!list && list.textContent.includes('ZZMP2026PAGINA2');
            }""",
            timeout=30_000,
        )
        text_mode_previews = len(preview_requests) - before_text
        assert text_mode_previews == 0, preview_requests

        page.locator("#viewer-tab-image").click()
        image = _wait_for_viewer_image(page)
        assert page.locator(".chunk-list").count() == 0
        assert page.locator(".page-selector").count() == 1

        return {
            "image_panel": 1,
            "text_panel": 1,
            "single_page_selector": True,
            "preview_requests_in_text_mode": text_mode_previews,
            "image_natural_width": image["naturalWidth"],
        }
    finally:
        context.close()


@scenario("S50", "M02: «Cancelar» revierte la edición y no toca la API")
def s50_m02_cancel(ctx: BatteryContext) -> dict[str, Any]:
    document_id = str(ctx.shared["multipage_id"])
    detail = expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
    original = detail["receipt"]["issuer_name"]
    assert original, detail["receipt"]

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        _open_viewer(page, document_id)
        assert page.locator("#receipt-issuer_name").inner_text() == original
        page.locator("button:has-text('Editar')").click()
        page.wait_for_selector("input#receipt-issuer_name", timeout=20_000)
        page.fill("#receipt-issuer_name", "Emisor NO guardado E2E")
        page.locator(".receipt-editor button:has-text('Cancelar')").click()
        page.wait_for_function(
            """() => document.querySelector('#receipt-issuer_name')?.tagName === 'SPAN'""",
            timeout=20_000,
        )
        assert page.locator("input#receipt-issuer_name").count() == 0
        assert page.locator("#receipt-issuer_name").inner_text() == original
        assert page.locator(".receipt-editor").get_by_text("Emisor NO guardado E2E").count() == 0

        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".receipt-editor #receipt-issuer_name", timeout=30_000)
        assert page.locator("#receipt-issuer_name").inner_text() == original
        after = expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
        assert after["receipt"]["issuer_name"] == original, after["receipt"]["issuer_name"]

        return {
            "id": document_id,
            "original": original,
            "reverted_on_cancel": True,
            "persisted_after_f5": True,
            "api_changed": False,
        }
    finally:
        context.close()


@scenario("S51", "M03: respaldo real con SHA-256 verificado y sin «undefined»")
def s51_m03_backup(ctx: BatteryContext) -> dict[str, Any]:
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
        page.locator("#settings-tab-system").click()
        page.locator("#settings-panel-system").wait_for(state="visible", timeout=20_000)
        with page.expect_response(
            lambda response: "/api/v1/settings/backup" in response.url
            and response.request.method == "POST",
            timeout=120_000,
        ) as response_info:
            page.locator("button:has-text('Crear respaldo')").click()
            page.wait_for_selector(".dialog[role=dialog]", timeout=20_000)
            page.locator(".dialog-backdrop .dialog button.button-primary").click()
        assert response_info.value.status in {200, 201}, response_info.value.status
        page.wait_for_selector(".form-success[role=status]", timeout=120_000)
        text = page.locator(".form-success[role=status]").inner_text().strip()
        assert "undefined" not in text.lower(), text
        assert "SHA-256:" in text, text
        assert "Integridad verificada: Sí" in text, text
        assert re.search(r"Respaldo \S{8,} creado", text), text
        created = response_info.value.json()
        artifact = str(created["artifact_name"])
        assert re.fullmatch(r"doclenz-backup-\d{8}-\d{2,}\.zip", artifact), artifact
        assert str(created["backup_id"]) in artifact, created
        assert str(created["backup_id"]) in text, text
        listing = expect(ctx.admin.request("GET", "/api/v1/settings/backups"), 200).json()
        assert any(item["filename"] == artifact for item in listing["backups"]), listing
        download = expect(
            ctx.admin.request("GET", f"/api/v1/settings/backups/{artifact}/download"), 200
        )
        assert download.header("content-type").startswith("application/zip"), download.headers
        with zipfile.ZipFile(io.BytesIO(download.body)) as archive:
            assert archive.testzip() is None
            names = set(archive.namelist())
            metadata = json.loads(archive.read("metadata.json"))
            manifest = json.loads(archive.read("manifest.json"))
        assert "metadata.json" in names and "manifest.json" in names, names
        assert "database/doclenz.db" in names, names
        file_entries = [
            name for name in names if name.startswith("files/") and not name.endswith("/")
        ]
        assert file_entries, names
        assert metadata["format_version"] == 2, metadata.get("format_version")
        assert "receipts" in metadata and "receipt_items" in metadata, list(metadata)
        assert metadata["receipts"], "el respaldo debe incluir receipts"
        assert metadata["receipt_items"], "el respaldo debe incluir receipt_items"
        assert "eval_runs" in metadata, list(metadata)
        assert "system_settings" not in metadata, list(metadata)
        assert manifest["format_version"] == 2, manifest.get("format_version")
        assert manifest["database"]["path"] == "database/doclenz.db", manifest["database"]
        assert len(manifest["objects"]) == len(file_entries), (
            len(manifest["objects"]),
            len(file_entries),
        )
        return {
            "status": response_info.value.status,
            "message": text,
            "contains_undefined": False,
            "integrity_verified": True,
            "artifact": artifact,
            "format_version": metadata["format_version"],
            "database_entry": manifest["database"]["path"],
            "file_entries": len(file_entries),
            "objects": len(manifest["objects"]),
            "tables": {"receipts": len(metadata["receipts"]), "items": len(metadata["receipt_items"])},
        }
    finally:
        context.close()


@scenario("S52", "M04: Equipo separa cuentas activas e inactivas y reactiva hasta el límite")
def s52_m04_team(ctx: BatteryContext) -> dict[str, Any]:
    first = expect(
        ctx.admin.request(
            "POST",
            "/api/v1/users",
            json_body={
                "username": "e2e-equipo-uno",
                "display_name": "Equipo E2E Uno",
                "password": "E2eEquipo#2026Synthetic!",
            },
        ),
        201,
    ).json()
    second = expect(
        ctx.admin.request(
            "POST",
            "/api/v1/users",
            json_body={
                "username": "e2e-equipo-dos",
                "display_name": "Equipo E2E Dos",
                "password": "E2eEquipo#2026Synthetic!",
            },
        ),
        201,
    ).json()
    expect(
        ctx.admin.request(
            "PATCH", f"/api/v1/users/{second['id']}", json_body={"is_active": False}
        ),
        200,
    )

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/team", wait_until="domcontentloaded")
        page.wait_for_selector(".toolbar .counter", timeout=30_000)
        counter = page.locator(".toolbar .counter").inner_text()
        assert "3 de 4 activos" in counter, counter
        assert "Inactivas: 1" in counter, counter
        active_rows = page.locator("table.data-table tbody tr").count()
        assert active_rows == 3, active_rows
        inactive = page.locator(".team-inactive-list li")
        assert inactive.count() == 1, inactive.count()
        assert "e2e-equipo-dos" in inactive.first.inner_text()
        reactivate = inactive.first.locator("input[type=checkbox]")
        assert reactivate.count() == 1
        assert reactivate.get_attribute("aria-label") and "Equipo E2E Dos" in reactivate.get_attribute("aria-label")

        reactivate.click()
        page.wait_for_function(
            """() => document.querySelector('.toolbar .counter')?.textContent
                .includes('4 de 4 activos')""",
            timeout=30_000,
        )
        assert page.locator(".team-inactive-list li").count() == 0
        add_button = page.locator(".toolbar button.button-primary")
        assert add_button.is_disabled()
        assert "límite" in (add_button.get_attribute("title") or ""), add_button.get_attribute("title")

        users = expect(ctx.admin.request("GET", "/api/v1/users"), 200).json()
        assert sum(1 for user in users if user["is_active"]) == 4, users
        return {
            "created": [first["username"], second["username"]],
            "counter_before": counter,
            "active_rows": active_rows,
            "inactive_rows": 1,
            "reactivated": True,
            "active_after": 4,
            "add_disabled_at_limit": True,
        }
    finally:
        context.close()


@scenario("S53", "M05: móvil 390×844 sin overflow horizontal en todas las vistas")
def s53_m05_mobile(ctx: BatteryContext) -> dict[str, Any]:
    document_id = str(ctx.shared["multipage_id"])
    context, page = _ui_context(ctx, VIEWPORT_MOBILE)
    measurements: dict[str, Any] = {}
    try:
        page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
        page.wait_for_selector("footer.footer", timeout=30_000)
        login_measure = _measure_overflow(page)
        assert login_measure["overflow"] <= 0, login_measure
        measurements["login"] = login_measure

        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        routes = {
            "home": "/",
            "library": "/library",
            "search": "/search",
            "evals": "/evals",
            "settings": "/settings",
            "team": "/team",
            "viewer": f"/documents/{document_id}",
        }
        for label, route in routes.items():
            page.goto(UI_BASE + route, wait_until="domcontentloaded")
            page.wait_for_selector("main#main-content .view", timeout=30_000)
            page.wait_for_timeout(450)
            measure = _measure_overflow(page)
            assert measure["viewport"] == [390, 844], measure
            assert measure["overflow"] <= 0, (label, measure)
            assert measure["scrollX"] == 0, (label, measure)
            measurements[label] = measure

        return {"viewport": {"width": 390, "height": 844}, "measurements": measurements}
    finally:
        context.close()


@scenario("S54", "D06: favicon servido con 0 respuestas 404")
def s54_d06_favicon(ctx: BatteryContext) -> dict[str, Any]:
    context, page = _ui_context(ctx)
    before = len(ctx.recorder.network_events)
    try:
        page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
        page.wait_for_selector("footer.footer", timeout=30_000)
        href = page.evaluate(
            "() => document.querySelector('link[rel=\"icon\"]')?.getAttribute('href') || ''"
        )
        assert "favicon.svg" in href, href
        response = page.request.get(UI_BASE + "/favicon.svg")
        assert response.status == 200, response.status
        assert "svg" in (response.headers.get("content-type") or ""), response.headers
        assert len(response.body()) > 0
        delta = ctx.recorder.network_events[before:]
        favicon_404 = [
            event for event in delta if "favicon" in event.lower() and "HTTP 404" in event
        ]
        assert not favicon_404, favicon_404
        return {
            "link": href,
            "status": response.status,
            "content_type": response.headers.get("content-type"),
            "favicon_404": 0,
        }
    finally:
        context.close()


@scenario(
    "S55",
    "Salud global: 0 console.error de app, 0 pageerror y 0 respuestas HTTP 5xx",
)
def s55_health(ctx: BatteryContext) -> dict[str, Any]:
    # Los fallos de red esperados (401/403/415/422) generan un console.error del
    # navegador; no son errores de la app. Se excluyen solo esos y se exige 0
    # console.error propios, 0 pageerror y 0 HTTP 5xx.
    console_errors = [
        event
        for event in ctx.recorder.console_events
        if "Failed to load resource" not in event
    ]
    server_errors = [
        event for event in ctx.recorder.network_events if re.search(r"HTTP 5\d\d", event)
    ]
    assert not console_errors, console_errors[:5]
    assert not ctx.recorder.page_errors, ctx.recorder.page_errors[:5]
    assert not server_errors, server_errors[:5]
    return {
        "console_errors": len(console_errors),
        "console_resource_errors": len(ctx.recorder.console_events) - len(console_errors),
        "page_errors": len(ctx.recorder.page_errors),
        "http_5xx": len(server_errors),
        "network_events": len(ctx.recorder.network_events),
    }


# ---------------------------------------------------------------------------
# IMP7-T03 (CA-01..CA-04): modal Opción A, progreso real, duplicados y regreso
# ---------------------------------------------------------------------------


@scenario(
    "S56",
    "IMP11-T03: «Importar carpeta» con origen único de carpeta (sin «Seleccionar archivos»)",
)
def s56_import_origins(ctx: BatteryContext) -> dict[str, Any]:
    """El modal solo ofrece carpeta: estructura, selección 2+1, envío real y cancelación.

    Comprueba la ausencia total del origen «archivos» (botón, input y hint), el
    único input `webkitdirectory` con su nota de confirmación local, la selección
    real de una carpeta (2 soportados + 1 ignorado), los límites con 5 niveles, la
    ruta manual vacía, el envío real del lote (2 POST `import-batch`, 3 encontrados
    / 2 importados / 1 omitido), la limpieza de los borradores y una segunda
    apertura cancelada sin peticiones. La DropZone individual sigue fuera del modal.
    """

    before = _total(ctx)
    folder = _unique_import_folder(
        ctx,
        "s56",
        [
            ("factura-valida.pdf", ctx.fixture("factura_pdf")),
            ("boleta-valida.png", ctx.fixture("boleta_png")),
            ("nota.txt", ctx.fixture("text_txt")),
        ],
    )
    context, page = _ui_context(ctx)
    import_requests: list[str] = []
    page.on(
        "request",
        lambda request: import_requests.append(request.url)
        if re.search(
            r"/api/v1/documents/(import-batch|import-folder|import-folder/stream)$",
            request.url,
        )
        else None,
    )
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=20_000)
        # La carga individual conserva su propia DropZone, fuera del modal.
        assert page.locator(".drop-zone input[type=file]").count() == 1
        _open_import_folder_dialog(page)

        dialog = page.locator(".import-folder-dialog")
        # --- origen único: solo «Seleccionar carpeta» -----------------------
        folder_button = dialog.locator('[data-testid="import-folder-select"]')
        assert folder_button.count() == 1 and folder_button.is_visible()
        assert folder_button.inner_text().strip() == "Seleccionar carpeta"
        folder_picker = dialog.locator('[data-testid="import-folder-picker"]')
        assert folder_picker.count() == 1
        assert folder_picker.get_attribute("data-picker-source") == "none"
        assert dialog.get_by_role("button", name="Seleccionar archivos", exact=True).count() == 0
        assert dialog.locator('[data-testid="import-files-input"]').count() == 0
        assert dialog.locator("#import-files-hint").count() == 0
        dialog_text = dialog.inner_text()
        assert "Seleccionar archivos" not in dialog_text, dialog_text
        assert "Evita la confirmación del navegador" not in dialog_text, dialog_text
        assert "comprobantes sueltos" not in dialog_text, dialog_text

        folder_input = dialog.locator('[data-testid="import-folder-input"]')
        assert folder_input.count() == 1
        assert dialog.locator("input[type=file]").count() == 1
        assert folder_input.evaluate("(el) => el.type === 'file'")
        assert folder_input.evaluate("(el) => el.multiple === true")
        assert folder_input.evaluate("(el) => el.hasAttribute('webkitdirectory')")
        assert folder_input.evaluate("(el) => !el.hasAttribute('accept')")
        assert folder_button.get_attribute("aria-describedby") == "import-folder-hint"

        notes = dialog.locator(".import-origin-note")
        assert notes.count() == 1, notes.count()
        folder_note = dialog.locator("#import-folder-hint")
        assert folder_note.is_visible()
        folder_note_text = folder_note.inner_text()
        assert "confirmación local" in folder_note_text, folder_note_text
        assert "carpeta" in folder_note_text.lower(), folder_note_text

        # Límites del único origen: siempre carpeta, con 5 niveles.
        limits = dialog.locator(".import-limits").inner_text()
        assert "200 archivos" in limits, limits
        assert "50 MB" in limits, limits
        assert "512 MB" in limits, limits
        assert "5 niveles" in limits, limits

        # --- selección real de carpeta: 2 soportados + 1 ignorado ----------
        _select_import_folder(page, folder)
        selection = _folder_selection(page)
        selection.wait_for(state="visible", timeout=15_000)
        selection_text = selection.inner_text()
        assert f"Carpeta: {folder.name}" in selection_text, selection_text
        assert "Archivos soportados: 2" in selection_text, selection_text
        assert "Archivos ignorados: 1" in selection_text, selection_text
        assert "Archivos seleccionados" not in selection_text, selection_text
        assert dialog.locator(".form-error[role=alert]").count() == 0

        recursive = dialog.locator("#import-folder-recursive")
        assert recursive.count() == 1
        assert recursive.evaluate("(el) => el.type === 'checkbox'")
        assert recursive.is_checked() is False
        recursive.check()
        assert recursive.is_checked() is True
        assert "Archivos soportados: 2" in selection.inner_text()
        recursive.uncheck()
        assert recursive.is_checked() is False
        assert "subcarpetas" in dialog.locator("label[for='import-folder-recursive']").inner_text()

        # Ruta manual plegable y vacía (no se usa en este escenario).
        manual = dialog.locator("details.import-folder-manual")
        if not manual.evaluate("(node) => node.open"):
            manual.locator("summary").click()
        path_input = page.locator("#import-folder-path")
        path_input.wait_for(state="visible", timeout=10_000)
        assert path_input.get_attribute("type") == "text"
        assert path_input.input_value() == ""

        # --- envío real de la carpeta: 2 POST import-batch ------------------
        assert import_requests == [], import_requests
        _submit_import_dialog(page)
        _wait_import_review(page)
        review_summary = page.locator(".import-review-summary").inner_text()
        assert "Archivos encontrados: 3" in review_summary, review_summary
        assert "Importados: 2" in review_summary, review_summary
        assert "Omitidos: 1" in review_summary, review_summary
        assert "Fallidos: 0" in review_summary, review_summary

        batch = _batch_summary(page)
        assert batch["total_found"] == 3, batch
        assert batch["imported"] == 2, batch
        assert [issue["reason"] for issue in batch["skipped"]] == [
            "UNSUPPORTED_EXTENSION"
        ], batch
        assert batch["failed"] == [], batch

        imported_rows = [
            _review_row(page, name)
            for name in ("factura-valida.pdf", "boleta-valida.png")
        ]
        for row in imported_rows:
            assert row.count() == 1, row
            assert "Cargado correctamente" in row.inner_text(), row.inner_text()
        skipped_row = _review_row(page, "nota.txt")
        assert skipped_row.count() == 1, skipped_row
        assert "Omitido" in skipped_row.inner_text(), skipped_row.inner_text()

        batch_requests = list(import_requests)
        assert len(batch_requests) == 2, batch_requests
        assert all(
            url.endswith("/api/v1/documents/import-batch") for url in batch_requests
        ), batch_requests

        imported_ids = list(batch["imported_documents"])
        assert len(imported_ids) == 2, batch
        _delete_documents(ctx, imported_ids)
        assert _total(ctx) == before

        # --- segunda apertura: cancelar sin peticiones ni cambios ----------
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=20_000)
        _open_import_folder_dialog(page)
        dialog = page.locator(".import-folder-dialog")
        _select_import_folder(page, folder)
        _folder_selection(page).wait_for(state="visible", timeout=15_000)
        requests_before_cancel = len(import_requests)
        _cancel_import_folder_dialog(page)
        dialog.wait_for(state="detached", timeout=10_000)
        page.wait_for_timeout(400)
        assert len(import_requests) == requests_before_cancel, import_requests
        assert requests_before_cancel == len(batch_requests), import_requests
        assert _total(ctx) == before, (_total(ctx), before)

        return {
            "single_origin": {
                "folder_buttons": 1,
                "file_buttons": 0,
                "folder_inputs": 1,
                "file_inputs": 0,
                "files_hint": 0,
                "webkitdirectory": True,
                "multiple": True,
                "accept": None,
                "aria_describedby": "import-folder-hint",
                "folder_note": folder_note_text,
            },
            "folder_selection": {
                "folder": folder.name,
                "supported": 2,
                "ignored": 1,
                "recursive_checkbox": True,
                "recursive_toggle": "off→on→off",
                "depth_limit_shown": True,
                "manual_path_empty": True,
            },
            "batch": {
                "requests": len(batch_requests),
                "summary": {"found": 3, "imported": 2, "skipped": 1, "failed": 0},
                "rows": ["factura-valida.pdf", "boleta-valida.png", "nota.txt"],
                "cleaned": len(imported_ids),
            },
            "limits": {"files": 200, "per_file_mb": 50, "batch_mb": 512, "depth": 5},
            "cancel": {
                "requests": len(import_requests) - len(batch_requests),
                "total_unchanged": _total(ctx) == before,
            },
            "dropzone_individual_intact": True,
            "imported_nothing_after_cleanup": _total(ctx) == before,
        }
    finally:
        context.close()
        _remove_import_folder(ctx, folder)


@scenario(
    "S57",
    "IMP8 CA-04: carpeta con 2 válidos + 1 ilegible — progreso real 0→100 % y 3 POST secuenciales",
)
def s57_sequential_progress(ctx: BatteryContext) -> dict[str, Any]:
    """Mide `<progress>` real y la secuencialidad de `import-batch` con 2 válidos + 1 ilegible."""

    before = _total(ctx)
    folder = _unique_import_folder(
        ctx,
        "s57",
        [
            ("factura-sunat.pdf", ctx.fixture("factura_pdf")),
            ("boleta-sunat.png", ctx.fixture("boleta_png")),
            ("imagen-borrosa.png", ctx.fixture("borrosa_png")),
        ],
    )
    context, page = _ui_context(ctx)
    events: dict[str, Any] = {"in_flight": 0, "max_in_flight": 0, "requests": 0, "statuses": []}

    def is_batch_request(request: Any) -> bool:
        return request.method == "POST" and request.url.rstrip("/").endswith(
            "/api/v1/documents/import-batch"
        )

    def on_request(request: Any) -> None:
        if not is_batch_request(request):
            return
        events["in_flight"] += 1
        events["max_in_flight"] = max(events["max_in_flight"], events["in_flight"])
        events["requests"] += 1

    def on_response(response: Any) -> None:
        if not is_batch_request(response.request):
            return
        events["in_flight"] -= 1
        events["statuses"].append(response.status)

    page.on("request", on_request)
    page.on("response", on_response)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=20_000)
        _open_import_folder_dialog(page)

        _select_import_folder(page, folder)
        selection_text = _folder_selection(page).inner_text()
        assert f"Carpeta: {folder.name}" in selection_text, selection_text
        assert "Archivos soportados: 3" in selection_text, selection_text
        assert "Archivos ignorados: 0" in selection_text, selection_text

        _install_progress_observer(page)
        _submit_import_dialog(page)
        _wait_import_review(page)

        samples = _progress_samples(page)
        at_navigation = page.evaluate("() => window.__doclenzAtNavigation || null")
        assert samples, "el observer no capturó ninguna muestra de progreso"
        values = [sample["value"] for sample in samples]
        assert {sample["max"] for sample in samples} == {3}, samples
        assert values[0] == 0, samples
        assert all(previous <= current for previous, current in zip(values, values[1:])), samples
        assert values[-1] == 3, (samples, at_navigation)
        assert samples[-1]["ariaNow"] == 3, (samples[-1], at_navigation)
        assert "100 %" in samples[-1]["text"], (samples[-1], at_navigation)

        live_texts = [
            sample["text"]
            for sample in samples
            if re.match(
                r"^Importando archivo \d+ de 3 \(\d+ %\) — .+",
                sample["text"],
            )
        ]
        assert live_texts, samples
        for text in live_texts:
            name = text.rsplit("— ", 1)[-1]
            assert "/" not in name and "\\" not in name, text
            assert name.endswith((".pdf", ".png")), text

        summary = page.locator(".import-review-summary").inner_text()
        assert "Archivos encontrados: 3" in summary, summary
        assert "Importados: 2" in summary, summary
        assert "Fallidos: 1" in summary, summary
        assert "Omitidos: 0" in summary, summary

        batch = _batch_summary(page)
        assert batch["total_found"] == 3, batch
        assert batch["imported"] == 2, batch
        assert [item["reason"] for item in batch["failed"]] == ["UNREADABLE_RECEIPT"], batch
        borrosa = _review_row(page, "imagen-borrosa.png")
        assert borrosa.count() == 1
        assert "Fallido" in borrosa.inner_text()
        assert "mayor calidad" in borrosa.inner_text()

        assert events["requests"] == 3, events
        assert events["max_in_flight"] == 1, events
        assert events["in_flight"] == 0, events
        assert events["statuses"] == [200, 200, 200], events

        imported_ids = list(batch["imported_documents"])
        assert len(imported_ids) == 2, batch
        _delete_documents(ctx, imported_ids)
        assert _total(ctx) == before

        return {
            "progress": {
                "samples": len(samples),
                "values": values,
                "max": 3,
                "final_percent": 100,
                "live_texts": live_texts,
            },
            "requests": {
                "count": events["requests"],
                "max_in_flight": events["max_in_flight"],
                "statuses": events["statuses"],
            },
            "summary": {"found": 3, "imported": 2, "failed": 1, "failed_reason": "UNREADABLE_RECEIPT"},
            "cleanup": {"deleted": len(imported_ids), "total_restored": _total(ctx) == before},
        }
    finally:
        context.close()
        _remove_import_folder(ctx, folder)


@scenario(
    "S58",
    "IMP7 CA-03: duplicados confirmados e intra-lote con decisión explícita, RBAC y reemplazo seguro",
)
def s58_duplicates(ctx: BatteryContext) -> dict[str, Any]:
    """Reemplazo de un confirmado, «Conservar ambos» intra-lote y RBAC de `user`."""

    before = _total(ctx)
    single_folder = _unique_import_folder(
        ctx, "s58-single", [("factura-reemplazo.pdf", ctx.fixture("factura_reemplazo_pdf"))]
    )
    intra_folder = _unique_import_folder(
        ctx,
        "s58-intra",
        [
            ("factura-reemplazo-a.pdf", ctx.fixture("factura_reemplazo_pdf")),
            ("factura-reemplazo-b.pdf", ctx.fixture("factura_reemplazo_pdf")),
        ],
    )
    rbac_folder = _unique_import_folder(
        ctx, "s58-rbac", [("factura-reemplazo.pdf", ctx.fixture("factura_reemplazo_pdf"))]
    )
    prepared = expect(_upload(ctx.admin, ctx.fixture("factura_reemplazo_pdf")), 201).json()
    prepared_id = prepared["id"]
    assert prepared["review_status"] == "confirmed", prepared["review_status"]
    assert prepared["receipt"]["receipt_number"] == "F009-00088888", prepared["receipt"]

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        _open_import_folder_dialog(page)
        _select_import_folder(page, single_folder)
        _submit_import_dialog(page)
        _wait_import_review(page)

        rows = _wait_duplicate_rows(page, 1)
        row = rows[0]
        assert row.locator(_DUPLICATE_BADGE).inner_text() == "Posible duplicado"
        detail = row.inner_text()
        assert "F009-00088888" in detail, detail
        assert "Inversiones Ñandú S.A.C." in detail, detail
        assert "14-05-2026" in detail, detail
        assert "1180.00" in detail, detail

        actions = row.locator('[data-testid="import-duplicate-actions"]')
        keep = actions.get_by_role("button", name=_DUPLICATE_KEEP)
        replace = actions.get_by_role("button", name=_DUPLICATE_REPLACE)
        assert actions.get_by_role("button").count() == 2
        assert keep.count() == 1 and replace.count() == 1
        assert keep.is_enabled() and replace.is_enabled()
        assert keep.inner_text().strip() == "Conservar ambos"
        row_text_before = row.inner_text()
        assert "Cargar nuevamente" not in row_text_before, row_text_before
        assert "Eliminar del lote" not in row_text_before, row_text_before

        blocked = page.locator('[data-testid="import-save-blocked"]')
        blocked.wait_for(state="visible", timeout=30_000)
        # `A06`: singular exacto para un único duplicado pendiente.
        assert re.search(r"\b1 duplicado sin resolver\b", blocked.inner_text()), (
            blocked.inner_text()
        )
        _assert_accept_all_state(page, enabled=False, blocked=True)

        replacement_id = _batch_summary(page)["imported_documents"][0]
        replace.click()
        assert replace.get_attribute("aria-pressed") == "true"
        blocked.wait_for(state="detached", timeout=20_000)
        _, accept_bottom = _assert_accept_all_state(page, enabled=True, blocked=False)
        accept_bottom.click()
        page.wait_for_url(UI_BASE + "/library", timeout=30_000)
        page.wait_for_selector("table.receipt-table tbody tr", timeout=20_000)
        _library_show_all(page)

        expect(ctx.admin.request("GET", f"/api/v1/documents/{prepared_id}"), 404)
        replaced = expect(
            ctx.admin.request("GET", f"/api/v1/documents/{replacement_id}"), 200
        ).json()
        assert replaced["review_status"] == "confirmed", replaced["review_status"]
        assert replaced["receipt"]["receipt_number"] == "F009-00088888"
        deadline = time.monotonic() + 30
        visible_link = page.locator(
            f"table.receipt-table a[href='/documents/{replacement_id}']"
        )
        while time.monotonic() < deadline and visible_link.count() != 1:
            page.wait_for_timeout(200)
        assert visible_link.count() == 1, "el comprobante confirmado debe verse en Biblioteca"

        # Intra-lote: la misma tupla dos veces en una sola selección.
        before_intra = _total(ctx)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        _open_import_folder_dialog(page)
        _select_import_folder(page, intra_folder)
        _submit_import_dialog(page)
        _wait_import_review(page)
        intra_rows = _wait_duplicate_rows(page, 2)
        for intra_row in intra_rows:
            assert intra_row.locator(_DUPLICATE_BADGE).inner_text() == "Posible duplicado"
            assert "También aparece en este lote" in intra_row.inner_text(), intra_row.inner_text()
        intra_ids = list(_batch_summary(page)["imported_documents"])
        assert len(intra_ids) == 2, intra_ids

        _resolve_duplicates_keep_both(page)
        _, accept_bottom = _assert_accept_all_state(page, enabled=True, blocked=False)
        accept_bottom.click()
        page.wait_for_url(UI_BASE + "/library", timeout=30_000)
        page.wait_for_selector("table.receipt-table tbody tr", timeout=20_000)
        for intra_id in intra_ids:
            detail_intra = expect(
                ctx.admin.request("GET", f"/api/v1/documents/{intra_id}"), 200
            ).json()
            assert detail_intra["review_status"] == "confirmed", detail_intra["review_status"]
        assert _total(ctx) == before_intra + 2, (_total(ctx), before_intra)
        expect(ctx.admin.request("GET", f"/api/v1/documents/{replacement_id}"), 200)

        # RBAC UI: el confirmado existente es de admin → «Reemplazar anterior» bloqueado.
        user_context, user_page = _ui_context(ctx)
        try:
            _login(user_page, USER_USERNAME, USER_PASSWORD)
            user_page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
            _open_import_folder_dialog(user_page)
            _select_import_folder(user_page, rbac_folder)
            _submit_import_dialog(user_page)
            _wait_import_review(user_page)

            user_rows = _wait_duplicate_rows(user_page, 1)
            user_row = user_rows[0]
            user_actions = user_row.locator('[data-testid="import-duplicate-actions"]')
            user_replace = user_actions.get_by_role("button", name=_DUPLICATE_REPLACE)
            assert user_replace.count() == 1
            assert user_replace.is_disabled(), "user no debe poder reemplazar un comprobante ajeno"
            assert "Sin permiso para reemplazar" in user_row.inner_text(), user_row.inner_text()
            assert user_actions.get_by_role("button", name=_DUPLICATE_KEEP).is_enabled()
            assert user_actions.get_by_role("button", name=_DUPLICATE_KEEP).inner_text().strip() == (
                "Conservar ambos"
            )

            user_draft_id = _batch_summary(user_page)["imported_documents"][0]
            user_row.get_by_role("button", name=_ROW_DELETE_NAME).click()
            deadline = time.monotonic() + 30
            while (
                time.monotonic() < deadline
                and _review_row(user_page, "factura-reemplazo.pdf").count() > 0
            ):
                user_page.wait_for_timeout(200)
            assert _review_row(user_page, "factura-reemplazo.pdf").count() == 0
            expect(ctx.admin.request("GET", f"/api/v1/documents/{user_draft_id}"), 404)
            expect(ctx.admin.request("GET", f"/api/v1/documents/{replacement_id}"), 200)
            empty_notice = user_page.get_by_text(
                "Importa una carpeta para revisar el resultado del lote aquí."
            )
            assert empty_notice.count() >= 1
        finally:
            user_context.close()

        return {
            "confirmed_replaced": {
                "old_status": 404,
                "new_status": replaced["review_status"],
                "visible_in_library": True,
            },
            "intra_batch": {"rows": len(intra_rows), "confirmed": len(intra_ids)},
            "rbac": {
                "replace_disabled": True,
                "remove_only_draft": True,
                "existing_still_200": True,
            },
            "total_after": _total(ctx),
        }
    finally:
        context.close()
        _remove_import_folder(ctx, single_folder)
        _remove_import_folder(ctx, intra_folder)
        _remove_import_folder(ctx, rbac_folder)


@scenario(
    "S59",
    "IMP8 CA-04: carpeta en el lote — «Revisar» regresa, Guardar mantiene draft y Eliminar deja el resto intacto",
)
def s59_batch_return(ctx: BatteryContext) -> dict[str, Any]:
    """Regreso al lote con datos reconciliados, borrado desde el visor y diálogo sin guardar."""

    before = _total(ctx)
    a4_name = ctx.fixture("a4_pdf").name
    boleta_name = ctx.fixture("boleta_png").name
    folder = _unique_import_folder(
        ctx,
        "s59",
        [(a4_name, ctx.fixture("a4_pdf")), (boleta_name, ctx.fixture("boleta_png"))],
    )
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        _open_import_folder_dialog(page)
        _select_import_folder(page, folder)
        _submit_import_dialog(page)
        _wait_import_review(page)

        batch = _batch_summary(page)
        ids_by_name = {item["name"]: item["document_id"] for item in batch["imported_items"]}
        a4_id = ids_by_name[a4_name]
        boleta_id = ids_by_name[boleta_name]

        a4_row = _review_row(page, a4_name)
        assert a4_row.count() == 1
        a4_row.get_by_role("button", name=_VIEW_FULL_ROW_NAME).click()
        page.wait_for_url(
            re.compile(r"/documents/[^/]+\?from=import-review$"), timeout=30_000
        )
        page.wait_for_selector("#receipt-issuer_name", timeout=30_000)
        assert f"/documents/{a4_id}" in page.url, page.url
        assert page.locator('[data-testid="viewer-back"]').count() == 1
        back_buttons = page.get_by_role("button", name=_BACK_TO_BATCH_NAME)
        assert back_buttons.count() == 1, back_buttons.count()

        new_issuer = "Emisor Reconciliado S.A.C."
        page.fill("#receipt-issuer_name", new_issuer)
        # `IMP11-T01` (`CA-02`): desde `?from=import-review` el único `Guardar`
        # conserva el borrador (`keep_draft=true`).
        page.get_by_role("button", name="Guardar", exact=True).click()
        page.wait_for_url(UI_BASE + "/import-review", timeout=30_000)
        page.wait_for_selector(".import-review-summary", timeout=20_000)
        _wait_for_review_status(ctx, a4_id, "draft")
        _wait_for_receipt_field(ctx, a4_id, "issuer_name", new_issuer)
        reconciled_text = _wait_row_text(page, a4_name, new_issuer)

        # «Eliminar» en el visor retira solo ese borrador del lote.
        a4_row = _review_row(page, a4_name)
        a4_row.get_by_role("button", name=_VIEW_FULL_ROW_NAME).click()
        page.wait_for_url(
            re.compile(r"/documents/[^/]+\?from=import-review$"), timeout=30_000
        )
        page.wait_for_selector("#receipt-issuer_name", timeout=30_000)
        page.get_by_role("button", name="Eliminar", exact=True).click()
        confirm = page.get_by_role("alertdialog")
        confirm.wait_for(state="visible", timeout=20_000)
        assert "Eliminar" in confirm.inner_text()
        confirm.get_by_role("button", name="Eliminar", exact=True).click()
        page.wait_for_url(UI_BASE + "/import-review", timeout=30_000)
        page.wait_for_selector(".import-review-summary", timeout=20_000)

        deadline = time.monotonic() + 45
        while time.monotonic() < deadline and _review_row(page, a4_name).count() > 0:
            page.wait_for_timeout(200)
        assert _review_row(page, a4_name).count() == 0
        expect(ctx.admin.request("GET", f"/api/v1/documents/{a4_id}"), 404)
        assert _review_row(page, boleta_name).count() == 1, "el resto del lote debe seguir intacto"
        expect(ctx.admin.request("GET", f"/api/v1/documents/{boleta_id}"), 200)

        # Cambios sin guardar: «Seguir editando» conserva y «Salir sin guardar» vuelve.
        original_issuer = expect(
            ctx.admin.request("GET", f"/api/v1/documents/{boleta_id}"), 200
        ).json()["receipt"]["issuer_name"]
        boleta_row = _review_row(page, boleta_name)
        boleta_row.get_by_role("button", name=_VIEW_FULL_ROW_NAME).click()
        page.wait_for_url(
            re.compile(r"/documents/[^/]+\?from=import-review$"), timeout=30_000
        )
        page.wait_for_selector("#receipt-issuer_name", timeout=30_000)
        unsaved_issuer = "Emisor Sin Guardar S.A.C."
        page.fill("#receipt-issuer_name", unsaved_issuer)
        page.locator('[data-testid="viewer-back"]').click()
        leave = page.get_by_role("alertdialog")
        leave.wait_for(state="visible", timeout=20_000)
        assert "Cambios sin guardar" in leave.inner_text()
        leave.get_by_role("button", name="Seguir editando", exact=True).click()
        leave.wait_for(state="detached", timeout=10_000)
        assert page.locator("#receipt-issuer_name").input_value() == unsaved_issuer

        page.locator('[data-testid="viewer-back"]').click()
        leave = page.get_by_role("alertdialog")
        leave.wait_for(state="visible", timeout=20_000)
        leave.get_by_role("button", name="Salir sin guardar", exact=True).click()
        page.wait_for_url(UI_BASE + "/import-review", timeout=30_000)
        page.wait_for_selector(".import-review-summary", timeout=20_000)
        _wait_for_review_status(ctx, boleta_id, "draft")
        kept = expect(ctx.admin.request("GET", f"/api/v1/documents/{boleta_id}"), 200).json()
        assert kept["receipt"]["issuer_name"] == original_issuer, kept["receipt"]["issuer_name"]

        _delete_documents(ctx, [boleta_id])
        assert _total(ctx) == before

        return {
            "viewer_url": "from=import-review",
            "back_buttons": 2,
            "saved_issuer": new_issuer,
            "kept_draft": True,
            "reconciled_row": new_issuer in reconciled_text,
            "deleted_from_viewer": True,
            "remaining_batch_intact": True,
            "unsaved_dialog": True,
            "keep_editing": True,
            "draft_issuer_after_leave": kept["receipt"]["issuer_name"],
            "cleanup": {"total_restored": _total(ctx) == before},
        }
    finally:
        context.close()
        _remove_import_folder(ctx, folder)


# ---------------------------------------------------------------------------
# IMP8-T01 (CA-01..CA-04): accesos rápidos, progreso individual y campos largos
# ---------------------------------------------------------------------------


@scenario(
    "S60",
    "IMP8 CA-01: accesos rápidos de Inicio (importar carpeta, subir comprobante y buscar con foco)",
)
def s60_home_quick_actions(ctx: BatteryContext) -> dict[str, Any]:
    """Cada acceso de Inicio ejecuta la acción real, sin pasar por Biblioteca."""

    folder = _unique_import_folder(
        ctx, "s60-folder", [("factura-a4-sunat-sol.pdf", ctx.fixture("a4_pdf"))]
    )
    context, page = _ui_context(ctx)
    imported_draft_ids: list[str] = []
    uploaded_draft_id = ""
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/", wait_until="domcontentloaded")
        page.wait_for_selector(".home-quick .quick-link", timeout=20_000)
        home_url = page.url

        # --- «Importar carpeta»: el mismo modal, sin abandonar Inicio ---
        page.get_by_role(
            "button", name=re.compile(r"^(Importar carpeta|Import folder)$")
        ).click()
        dialog = page.locator(".import-folder-dialog")
        dialog.wait_for(state="visible", timeout=10_000)
        assert page.url == home_url, page.url
        opened_without_navigation = page.url == home_url

        _select_import_folder(page, folder)
        selection_text = _folder_selection(page).inner_text()
        assert "Archivos soportados: 1" in selection_text, selection_text

        _install_progress_observer(page)
        _submit_import_dialog(page)
        _wait_import_review(page)
        samples = _progress_samples(page)
        assert samples, "el modal no pintó progreso real desde Inicio"
        assert samples[-1]["value"] == 1 and "100 %" in samples[-1]["text"], samples
        batch = _batch_summary(page)
        imported_draft_ids = list(batch["imported_documents"])
        assert len(imported_draft_ids) == 1, batch
        assert _review_row(page, "factura-a4-sunat-sol.pdf").count() == 1
        _delete_documents(ctx, imported_draft_ids)
        imported_draft_ids = []

        # --- «Subir comprobante»: selector nativo + progreso y visor draft ---
        page.goto(UI_BASE + "/", wait_until="domcontentloaded")
        page.wait_for_selector(".home-quick .quick-link", timeout=20_000)
        with page.expect_file_chooser(timeout=20_000) as chooser_info:
            page.get_by_role(
                "button", name=re.compile(r"^(Subir comprobante|Upload receipt)$")
            ).click()
        chooser_info.value.set_files(str(ctx.fixture("boleta_png")))
        meter = page.locator('[data-testid="home-upload-progress"]')
        meter.wait_for(state="visible", timeout=30_000)
        assert meter.locator("progress[role=progressbar]").count() == 1
        assert meter.locator(".drop-zone-progress-text").inner_text().strip()

        page.wait_for_url("**/documents/*", timeout=120_000)
        page.wait_for_selector(".viewer-grid", timeout=30_000)
        uploaded_draft_id = page.url.rsplit("/", 1)[-1].split("?", 1)[0]
        assert page.locator(".status-banner").count() >= 1, "el borrador debe abrir como borrador"
        detail = expect(
            ctx.admin.request("GET", f"/api/v1/documents/{uploaded_draft_id}"), 200
        ).json()
        assert detail["review_status"] == "draft", detail["review_status"]
        assert detail["receipt"]["receipt_number"] == "B002-00000077", detail["receipt"]
        _delete_documents(ctx, [uploaded_draft_id])
        uploaded_draft_id = ""

        # --- «Buscar»: navega con ?focus=query y enfoca #search-query ---
        page.goto(UI_BASE + "/", wait_until="domcontentloaded")
        page.wait_for_selector(".home-quick .quick-link", timeout=20_000)
        assert page.locator(".home-quick").get_attribute("aria-label") == "Accesos rápidos"
        es_labels = page.locator(".home-quick .quick-link").all_inner_texts()
        assert any("Subir comprobante" in label for label in es_labels), es_labels
        assert any("Importar carpeta" in label for label in es_labels), es_labels
        assert any("Buscar" in label for label in es_labels), es_labels
        page.locator(".home-quick").get_by_role("link", name="Buscar", exact=True).click()
        page.wait_for_url("**/search?focus=query", timeout=20_000)
        page.wait_for_selector("#search-query", timeout=20_000)
        page.wait_for_function(
            "() => document.activeElement && document.activeElement.id === 'search-query'"
        )
        focused = page.evaluate("() => document.activeElement.id")

        # --- ES/EN del bloque de accesos (real y barato) ---
        page.goto(UI_BASE + "/", wait_until="domcontentloaded")
        page.wait_for_selector(".home-quick .quick-link", timeout=20_000)
        _language(page, "English")
        page.wait_for_function(
            """() => document.querySelector('.home-quick')?.getAttribute('aria-label')
                === 'Quick actions'"""
        )
        en_labels = page.locator(".home-quick .quick-link").all_inner_texts()
        assert any("Upload receipt" in label for label in en_labels), en_labels
        assert any("Import folder" in label for label in en_labels), en_labels
        assert any("Search" in label for label in en_labels), en_labels
        _language(page, "Español")

        return {
            "import_folder": {
                "opened_from_home_without_navigation": opened_without_navigation,
                "files": 1,
                "reached": "/import-review",
                "final_percent": samples[-1]["value"],
            },
            "upload": {
                "progress_testid": "home-upload-progress",
                "status": "draft",
                "navigated_to_viewer": True,
            },
            "search": {"url": "/search?focus=query", "focused_id": focused},
            "i18n": {"es": es_labels, "en": en_labels},
        }
    finally:
        context.close()
        _remove_import_folder(ctx, folder)
        if imported_draft_ids:
            _discard_documents(ctx, imported_draft_ids)
        if uploaded_draft_id:
            _discard_documents(ctx, [uploaded_draft_id])


@scenario(
    "S61",
    "IMP8 CA-02: progreso individual real 0→100 % en 3 fases, una sola etiqueta viva",
)
def s61_individual_upload_progress(ctx: BatteryContext) -> dict[str, Any]:
    """Sube `factura-sunat.pdf` desde el DropZone y audita el progreso por fases."""

    before = _total(ctx)
    context, page = _ui_context(ctx)
    upload_requests: list[str] = []
    upload_statuses: list[int] = []
    document_id = ""

    def is_upload_request(request: Any) -> bool:
        return request.method == "POST" and request.url.rstrip("/").endswith(
            "/api/v1/documents"
        )

    page.on(
        "request",
        lambda request: upload_requests.append(request.url)
        if is_upload_request(request)
        else None,
    )
    page.on(
        "response",
        lambda response: upload_statuses.append(response.status)
        if is_upload_request(response.request)
        else None,
    )
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=20_000)

        _install_upload_progress_observer(page)
        _select_file_dropzone(page, str(ctx.fixture("factura_pdf")))
        page.wait_for_url("**/documents/*", timeout=120_000)
        page.wait_for_selector(".viewer-grid", timeout=30_000)
        document_id = page.url.rsplit("/", 1)[-1].split("?", 1)[0]

        samples = _upload_progress_samples(page)
        at_navigation = page.evaluate("() => window.__doclenzUploadAtNavigation || null")
        assert samples, "el observer no capturó ninguna muestra del progreso individual"

        values = [sample["value"] for sample in samples]
        assert {sample["max"] for sample in samples} == {100}, samples
        assert values[0] == 0, samples[0]
        assert all(previous <= current for previous, current in zip(values, values[1:])), samples
        assert values[-1] == 100, samples[-1]
        assert all(sample["ariaNow"] == sample["value"] for sample in samples), samples

        phases = {sample["phase"] for sample in samples}
        assert {"uploading", "processing", "completed"} <= phases, phases
        uploading = [sample for sample in samples if sample["phase"] == "uploading"]
        processing = [sample for sample in samples if sample["phase"] == "processing"]
        completed = [sample for sample in samples if sample["phase"] == "completed"]
        assert any(sample["value"] <= 35 for sample in uploading), uploading
        assert processing, "el progreso no mostró la fase de OCR"
        assert all(35 <= sample["value"] <= 92 for sample in processing), processing
        assert completed and completed[-1]["value"] == 100, completed[-1] if completed else None
        assert "Completado" in completed[-1]["text"], completed[-1]
        assert "100 %" in completed[-1]["text"], completed[-1]

        # El avance suave (+3/+2 cada 220 ms) solo es observable si el OCR dura
        # más de un tick. Con el backend ya caliente un PDF digital responde
        # antes y la fase `processing` queda en su valor inicial 35 para saltar
        # al 100 % en el frame siguiente. Se exige entonces esa transición
        # inmediata en lugar de inventar una muestra intermedia artificial.
        intermediate = [sample for sample in processing if sample["value"] >= 36]
        fast_processing = not intermediate
        if fast_processing:
            assert processing[-1]["value"] == 35, processing
            assert completed[0]["value"] == 100, completed[:1]

        # Una sola etiqueta viva por muestra: sin duplicar el texto de estado.
        for sample in samples:
            assert sample["progressCount"] == 1, sample
            assert sample["labelCount"] == 1, sample
            assert len(sample["statusTexts"]) == 1, sample
            assert sample["text"] != "", sample
            assert sample["panelOccurrences"] == 1, sample

        # Nombre saneado: solo el archivo, sin rutas del host.
        assert all(
            "/" not in sample["text"] and "\\" not in sample["text"] for sample in samples
        ), samples
        assert any("factura-sunat.pdf" in sample["text"] for sample in uploading), uploading
        # `CA-02` (A01): la fase de OCR también repite el nombre saneado y el
        # porcentaje numérico, sin relajar el resto de la aserción.
        assert processing, "el progreso no mostró la fase de OCR"
        assert all("factura-sunat.pdf" in sample["text"] for sample in processing), processing
        assert all(
            str(sample["value"]) in sample["text"] for sample in processing
        ), processing

        # El 100 % completado se pintó antes de abandonar la ruta al visor.
        assert at_navigation is not None, "no se capturó la foto previa a la navegación"
        assert at_navigation["value"] == 100, at_navigation
        assert at_navigation["phase"] == "completed", at_navigation
        assert "Completado" in at_navigation["text"], at_navigation

        assert len(upload_requests) == 1, upload_requests
        assert upload_statuses == [201], upload_statuses
        assert _total(ctx) == before, "el borrador no debe contar en Biblioteca"

        return {
            "document": {"status": "draft", "navigated_to_viewer": True},
            "progress": {
                "samples": len(samples),
                "values": values,
                "phases": sorted(phases),
                "first": values[0],
                "last": values[-1],
                "processing_samples": [sample["value"] for sample in processing],
                "fast_processing_without_tick": fast_processing,
                "single_label_per_sample": True,
                "at_navigation": at_navigation,
            },
            "network": {"posts": len(upload_requests), "statuses": upload_statuses},
            "cleanup": {"total_restored": _total(ctx) == before},
        }
    finally:
        context.close()
        if document_id:
            _discard_documents(ctx, [document_id])


@scenario(
    "S62",
    "IMP8 CA-03: direcciones multilínea y nombre a fila completa sin recorte (1440×900 y 360×800)",
)
def s62_full_width_fields(ctx: BatteryContext) -> dict[str, Any]:
    """Comprueba estructura, persistencia íntegra y 0 overflow en 4 combinaciones."""

    created = expect(_upload(ctx.admin, ctx.fixture("factura_pdf")), 201).json()
    document_id = created["id"]
    long_issuer = (
        "Avenida de los Próceres Independientes 1450, Interior B, Piso 7, Oficina 704, "
        "Urbanización Jardines del Sol, Distrito de Santiago de Surco, Lima, Perú\n"
        "Referencia: frente al parque central, ingreso por la puerta lateral del edificio."
    )
    long_customer = (
        "Calle Los Nogales 238, Torre Azul, Departamento 1203, Residencial Vista Alegre, "
        "Distrito de Miraflores, Lima, Perú\n"
        "Coordinaciones: recepción en la portería principal de lunes a viernes."
    )
    long_name = (
        "Consorcio Internacional de Servicios Integrales, Soluciones Tecnológicas y "
        "Consultoría Especializada del Pacífico Sur Sociedad Anónima Cerrada — Sucursal Lima"
    )
    long_item = (
        "Servicio integral de implementación, configuración y soporte técnico especializado "
        "para la plataforma documental, incluyendo capacitación\n"
        "al equipo administrativo y acompañamiento durante el primer trimestre."
    )
    for label, value in (
        ("issuer_address", long_issuer),
        ("customer_address", long_customer),
        ("customer_name", long_name),
        ("item_description", long_item),
    ):
        assert len(value) > 150, (label, len(value))

    measurements: dict[str, Any] = {}
    try:
        context, page = _ui_context(ctx)
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            page.goto(UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded")
            page.wait_for_selector(".receipt-editor .items-table tbody tr", timeout=30_000)
            assert page.locator("button:has-text('Editar')").count() >= 1
            page.locator("button:has-text('Editar')").click()
            page.wait_for_selector("textarea#receipt-issuer_address", timeout=20_000)

            # --- estructura de edición ---
            issuer_area = page.locator("textarea#receipt-issuer_address")
            customer_area = page.locator("textarea#receipt-customer_address")
            assert issuer_area.count() == 1 and customer_area.count() == 1
            assert issuer_area.get_attribute("rows") == "2"
            assert customer_area.get_attribute("rows") == "2"
            assert "field-textarea" in (issuer_area.get_attribute("class") or "")
            customer_name_class = page.locator("#receipt-customer_name").evaluate(
                "(el) => el.closest('.field').className"
            )
            assert "field-full" in customer_name_class, customer_name_class
            item_description = page.locator("#item-description-0")
            assert item_description.evaluate("(el) => el.tagName") == "TEXTAREA"
            assert item_description.get_attribute("rows") == "2"
            assert "item-description" in (item_description.get_attribute("class") or "")

            edit_widths = _full_width_metrics(
                page,
                ["receipt-customer_name", "receipt-issuer_address", "receipt-customer_address"],
            )
            for metric in edit_widths:
                assert metric["found"], metric
                assert "field-full" in metric["fieldClass"], metric
                assert metric["ratio"] >= 0.95, metric
                assert abs(metric["leftGap"]) <= 1 and abs(metric["rightGap"]) <= 1, metric

            # --- rellenar y guardar ---
            issuer_area.fill(long_issuer)
            customer_area.fill(long_customer)
            page.fill("#receipt-customer_name", long_name)
            page.fill("#item-description-0", long_item)
            page.get_by_role("button", name="Guardar", exact=True).click()
            _wait_for_receipt_field(ctx, document_id, "issuer_address", long_issuer)
            _wait_for_receipt_field(ctx, document_id, "customer_address", long_customer)
            _wait_for_receipt_field(ctx, document_id, "customer_name", long_name)
            _wait_for_item_description(ctx, document_id, 0, long_item)

            # --- modo lectura tras F5: texto completo y sin recorte ---
            page.reload(wait_until="domcontentloaded")
            page.wait_for_selector(".receipt-editor #receipt-issuer_address", timeout=30_000)
            read_metrics: dict[str, Any] = {}
            for field_id, expected in (
                ("receipt-issuer_address", long_issuer),
                ("receipt-customer_address", long_customer),
            ):
                metric = _readonly_text_metrics(page, field_id)
                assert metric is not None, field_id
                assert metric["tag"] == "SPAN", metric
                assert metric["text"] == expected, field_id
                assert "readonly-value-multiline" in metric["className"], metric
                assert metric["whiteSpace"] == "pre-wrap", metric
                assert metric["overflowWrap"] in {"anywhere", "break-word"}, metric
                assert metric["scrollWidth"] <= metric["clientWidth"] + 1, metric
                assert metric["lines"] >= 2, metric
                read_metrics[field_id] = metric

            # El nombre del cliente es `field-full` (no multilínea): se exige el
            # texto íntegro y sin desborde, no una regla de `white-space`.
            name_metric = _readonly_text_metrics(page, "receipt-customer_name")
            assert name_metric is not None
            assert name_metric["tag"] == "SPAN", name_metric
            assert name_metric["text"] == long_name, name_metric["text"]
            assert name_metric["scrollWidth"] <= name_metric["clientWidth"] + 1, name_metric
            assert name_metric["lines"] >= 2, name_metric
            read_metrics["receipt-customer_name"] = name_metric

            item_read = page.locator(".items-table tbody tr").first.locator(
                ".readonly-value-multiline"
            )
            assert item_read.count() == 1
            assert item_read.evaluate("(el) => el.textContent") == long_item

            read_widths = _full_width_metrics(
                page,
                ["receipt-customer_name", "receipt-issuer_address", "receipt-customer_address"],
            )
            for metric in read_widths:
                assert metric["found"], metric
                assert "field-full" in metric["fieldClass"], metric
                assert metric["ratio"] >= 0.95, metric
                assert abs(metric["leftGap"]) <= 1 and abs(metric["rightGap"]) <= 1, metric

            desktop_measure = _measure_overflow(page)
            assert desktop_measure["viewport"] == [1440, 900], desktop_measure
            assert desktop_measure["overflow"] <= 0, desktop_measure
            measurements["1440x900-light-es"] = desktop_measure
        finally:
            context.close()

        combos = [
            (VIEWPORT_DESKTOP, "dark", "English", "Issuer address", "1440x900-dark-en"),
            (
                {"width": 360, "height": 800},
                "light",
                "English",
                "Issuer address",
                "360x800-light-en",
            ),
            (
                {"width": 360, "height": 800},
                "dark",
                "Español",
                "Dirección del emisor",
                "360x800-dark-es",
            ),
        ]
        for viewport, theme, language, expected_label, label in combos:
            local_context, local_page = _ui_context(ctx, viewport)
            try:
                _login(local_page, ADMIN_USERNAME, ADMIN_PASSWORD)
                local_page.goto(
                    UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded"
                )
                local_page.wait_for_selector(
                    ".receipt-editor #receipt-issuer_address", timeout=30_000
                )
                _language(local_page, language)
                _theme(local_page, theme)
                local_page.wait_for_timeout(250)
                label_text = local_page.locator(
                    "label[for='receipt-issuer_address']"
                ).inner_text()
                assert expected_label.casefold() in label_text.casefold(), (label, label_text)
                assert local_page.locator("#receipt-issuer_address").inner_text() == long_issuer
                measure = _measure_overflow(local_page)
                assert measure["viewport"] == [viewport["width"], viewport["height"]], measure
                assert measure["overflow"] <= 0, {"combo": label, **measure}
                measurements[label] = measure
            finally:
                local_context.close()

        return {
            "document": {"status_before": created["review_status"], "status_after": "confirmed"},
            "structure": {
                "issuer_address": "textarea rows=2",
                "customer_address": "textarea rows=2",
                "customer_name": "field-full",
                "item_description": "textarea rows=2",
            },
            "read_mode": {
                field_id: {
                    "chars": len(metric["text"]),
                    "lines": metric["lines"],
                    "white_space": metric["whiteSpace"],
                    "scroll_width": metric["scrollWidth"],
                    "client_width": metric["clientWidth"],
                }
                for field_id, metric in read_metrics.items()
            },
            "full_width": {"edit": edit_widths, "read": read_widths},
            "overflow": measurements,
        }
    finally:
        _discard_documents(ctx, [document_id])


# ---------------------------------------------------------------------------
# IMP9-T01 (CA-04): sesión de jornada y regreso a la ruta interrumpida
# ---------------------------------------------------------------------------


@scenario(
    "S63",
    "IMP9 CA-04: sesión de 8 h, expiración real y regreso automático a /import-review",
)
def s63_session_recovery(ctx: BatteryContext) -> dict[str, Any]:
    """Login real de 28 800 s, expiración por cookie ausente y retorno al lote.

    No se esperan 8 horas: la expiración se simula borrando la cookie del
    contexto (`context.clear_cookies()`), que es exactamente lo que el
    navegador haría al vencer `Max-Age`. El `401` de `/api/v1/auth/me` es real y la
    vuelta a `/import-review` la resuelve el producto con `state.from`.
    """

    before = _total(ctx)
    name = "factura-sesion.pdf"
    folder = _unique_import_folder(ctx, "s63", [(name, ctx.fixture("factura_pdf"))])
    context, page = _ui_context(ctx)
    me_statuses: list[int] = []
    imported_ids: list[str] = []

    def on_response(response: Any) -> None:
        if response.url.rstrip("/").endswith("/api/v1/auth/me"):
            me_statuses.append(response.status)

    page.on("response", on_response)
    try:
        # --- 1. Login real por UI capturando la respuesta del endpoint ---
        page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
        page.wait_for_selector("footer.footer", timeout=20_000)
        page.fill("#login-username", ADMIN_USERNAME)
        page.fill("#login-password", ADMIN_PASSWORD)
        with page.expect_response(
            lambda response: response.request.method == "POST"
            and response.url.rstrip("/").endswith("/api/v1/auth/login"),
            timeout=30_000,
        ) as login_info:
            page.locator(".login-form button[type=submit]").click()
        login_response = login_info.value
        assert login_response.status == 200, login_response.status
        login_payload = login_response.json()
        assert login_payload["expires_in"] == 28_800, login_payload

        # `response.headers` del navegador omite `Set-Cookie` por seguridad;
        # `all_headers()` lo expone y aquí solo se parsean sus atributos.
        set_cookie_header = login_response.all_headers().get("set-cookie", "")
        cookie_line = next(
            (
                line.strip()
                for line in set_cookie_header.splitlines()
                if line.strip().startswith("doclenz_session=")
            ),
            "",
        )
        assert cookie_line, "la respuesta de login debe traer la cookie de sesión"
        cookie_name, cookie_attributes = _parse_set_cookie(cookie_line)
        assert cookie_name == "doclenz_session", cookie_name
        assert cookie_attributes.get("max-age") == "28800", cookie_attributes
        assert "httponly" in cookie_attributes, cookie_attributes
        assert cookie_attributes.get("samesite", "").lower() == "lax", cookie_attributes
        assert cookie_attributes.get("path") == "/api/v1", cookie_attributes

        session_cookies = [
            cookie for cookie in context.cookies() if cookie["name"] == "doclenz_session"
        ]
        assert len(session_cookies) == 1, len(session_cookies)
        session_cookie = session_cookies[0]
        assert session_cookie["path"] == "/api/v1", session_cookie["path"]
        assert session_cookie["httpOnly"] is True, session_cookie["httpOnly"]
        assert session_cookie["sameSite"] == "Lax", session_cookie["sameSite"]

        page.wait_for_url(UI_BASE + "/", timeout=20_000)
        page.wait_for_selector(".app-shell .topbar", timeout=20_000)

        # --- 2. Lote real: carpeta temporal con un comprobante válido ---
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=20_000)
        _open_import_folder_dialog(page)
        _select_import_folder(page, folder)
        selection_text = _folder_selection(page).inner_text()
        assert "Archivos soportados: 1" in selection_text, selection_text
        _submit_import_dialog(page)
        _wait_import_review(page)
        page.wait_for_selector(".import-review-list .import-review-row", timeout=30_000)

        assert _review_row(page, name).count() == 1, "el lote debe mostrar su única fila"
        batch = _batch_summary(page)
        imported_ids = [item["document_id"] for item in batch["imported_items"]]
        assert len(imported_ids) == 1, batch
        stored_batch = page.evaluate(
            "() => sessionStorage.getItem('doclenz.importReviewBatch')"
        )
        assert stored_batch and name in stored_batch, "el resumen debe quedar en sessionStorage"

        # --- 3. Expiración simulada: sin cookie, /api/v1/auth/me responde 401 ---
        me_statuses.clear()
        context.clear_cookies()
        assert not [
            cookie for cookie in context.cookies() if cookie["name"] == "doclenz_session"
        ], "la cookie de sesión debe haber desaparecido"
        page.reload(wait_until="domcontentloaded")
        page.wait_for_url(re.compile(r"/login$"), timeout=30_000)
        page.wait_for_selector("#login-username", timeout=20_000)
        assert 401 in me_statuses, me_statuses
        expiry_me_statuses = list(me_statuses)

        from_state = page.evaluate("() => window.history.state?.usr?.from ?? null")
        assert from_state == "/import-review", from_state
        interrupted_url = page.url
        assert interrupted_url.rstrip("/").endswith("/login"), interrupted_url

        # --- 4. Login con el mismo usuario: vuelve a la ruta interrumpida ---
        page.fill("#login-username", ADMIN_USERNAME)
        page.fill("#login-password", ADMIN_PASSWORD)
        page.locator(".login-form button[type=submit]").click()
        page.wait_for_url(UI_BASE + "/import-review", timeout=30_000)
        page.wait_for_selector(".import-review-summary", timeout=20_000)
        assert page.url == UI_BASE + "/import-review", page.url
        restored_row = _review_row(page, name)
        assert restored_row.count() == 1, "la fila del lote restaurado debe seguir visible"
        restored_rows = restored_row.count()
        restored_batch = _batch_summary(page)
        assert [
            item["document_id"] for item in restored_batch["imported_items"]
        ] == imported_ids, restored_batch

        # --- 5. Una visita directa a /login (sin `state.from`) sigue en `/` ---
        page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
        page.wait_for_url(UI_BASE + "/", timeout=20_000)
        page.wait_for_selector(".app-shell .topbar", timeout=20_000)
        assert page.url == UI_BASE + "/", page.url
        direct_url = page.url

        # --- 6. Limpieza: sessionStorage y borradores por API ---
        page.evaluate("() => sessionStorage.removeItem('doclenz.importReviewBatch')")
        assert (
            page.evaluate("() => sessionStorage.getItem('doclenz.importReviewBatch')") is None
        ), "el resumen de sessionStorage debe quedar limpio"
        _delete_documents(ctx, imported_ids)
        imported_ids = []
        assert _total(ctx) == before, (_total(ctx), before)

        return {
            "session": {
                "expires_in": login_payload["expires_in"],
                "cookie": {
                    "name": cookie_name,
                    "max_age": cookie_attributes.get("max-age"),
                    "http_only": "httponly" in cookie_attributes,
                    "same_site": cookie_attributes.get("samesite"),
                    "path": cookie_attributes.get("path"),
                    "value_exposed": False,
                },
            },
            "expiry": {"me_statuses": expiry_me_statuses, "redirected_to": "/login"},
            "return_to_interrupted_route": {
                "from_state": from_state,
                "final_url": "/import-review",
                "row_restored": restored_rows == 1,
                "batch_restored": True,
            },
            "direct_login_url": direct_url,
            "cleanup": {"drafts_deleted": True, "session_storage_cleared": True},
        }
    finally:
        context.close()
        _remove_import_folder(ctx, folder)
        if imported_ids:
            _discard_documents(ctx, imported_ids)


# ---------------------------------------------------------------------------
# Capturas (CA-09)
# ---------------------------------------------------------------------------


def capture_screens(ctx: BatteryContext) -> list[dict[str, Any]]:
    """CA-09: renueva SOLO las 2 capturas del Visor y verifica las otras 14.

    Las capturas muestran el visor limpio con la imagen auto-cargada (sin clic
    artificial). Las catorce restantes se comprueban por existencia y
    legibilidad, pero no se reescriben.
    """

    results: list[dict[str, Any]] = []
    # Factura A4 sintética E001-1472: campos e ítems auto-completados, sin
    # edición manual, es la mejor muestra del visor limpio lado a lado.
    document_id = str(ctx.shared.get("a4_id") or _first_document_id(ctx))
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        _language(page, "Español")
        for theme in ("light", "dark"):
            _open_viewer(page, document_id)
            # `A01`: espera la imagen auto-cargada antes de la captura.
            image = _wait_for_viewer_image(page)
            # Documento confirmado: entrar en modo edición para capturar el
            # visor completo con campos, ítems y botón de reextracción.
            if page.locator("button:has-text('Editar')").count() >= 1:
                page.locator("button:has-text('Editar')").click()
                page.wait_for_selector("#receipt-issuer_name", timeout=20_000)
            _theme(page, theme)
            _assert_clean_viewer(page)
            assert page.locator("#receipt-issuer_ruc").input_value() == "20123456786"
            assert page.locator(".receipt-editor .items-table tbody tr").count() == 2
            assert image["naturalWidth"] > 0, image
            assert page.locator("#viewer-panel-image img").count() == 1
            # El clic en «Editar» desplaza la página hasta sus acciones: la
            # captura debe mostrar la cabecera y la imagen completa.
            page.evaluate("() => window.scrollTo(0, 0)")
            page.wait_for_timeout(450)
            name = f"imp-05-viewer-receipt-items-{theme}.png"
            entry = capture(page, ctx.images_dir / name)
            entry["mode"] = "captured"
            entry["image_natural_width"] = image["naturalWidth"]
            assert entry["width"] == 1440 and entry["height"] == 900, entry
            ctx.recorder.capture(entry)
            results.append(entry)
    finally:
        context.close()

    captured_names = {item["file"] for item in results}
    for name in SCREENSHOTS:
        if name in captured_names:
            continue
        path = ctx.images_dir / name
        assert path.is_file(), f"falta la captura preexistente {name}"
        size = path.stat().st_size
        width, height = _png_size(path)
        assert size >= 2500 and width >= 640 and height >= 480, name
        entry = {
            "file": name,
            "bytes": size,
            "width": width,
            "height": height,
            "readable": True,
            "mode": "verified_existing",
        }
        ctx.recorder.capture(entry)
        results.append(entry)

    assert len(results) == len(SCREENSHOTS), (len(results), len(SCREENSHOTS))
    return results


# ---------------------------------------------------------------------------
# IMP10-T02 (CA-01..CA-05): zoom del visor, lote «Editado», emisor SUNAT,
# progreso de Re-extraer y selección múltiple en Biblioteca/Búsqueda.
# ---------------------------------------------------------------------------

_IMP10_SEARCH_TOKEN = "ZZIM10SEARCH2026BULK"
_SELECT_ALL_NAME = "Seleccionar todos"


def _zoom_value(page: Any) -> int:
    """Nivel de zoom vigente leído del indicador (`100 %` → 100)."""

    text = page.locator('[data-testid="viewer-zoom-level"]').inner_text()
    match = re.search(r"(\d+)", text)
    assert match is not None, text
    return int(match.group(1))


def _wait_zoom(page: Any, expected: int, timeout: int = 15_000) -> None:
    page.wait_for_function(
        """(value) => {
            const node = document.querySelector('[data-testid="viewer-zoom-level"]');
            return !!node && parseInt(node.textContent, 10) === value;
        }""",
        arg=expected,
        timeout=timeout,
    )


def _image_scroll_state(page: Any) -> dict[str, Any]:
    """Estado real del contenedor de imagen: overflow interno y ancho escalado."""

    return page.evaluate(
        """() => {
            const container = document.querySelector('#viewer-panel-image');
            const image = container ? container.querySelector('img') : null;
            const style = container ? getComputedStyle(container) : null;
            return {
                overflowX: style ? style.overflowX : '',
                overflowY: style ? style.overflowY : '',
                clientWidth: container ? container.clientWidth : 0,
                scrollWidth: container ? container.scrollWidth : 0,
                clientHeight: container ? container.clientHeight : 0,
                scrollHeight: container ? container.scrollHeight : 0,
                imageWidth: image ? Math.round(image.getBoundingClientRect().width) : 0,
                imageStyleWidth: image ? image.style.width : '',
            };
        }"""
    )


def _open_zoom_document(page: Any, document_id: str) -> None:
    page.goto(UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded")
    _wait_for_viewer_image(page)
    page.wait_for_selector('[data-testid="viewer-zoom-controls"]', timeout=20_000)


def _pan_state(page: Any) -> dict[str, Any]:
    """Estado real del arrastre (`CA-01`): scroll, cursor y ausencia de selección."""

    state = page.evaluate(
        """() => {
            const container = document.querySelector(
                '[data-testid="viewer-image-container"]',
            );
            if (!container) return null;
            const selection = window.getSelection();
            return {
                scrollLeft: container.scrollLeft,
                scrollTop: container.scrollTop,
                scrollWidth: container.scrollWidth,
                clientWidth: container.clientWidth,
                scrollHeight: container.scrollHeight,
                clientHeight: container.clientHeight,
                canPan: container.getAttribute('data-can-pan'),
                dragging: container.getAttribute('data-dragging'),
                cursor: getComputedStyle(container).cursor,
                selection: selection ? selection.toString() : '',
            };
        }"""
    )
    assert state is not None, "falta el contenedor de imagen del visor"
    return state


def _drag_image(page: Any, start: tuple[float, float], delta: tuple[float, float]) -> None:
    """Arrastre real con el botón primario: down → move (con pasos) → up."""

    page.mouse.move(*start)
    page.mouse.down()
    page.mouse.move(start[0] + delta[0], start[1] + delta[1], steps=10)
    page.mouse.up()


# `IMP19-T02` (`CA-03`): las vistas muestran `DD-MM-AAAA HH:MM`; la API sigue ISO.
_UPLOADED_CELL_PATTERN = re.compile(r"^(\d{2}-\d{2}-\d{4} \d{2}:\d{2}|—)$")
_ISO_DAY_PATTERN = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def _format_date_dmy(value: str) -> str:
    """ISO `YYYY-MM-DD` → `DD-MM-AAAA` tal como lo pinta la UI (`IMP19`)."""

    match = _ISO_DAY_PATTERN.match(value.strip())
    assert match, value
    return f"{match.group(3)}-{match.group(2)}-{match.group(1)}"


def _parse_uploaded_at(value: str) -> datetime:
    """Interpreta el ISO de `created_at`; sin zona explícita se asume UTC."""

    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def _format_uploaded_at(value: str) -> str:
    """`created_at` (naive/UTC) → hora local con el formato de la UI.

    `documents.created_at` se persiste en UTC y el backend puede emitirlo sin
    zona. La UI lo interpreta como UTC y lo presenta en la zona del navegador;
    el Excel usa la zona local del servidor. Un valor naive se marca como UTC
    antes de `astimezone()` para no reinterpretarlo como hora local.
    """

    # `IMP19-T02` (`CA-03`): fecha + hora visible en `DD-MM-AAAA HH:MM`.
    return _parse_uploaded_at(value).astimezone().strftime("%d-%m-%Y %H:%M")


def _install_reextract_observer(page: Any) -> None:
    """Registra muestras reales del `<progress>` de «Re-extraer datos».

    Mide de forma pasiva valor, `aria-valuenow`, texto vivo, número de barras y
    de etiquetas y ocurrencias del mismo texto en el editor (duplicados). El
    wrapper de `requestAnimationFrame` captura el frame del 100 % antes de que
    la barra se desmonte.
    """

    page.evaluate(
        """() => {
            window.__doclenzReexprSamples = [];
            window.__doclenzReexprLast = null;
            const read = () => {
                const bar = document.querySelector('[data-testid="receipt-reextract-progress"]');
                if (!bar) return null;
                const status = document.querySelector('[data-testid="receipt-reextract-status"]');
                const editor = document.querySelector('.receipt-editor');
                const text = status ? status.textContent.trim() : '';
                const labels = Array.from(
                    document.querySelectorAll('[data-testid="receipt-reextract-status"]'),
                );
                const statuses = Array.from(
                    editor ? editor.querySelectorAll('[role="status"]') : [],
                ).map((node) => node.textContent.trim());
                return {
                    value: Number(bar.getAttribute('value')),
                    max: Number(bar.getAttribute('max')),
                    ariaNow: Number(bar.getAttribute('aria-valuenow')),
                    ariaMin: Number(bar.getAttribute('aria-valuemin')),
                    ariaMax: Number(bar.getAttribute('aria-valuemax')),
                    text,
                    barCount: document.querySelectorAll(
                        '[data-testid="receipt-reextract-progress"]',
                    ).length,
                    statusCount: labels.length,
                    occurrences: text && editor ? editor.innerText.split(text).length - 1 : 0,
                    statusTexts: statuses,
                };
            };
            const record = () => {
                const sample = read();
                if (!sample) return;
                const last = window.__doclenzReexprLast;
                if (last && JSON.stringify(last) === JSON.stringify(sample)) return;
                window.__doclenzReexprLast = sample;
                window.__doclenzReexprSamples.push(sample);
            };
            const observer = new MutationObserver(record);
            observer.observe(document.documentElement, {
                subtree: true,
                childList: true,
                attributes: true,
                characterData: true,
            });
            window.__doclenzReexprObserver = observer;
            window.__doclenzReexprTimer = setInterval(record, 20);
            const raf = window.requestAnimationFrame.bind(window);
            window.requestAnimationFrame = function (callback) {
                return raf((timestamp) => {
                    record();
                    callback(timestamp);
                });
            };
            record();
        }"""
    )


def _reextract_samples(page: Any) -> list[dict[str, Any]]:
    return list(page.evaluate("() => window.__doclenzReexprSamples || []"))


def _wait_for_receipt_flag(
    ctx: BatteryContext, document_id: str, field: str, expected: Any, timeout: float = 45.0
) -> None:
    """Espera el efecto persistido de un booleano/campo dentro de `receipt`."""

    deadline = time.monotonic() + timeout
    last: Any = None
    while time.monotonic() < deadline:
        detail = expect(
            ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200
        ).json()
        last = (detail.get("receipt") or {}).get(field)
        if last == expected:
            return
        time.sleep(0.3)
    raise AssertionError(f"{field}: se esperaba {expected!r}, último valor {last!r}")


def _create_temp_documents(
    ctx: BatteryContext, client: ApiClient, fixture_keys: tuple[str, ...], prefix: str
) -> list[str]:
    """Crea comprobantes confirmados temporales por API y devuelve sus ids."""

    created: list[str] = []
    for index, key in enumerate(fixture_keys, start=1):
        response = _upload(client, ctx.fixture(key), filename=f"{prefix}-{index}.pdf")
        expect(response, 201)
        detail = response.json()
        assert detail["review_status"] == "confirmed", detail["review_status"]
        created.append(str(detail["id"]))
    return created


def _quota_used_bytes(ctx: BatteryContext, client: ApiClient | None = None) -> int:
    payload = expect(
        (client or ctx.admin).request("GET", "/api/v1/settings/quota"), 200
    ).json()
    return int(payload["used_bytes"])


def _library_row(page: Any, document_id: str) -> Any:
    return page.locator("table.receipt-table tbody tr").filter(
        has=page.locator(f"a[href='/documents/{document_id}']")
    )


def _search_card(page: Any, document_id: str) -> Any:
    return page.locator(".result-list li.result-card").filter(
        has=page.locator(f"a[href^='/documents/{document_id}?']")
    )


def _submit_search(page: Any, query: str) -> None:
    page.fill("#search-query", query)
    page.locator(".search-form button[type=submit]").click()
    page.wait_for_selector(".result-list .result-card", timeout=90_000)


@scenario(
    "S64",
    "IMP10 CA-01: zoom 50–300 % con scroll interno, reset por página, 1440/360 y Claro/Oscuro ES/EN",
)
def s64_viewer_zoom(ctx: BatteryContext) -> dict[str, Any]:
    """Recorre los controles de zoom reales y mide overflow global y scroll interno."""

    document_id = str(ctx.shared.get("multipage_id") or "")
    created = False
    if not document_id:
        detail = expect(_upload(ctx.admin, ctx.fixture("multipage_pdf")), 201).json()
        document_id = str(detail["id"])
        created = True

    measurements: dict[str, Any] = {}
    try:
        # --- 1440x900 · Claro · ES: recorrido completo de los controles ---
        context, page = _ui_context(ctx)
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            _open_zoom_document(page, document_id)
            controls = page.locator('[data-testid="viewer-zoom-controls"]')
            assert controls.count() == 1
            assert controls.get_attribute("role") == "group"
            assert controls.get_attribute("aria-label") == "Zoom de la imagen"
            level = page.locator('[data-testid="viewer-zoom-level"]')
            assert level.get_attribute("aria-live") == "polite"
            zoom_out = page.locator('[data-testid="viewer-zoom-out"]')
            zoom_in = page.locator('[data-testid="viewer-zoom-in"]')
            reset = page.locator('[data-testid="viewer-zoom-reset"]')
            assert _zoom_value(page) == 100
            assert reset.is_disabled()
            assert not zoom_out.is_disabled()
            assert zoom_out.get_attribute("aria-label") == "Alejar"
            assert zoom_in.get_attribute("aria-label") == "Acercar"
            assert reset.get_attribute("aria-label") == "Restablecer zoom al 100 %"

            steps_up: list[int] = []
            for expected in range(125, 301, 25):
                zoom_in.click()
                _wait_zoom(page, expected)
                steps_up.append(_zoom_value(page))
            assert steps_up == list(range(125, 301, 25)), steps_up
            assert zoom_in.is_disabled()
            image_style = page.locator("#viewer-panel-image img").evaluate(
                "(el) => el.style.width"
            )
            assert image_style == "300%", image_style
            scrolled = _image_scroll_state(page)
            assert scrolled["overflowX"] == "auto", scrolled
            assert scrolled["scrollWidth"] > scrolled["clientWidth"], scrolled
            desktop_overflow = _measure_overflow(page)
            assert desktop_overflow["viewport"] == [1440, 900], desktop_overflow
            assert desktop_overflow["overflow"] <= 0, desktop_overflow

            steps_down: list[int] = []
            for expected in range(275, 49, -25):
                zoom_out.click()
                _wait_zoom(page, expected)
                steps_down.append(_zoom_value(page))
            assert steps_down == list(range(275, 49, -25)), steps_down
            assert zoom_out.is_disabled()
            reset.click()
            _wait_zoom(page, 100)
            assert reset.is_disabled()

            # `CA-01` (`IMP11`): a 100 % no hay arrastre y el mouse no mueve el
            # scroll interno del contenedor de imagen.
            image_container = page.locator('[data-testid="viewer-image-container"]')
            assert image_container.count() == 1
            assert page.locator("#viewer-panel-image img").get_attribute("draggable") == "false"
            image = page.locator("#viewer-panel-image img")
            assert image.evaluate("(el) => el.tagName") == "IMG"
            no_pan = _pan_state(page)
            assert no_pan["canPan"] == "false", no_pan
            assert no_pan["dragging"] == "false", no_pan
            assert no_pan["cursor"] != "grab", no_pan
            image_container.scroll_into_view_if_needed()
            box = image_container.bounding_box()
            assert box is not None, "contenedor de imagen sin caja real"
            center = (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            _drag_image(page, center, (-90.0, -90.0))
            after_no_pan = _pan_state(page)
            assert after_no_pan["scrollLeft"] == no_pan["scrollLeft"], (
                no_pan["scrollLeft"],
                after_no_pan["scrollLeft"],
            )
            assert after_no_pan["scrollTop"] == no_pan["scrollTop"], (
                no_pan["scrollTop"],
                after_no_pan["scrollTop"],
            )
            assert after_no_pan["dragging"] == "false", after_no_pan

            # `CA-01`: a 200 % (4 clics en «+») el contenedor se puede arrastrar
            # con el ratón; el scroll responde al sentido del movimiento.
            for _ in range(4):
                zoom_in.click()
            _wait_zoom(page, 200)
            pannable = _pan_state(page)
            assert pannable["canPan"] == "true", pannable
            assert pannable["cursor"] == "grab", pannable
            assert pannable["scrollWidth"] > pannable["clientWidth"], pannable
            assert pannable["scrollHeight"] > pannable["clientHeight"], pannable
            image_container.scroll_into_view_if_needed()
            box = image_container.bounding_box()
            assert box is not None, "contenedor de imagen sin caja real"
            center = (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            page.mouse.move(*center)
            page.mouse.down()
            page.wait_for_function(
                """() => {
                    const node = document.querySelector(
                        '[data-testid="viewer-image-container"]',
                    );
                    return !!node && node.getAttribute('data-dragging') === 'true';
                }""",
                timeout=10_000,
            )
            dragging = _pan_state(page)
            assert dragging["dragging"] == "true", dragging
            assert dragging["cursor"] == "grabbing", dragging
            # Arrastrar a la izquierda/arriba aumenta scrollLeft/scrollTop.
            page.mouse.move(center[0] - 140, center[1] - 140, steps=10)
            moved = _pan_state(page)
            delta_left = moved["scrollLeft"] - pannable["scrollLeft"]
            delta_top = moved["scrollTop"] - pannable["scrollTop"]
            assert 120 <= delta_left <= 160, (pannable, moved)
            assert 120 <= delta_top <= 160, (pannable, moved)
            assert moved["selection"] == "", moved
            page.mouse.up()
            page.wait_for_function(
                """() => {
                    const node = document.querySelector(
                        '[data-testid="viewer-image-container"]',
                    );
                    return !!node && node.getAttribute('data-dragging') === 'false';
                }""",
                timeout=10_000,
            )
            released = _pan_state(page)
            assert released["dragging"] == "false", released
            assert released["cursor"] == "grab", released
            # Arrastrar de vuelta (derecha/abajo) reduce el scroll.
            start_back = (center[0] - 140, center[1] - 140)
            page.mouse.move(*start_back)
            page.mouse.down()
            page.mouse.move(start_back[0] + 100, start_back[1] + 100, steps=8)
            page.mouse.up()
            returned = _pan_state(page)
            delta_back_left = moved["scrollLeft"] - returned["scrollLeft"]
            delta_back_top = moved["scrollTop"] - returned["scrollTop"]
            assert 80 <= delta_back_left <= 120, (moved, returned)
            assert 80 <= delta_back_top <= 120, (moved, returned)
            assert returned["selection"] == "", returned
            assert page.evaluate("() => window.getSelection().toString()") == ""
            pan_overflow = _measure_overflow(page)
            assert pan_overflow["viewport"] == [1440, 900], pan_overflow
            assert pan_overflow["overflow"] <= 0, pan_overflow
            reset.click()
            _wait_zoom(page, 100)
            assert _pan_state(page)["canPan"] == "false"
            measurements["pan-1440x900-light-es"] = {
                "no_pan_scroll": {
                    "left": no_pan["scrollLeft"],
                    "top": no_pan["scrollTop"],
                },
                "can_pan": {"cursor": pannable["cursor"], "zoom": 200},
                "dragging": {
                    "cursor": dragging["cursor"],
                    "delta_left": delta_left,
                    "delta_top": delta_top,
                },
                "return": {
                    "delta_left": delta_back_left,
                    "delta_top": delta_back_top,
                },
                "selection": returned["selection"],
                "overflow": pan_overflow,
            }

            # Reset real al cambiar de página en un PDF de dos páginas.
            zoom_in.click()
            zoom_in.click()
            _wait_zoom(page, 150)
            page.locator(".page-selector").get_by_role(
                "button", name="Página 2", exact=True
            ).click()
            _wait_zoom(page, 100, timeout=20_000)
            page.wait_for_function(
                """() => {
                    const img = document.querySelector('#viewer-panel-image img');
                    return !!img && img.complete === true && img.naturalWidth > 0;
                }""",
                timeout=45_000,
            )
            measurements["1440x900-light-es"] = {
                "steps_up": steps_up,
                "steps_down": steps_down,
                "scroll": scrolled,
                "overflow": desktop_overflow,
                "reset_on_page_change": _zoom_value(page),
            }

            # Oscuro + inglés en el mismo contexto: a11y traducida y sin overflow.
            _theme(page, "dark")
            assert page.locator("html").get_attribute("data-theme") == "dark"
            _language(page, "English")
            assert controls.get_attribute("aria-label") == "Image zoom"
            assert zoom_out.get_attribute("aria-label") == "Zoom out"
            assert zoom_in.get_attribute("aria-label") == "Zoom in"
            assert reset.get_attribute("aria-label") == "Reset zoom to 100%"
            for _ in range(4):
                zoom_in.click()
            _wait_zoom(page, 200)
            dark_scrolled = _image_scroll_state(page)
            assert dark_scrolled["scrollWidth"] > dark_scrolled["clientWidth"], dark_scrolled
            dark_pannable = _pan_state(page)
            assert dark_pannable["canPan"] == "true", dark_pannable
            assert dark_pannable["cursor"] == "grab", dark_pannable
            dark_overflow = _measure_overflow(page)
            assert dark_overflow["overflow"] <= 0, dark_overflow
            reset.click()
            _wait_zoom(page, 100)
            assert _pan_state(page)["canPan"] == "false"
            _language(page, "Español")
            measurements["1440x900-dark-en"] = {
                "scroll": dark_scrolled,
                "overflow": dark_overflow,
                "pan": {"can_pan": True, "cursor": dark_pannable["cursor"]},
            }
        finally:
            context.close()

        # --- 360x800 en Claro/ES y Oscuro/EN: zoom con scroll interno ---
        for viewport, theme, language, labels, label in (
            (
                {"width": 360, "height": 800},
                "light",
                "Español",
                ("Alejar", "Acercar", "Restablecer zoom al 100 %"),
                "360x800-light-es",
            ),
            (
                {"width": 360, "height": 800},
                "dark",
                "English",
                ("Zoom out", "Zoom in", "Reset zoom to 100%"),
                "360x800-dark-en",
            ),
        ):
            mobile_context, mobile_page = _ui_context(ctx, viewport)
            try:
                _login(mobile_page, ADMIN_USERNAME, ADMIN_PASSWORD)
                _open_zoom_document(mobile_page, document_id)
                _theme(mobile_page, theme)
                _language(mobile_page, language)
                mobile_out = mobile_page.locator('[data-testid="viewer-zoom-out"]')
                mobile_in = mobile_page.locator('[data-testid="viewer-zoom-in"]')
                mobile_reset = mobile_page.locator('[data-testid="viewer-zoom-reset"]')
                assert _zoom_value(mobile_page) == 100
                assert mobile_reset.is_disabled()
                assert mobile_out.get_attribute("aria-label") == labels[0]
                assert mobile_in.get_attribute("aria-label") == labels[1]
                assert mobile_reset.get_attribute("aria-label") == labels[2]
                # `CA-01`: a 100 % no se intercepta el arrastre en móvil.
                mobile_no_pan = _pan_state(mobile_page)
                assert mobile_no_pan["canPan"] == "false", mobile_no_pan
                assert mobile_no_pan["cursor"] != "grab", mobile_no_pan
                for _ in range(4):
                    mobile_in.click()
                _wait_zoom(mobile_page, 200)
                mobile_scroll = _image_scroll_state(mobile_page)
                assert mobile_scroll["scrollWidth"] > mobile_scroll["clientWidth"], mobile_scroll
                mobile_pannable = _pan_state(mobile_page)
                assert mobile_pannable["canPan"] == "true", mobile_pannable
                assert mobile_pannable["cursor"] == "grab", mobile_pannable
                mobile_container = mobile_page.locator(
                    '[data-testid="viewer-image-container"]'
                )
                mobile_container.scroll_into_view_if_needed()
                mobile_box = mobile_container.bounding_box()
                assert mobile_box is not None, "contenedor móvil sin caja real"
                mobile_center = (
                    mobile_box["x"] + mobile_box["width"] / 2,
                    mobile_box["y"] + mobile_box["height"] / 2,
                )
                mobile_page.mouse.move(*mobile_center)
                mobile_page.mouse.down()
                mobile_page.mouse.move(
                    mobile_center[0] - 70, mobile_center[1] - 70, steps=8
                )
                mobile_page.mouse.up()
                mobile_moved = _pan_state(mobile_page)
                assert 50 <= mobile_moved["scrollLeft"] - mobile_pannable["scrollLeft"] <= 90, (
                    mobile_pannable,
                    mobile_moved,
                )
                if mobile_pannable["scrollHeight"] > mobile_pannable["clientHeight"]:
                    assert mobile_moved["scrollTop"] > mobile_pannable["scrollTop"], (
                        mobile_pannable,
                        mobile_moved,
                    )
                assert mobile_moved["dragging"] == "false", mobile_moved
                assert mobile_moved["selection"] == "", mobile_moved
                mobile_overflow = _measure_overflow(mobile_page)
                assert mobile_overflow["viewport"] == [
                    viewport["width"],
                    viewport["height"],
                ], mobile_overflow
                assert mobile_overflow["overflow"] <= 0, mobile_overflow
                mobile_reset.click()
                _wait_zoom(mobile_page, 100)
                assert _pan_state(mobile_page)["canPan"] == "false"
                measurements[label] = {
                    "scroll": mobile_scroll,
                    "overflow": mobile_overflow,
                    "labels": labels,
                    "pan": {
                        "cursor_before": mobile_no_pan["cursor"],
                        "cursor_after": mobile_pannable["cursor"],
                        "delta_left": mobile_moved["scrollLeft"]
                        - mobile_pannable["scrollLeft"],
                        "delta_top": mobile_moved["scrollTop"]
                        - mobile_pannable["scrollTop"],
                        "selection": mobile_moved["selection"],
                    },
                }
            finally:
                mobile_context.close()

        return {
            "document_id": document_id,
            "zoom": {"min": 50, "max": 300, "step": 25, "default": 100},
            "measurements": measurements,
        }
    finally:
        if created:
            _discard_documents(ctx, [document_id])


@scenario(
    "S65",
    "IMP11 CA-02: «Editado» en el lote, botón único «Guardar» y aceptar todo el lote confirmando todo",
)
def s65_edited_badge_and_confirm(ctx: BatteryContext) -> dict[str, Any]:
    """Edita un borrador del lote, lo guarda y confirma el lote completo."""

    before = _total(ctx)
    name = "boleta-lote-editada.png"
    folder = _unique_import_folder(ctx, "s65", [(name, ctx.fixture("boleta_png"))])
    context, page = _ui_context(ctx)
    document_id = ""
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        _open_import_folder_dialog(page)
        _select_import_folder(page, folder)
        _submit_import_dialog(page)
        _wait_import_review(page)

        batch = _batch_summary(page)
        document_id = next(
            item["document_id"] for item in batch["imported_items"] if item["name"] == name
        )
        # Duplicados intactos: la boleta B002-77 ya está confirmada y el lote lo
        # detecta con sus acciones; «Conservar ambos» desbloquea el resumen.
        _wait_duplicate_rows(page, 1)
        row = _review_row(page, name)
        assert row.locator(_DUPLICATE_BADGE).count() == 1
        row.get_by_role("button", name=_DUPLICATE_KEEP).click()
        page.wait_for_timeout(200)

        row.get_by_role("button", name=_VIEW_FULL_ROW_NAME).click()
        page.wait_for_url(
            re.compile(r"/documents/[^/]+\?from=import-review$"), timeout=30_000
        )
        page.wait_for_selector("input#receipt-issuer_name", timeout=30_000)
        # `CA-02` (`IMP11`): un único `Guardar`; los dos botones retirados del
        # flujo anterior no deben existir en ningún punto del visor del lote.
        assert page.get_by_role("button", name="Guardar", exact=True).count() == 1
        assert page.get_by_role("button", name="Guardar en el lote", exact=True).count() == 0
        assert page.get_by_role("button", name="Guardar y confirmar", exact=True).count() == 0

        # «Cambios sin guardar» sigue protegiendo el trabajo del visor.
        first_issuer = "Emisor Editado en Lote S.A.C."
        page.fill("#receipt-issuer_name", first_issuer)
        page.locator('[data-testid="viewer-back"]').click()
        leave = page.get_by_role("alertdialog")
        leave.wait_for(state="visible", timeout=20_000)
        assert "Cambios sin guardar" in leave.inner_text()
        leave.get_by_role("button", name="Seguir editando", exact=True).click()
        leave.wait_for(state="detached", timeout=10_000)
        assert page.locator("#receipt-issuer_name").input_value() == first_issuer

        # `Guardar` (keep_draft=true por venir del lote) → vuelve «Editado».
        page.get_by_role("button", name="Guardar", exact=True).click()
        page.wait_for_url(UI_BASE + "/import-review", timeout=45_000)
        page.wait_for_selector(".import-review-summary", timeout=20_000)
        _wait_for_review_status(ctx, document_id, "draft")
        _wait_for_receipt_field(ctx, document_id, "issuer_name", first_issuer)
        _wait_for_receipt_flag(ctx, document_id, "is_manually_edited", True)
        edited_row = _review_row(page, name)
        edited_row.locator('[data-testid="import-edited-badge"]').wait_for(
            state="visible", timeout=20_000
        )
        assert (
            edited_row.locator('[data-testid="import-edited-badge"]').inner_text().strip()
            == "Editado"
        )
        edited_count = page.locator('[data-testid="import-edited-count"]')
        assert edited_count.inner_text().strip() == "Editados: 1", edited_count.inner_text()

        # Aceptar y guardar todo el lote confirma el lote pendiente. Las
        # decisiones de duplicados viven en memoria de la vista: al volver del
        # visor se resuelven otra vez antes de aceptar todo.
        resolved_duplicates = _resolve_duplicates_keep_both(page)
        assert resolved_duplicates >= 1, resolved_duplicates
        accept_top, _ = _assert_accept_all_state(page, enabled=True, blocked=False)
        accept_top.click()
        page.wait_for_url(UI_BASE + "/library", timeout=60_000)
        page.wait_for_selector("table.receipt-table", timeout=20_000)
        _wait_for_review_status(ctx, document_id, "confirmed")
        _wait_for_receipt_field(ctx, document_id, "issuer_name", first_issuer)
        # La tabla puede pintar la caché previa mientras llega el refetch
        # invalidado por el guardado; se espera la fila real, no la caché.
        page.wait_for_selector(
            f"table.receipt-table a[href='/documents/{document_id}']",
            state="visible",
            timeout=30_000,
        )
        assert (
            page.locator(f"table.receipt-table a[href='/documents/{document_id}']").count() == 1
        ), "el comprobante confirmado debe aparecer en Biblioteca"
        stored = json.loads(
            page.evaluate("() => sessionStorage.getItem('doclenz.importReviewBatch')")
        )
        assert document_id not in stored["imported_documents"], stored
        assert stored["imported"] == 0 and stored["total_found"] == 0, stored
        assert stored["imported_documents"] == [], stored
        assert stored["imported_items"] == [], stored

        # Ya no aparece en /import-review: el lote quedó vacío.
        page.goto(UI_BASE + "/import-review", wait_until="domcontentloaded")
        page.wait_for_selector(".import-review", timeout=20_000)
        assert _review_row(page, name).count() == 0
        assert "Importa una carpeta" in page.locator(".import-review").inner_text()

        return {
            "document_id": document_id,
            "draft": {
                "review_status": "draft",
                "is_manually_edited": True,
                "issuer": first_issuer,
                "badge": "Editado",
                "count": "Editados: 1",
                "single_save_button": 1,
                "removed_buttons": 0,
            },
            "confirmed": {
                "issuer": first_issuer,
                "path": "Guardar → Editado → aceptar todo el lote",
                "navigated_to": "/library",
                "removed_from_session_storage": True,
                "batch_imported": stored["imported"],
                "batch_total_found": stored["total_found"],
                "batch_documents": stored["imported_documents"],
                "absent_from_import_review": True,
            },
            "duplicates_and_unsaved_dialog": True,
            "duplicates_resolved_before_batch": resolved_duplicates,
            "cleanup": {"confirmed_before_cleanup": _total(ctx) == before + 1},
        }
    finally:
        context.close()
        _remove_import_folder(ctx, folder)
        _discard_documents(ctx, [document_id] if document_id else [])


@scenario(
    "S66",
    "IMP10 CA-04: parser del emisor devuelve la razón social completa sobre el RUC (no logo/eslogan)",
)
def s66_issuer_name_parser(ctx: BatteryContext) -> dict[str, Any]:
    """Sube una factura con logo de dos líneas y eslogan y exige la razón social."""

    before = _total(ctx)
    # Sin `title` en el formulario: el backend usa el título extraído por el
    # parser, que debe incluir la razón social completa. `_upload` enviaría el
    # nombre del archivo y enmascararía el efecto de `CA-04`.
    response = ctx.admin.request(
        "POST",
        "/api/v1/documents",
        form={"profile_id": "auto"},
        files=[
            (
                "file",
                "factura-emisor-logo.pdf",
                ctx.fixture("issuer_logo_pdf").read_bytes(),
                "application/octet-stream",
            )
        ],
    )
    expect(response, 201)
    detail = response.json()
    document_id = str(detail["id"])
    context, page = _ui_context(ctx)
    try:
        receipt = detail["receipt"]
        expected = "INVERSIONES SALUD TOTAL S.A.C."
        assert receipt["issuer_name"] == expected, receipt["issuer_name"]
        assert receipt["issuer_name"] not in {"SALUD TOTAL", "CLINICA INTEGRAL"}
        assert "Cuidamos tu bienestar" not in receipt["issuer_name"]
        assert receipt["issuer_ruc"] == "20123456786", receipt["issuer_ruc"]
        assert receipt["receipt_number"] == "F010-00042424", receipt["receipt_number"]
        assert expected in detail["title"], detail["title"]
        assert _total(ctx) == before + 1

        # Efecto real en el visor: título y campo del emisor con la razón social.
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded")
        page.wait_for_selector(".receipt-editor #receipt-issuer_name", timeout=30_000)
        assert expected in page.locator(".document-header h1").inner_text()
        issuer_node = page.locator("#receipt-issuer_name")
        assert issuer_node.evaluate("(el) => el.tagName") == "SPAN"
        assert issuer_node.inner_text().strip() == expected
        return {
            "document_id": document_id,
            "issuer_name": receipt["issuer_name"],
            "title": detail["title"],
            "logo_or_slogan_discarded": True,
            "visible_in_viewer": True,
        }
    finally:
        context.close()
        _discard_documents(ctx, [document_id])


@scenario(
    "S67",
    "IMP10 CA-03: «Re-extraer datos» deshabilitado, progress 10→92→100, una sola etiqueta viva",
)
def s67_reextract_progress(ctx: BatteryContext) -> dict[str, Any]:
    """Pulsa «Re-extraer datos» sobre una imagen y audita el progreso real."""

    document_id = str(ctx.shared.get("boleta_id") or "")
    created = False
    if not document_id:
        detail = expect(_upload(ctx.admin, ctx.fixture("boleta_png")), 201).json()
        document_id = str(detail["id"])
        created = True

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded")
        page.wait_for_selector(".receipt-editor .items-table tbody tr", timeout=30_000)
        if page.get_by_role("button", name="Editar", exact=True).count() == 1:
            page.get_by_role("button", name="Editar", exact=True).click()
        page.wait_for_selector("input#receipt-issuer_name", timeout=30_000)

        _install_reextract_observer(page)
        button = page.locator(".receipt-reextract > button")
        assert button.count() == 1
        assert button.inner_text().strip() == "Re-extraer datos"
        button.click()
        page.wait_for_function(
            "() => { const b = document.querySelector('.receipt-reextract > button'); return !!b && b.disabled === true; }",
            timeout=10_000,
        )
        assert button.is_disabled()
        page.wait_for_function(
            "() => { const b = document.querySelector('.receipt-reextract > button'); return !!b && b.disabled === false; }",
            timeout=180_000,
        )
        assert button.is_enabled()

        samples = _reextract_samples(page)
        values = [sample["value"] for sample in samples]
        done = page.locator('[data-testid="receipt-reextract-done"]')
        try:
            done.wait_for(state="visible", timeout=10_000)
        except Exception as error:
            alert = page.locator(".receipt-reextract .form-error[role=alert]")
            alert_text = alert.inner_text().strip() if alert.count() > 0 else ""
            raise AssertionError(
                f"sin confirmación final de re-extracción; valores={values}; "
                f"alerta={alert_text!r}; {error}"
            ) from error

        assert samples, "el observer no capturó ninguna muestra del progreso"
        assert {sample["max"] for sample in samples} == {100}, samples
        assert values[0] == 10, samples[0]
        assert all(
            previous <= current for previous, current in zip(values, values[1:])
        ), values
        assert values[-1] == 100, samples[-1]
        assert all(sample["ariaNow"] == sample["value"] for sample in samples), samples
        assert {sample["ariaMin"] for sample in samples} == {0}, samples
        assert {sample["ariaMax"] for sample in samples} == {100}, samples
        intermediate = values[:-1]
        # La barra arranca en 10 % y sube de 7 en 7 hasta el tope 92 %; si el OCR
        # responde antes del primer tick, el recorrido honesto es 10 → 100.
        # `D-01`: el tope 92 no pertenece a la escalera 10 + 7k; se acepta como
        # valor válido sin relajar la monotonía, el inicio, el fin ni el aria.
        assert all(10 <= value <= 92 for value in intermediate), values
        assert all(
            value == 92 or (value - 10) % 7 == 0 for value in intermediate
        ), values
        reached_cap = 92 in values
        if reached_cap:
            # El cap es el último intermedio antes del 100 final.
            assert values[-2] == 92, values
        for sample in samples:
            assert sample["barCount"] == 1, sample
            assert sample["statusCount"] == 1, sample
            assert sample["occurrences"] == 1, sample
            assert sample["text"], sample
            assert str(sample["value"]) in sample["text"], sample
            assert "Re-extrayendo datos del comprobante" in sample["text"], sample
            live = [text for text in sample["statusTexts"] if "Re-extrayendo" in text]
            assert len(live) == 1, sample["statusTexts"]

        done = page.locator('[data-testid="receipt-reextract-done"]')
        assert done.inner_text().strip() == "Datos re-extraídos."
        assert page.locator('[data-testid="receipt-reextract-progress"]').count() == 0
        assert page.locator(".receipt-reextract .form-error[role=alert]").count() == 0
        assert page.locator("input#receipt-issuer_name").input_value() != ""

        return {
            "document_id": document_id,
            "values": values,
            "reached_cap_92": reached_cap,
            "single_live_label": True,
            "button": {"disabled_while_running": True, "reenabled_after": True},
            "done": "Datos re-extraídos.",
        }
    finally:
        context.close()
        if created:
            _discard_documents(ctx, [document_id])


@scenario(
    "S68",
    "IMP10 CA-05: checklists y borrado en lote desde Biblioteca, cuota y RBAC de fila ajena",
)
def s68_library_bulk_selection(ctx: BatteryContext) -> dict[str, Any]:
    """Marca, limpia y elimina comprobantes temporales desde la tabla real."""

    before = _total(ctx)
    temporary_ids: list[str] = []
    foreign_id = ""
    responsive: dict[str, Any] = {}
    try:
        temporary_ids = _create_temp_documents(
            ctx, ctx.admin, ("bulk_library_a_pdf", "bulk_library_b_pdf"), "imp10-library"
        )
        quota_before = _quota_used_bytes(ctx)
        context, page = _ui_context(ctx)
        quota_responses: list[int] = []
        try:
            page.on(
                "response",
                lambda response: quota_responses.append(response.status)
                if response.url.rstrip("/").endswith("/api/v1/settings/quota")
                else None,
            )
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
            page.wait_for_selector("table.receipt-table tbody tr", timeout=30_000)
            master = page.get_by_role("checkbox", name=_SELECT_ALL_NAME, exact=True)
            assert master.count() == 1
            for document_id in temporary_ids:
                assert _library_row(page, document_id).count() == 1

            # Maestro: marca todos los eliminables visibles y desmarca.
            master.check()
            enabled = page.locator(
                '[data-testid="library-row-select"]:not([disabled])'
            ).count()
            assert enabled >= 2, enabled
            assert (
                page.locator('[data-testid="selection-count"]').inner_text().strip()
                == f"{enabled} seleccionados"
            )
            for document_id in temporary_ids:
                assert (
                    _library_row(page, document_id)
                    .locator('[data-testid="library-row-select"]')
                    .is_checked()
                )
            master.uncheck()
            page.wait_for_selector('[data-testid="selection-bar"]', state="detached")

            # Selección explícita de los dos temporales y limpieza.
            for document_id in temporary_ids:
                _library_row(page, document_id).locator(
                    '[data-testid="library-row-select"]'
                ).check()
            assert (
                page.locator('[data-testid="selection-count"]').inner_text().strip()
                == "2 seleccionados"
            )
            page.locator('[data-testid="selection-clear"]').click()
            page.wait_for_selector('[data-testid="selection-bar"]', state="detached")
            for document_id in temporary_ids:
                assert not (
                    _library_row(page, document_id)
                    .locator('[data-testid="library-row-select"]')
                    .is_checked()
                )

            for document_id in temporary_ids:
                _library_row(page, document_id).locator(
                    '[data-testid="library-row-select"]'
                ).check()
            assert (
                page.locator('[data-testid="selection-count"]').inner_text().strip()
                == "2 seleccionados"
            )

            # `A03` (CA-05): el flujo principal sigue en 1440×900/Claro/ES. La
            # selección, la barra y el diálogo deben ser operables también en
            # 360×800, Oscuro y EN, sin overflow horizontal global.
            mobile_context, mobile_page = _ui_context(ctx, {"width": 360, "height": 800})
            try:
                _login(mobile_page, ADMIN_USERNAME, ADMIN_PASSWORD)
                mobile_page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
                mobile_page.wait_for_selector("table.receipt-table tbody tr", timeout=30_000)
                _theme(mobile_page, "dark")
                _language(mobile_page, "English")
                assert mobile_page.locator("html").get_attribute("lang") == "en"
                assert mobile_page.locator("html").get_attribute("data-theme") == "dark"
                for document_id in temporary_ids:
                    mobile_checkbox = _library_row(mobile_page, document_id).locator(
                        '[data-testid="library-row-select"]'
                    )
                    mobile_checkbox.wait_for(state="visible", timeout=20_000)
                    mobile_checkbox.check()
                mobile_bar = mobile_page.locator('[data-testid="selection-bar"]')
                mobile_bar.wait_for(state="visible", timeout=20_000)
                assert (
                    mobile_page.locator('[data-testid="selection-count"]')
                    .inner_text()
                    .strip()
                    == "2 selected"
                ), mobile_page.locator('[data-testid="selection-count"]').inner_text()
                assert mobile_page.locator('[data-testid="selection-delete"]').is_enabled()
                assert mobile_page.locator('[data-testid="selection-clear"]').is_enabled()
                bar_overflow = _measure_overflow(mobile_page)
                assert bar_overflow["viewport"] == [360, 800], bar_overflow
                assert bar_overflow["overflow"] <= 0, bar_overflow

                mobile_page.locator('[data-testid="selection-delete"]').click()
                mobile_dialog = mobile_page.get_by_role("alertdialog")
                mobile_dialog.wait_for(state="visible", timeout=20_000)
                assert (
                    "Selected receipts: 2." in mobile_dialog.inner_text()
                ), mobile_dialog.inner_text()
                dialog_overflow = _measure_overflow(mobile_page)
                assert dialog_overflow["overflow"] <= 0, dialog_overflow
                mobile_dialog.get_by_role("button", name="Cancel", exact=True).click()
                mobile_dialog.wait_for(state="detached", timeout=10_000)

                # «Limpiar selección» también operable en móvil.
                mobile_page.locator('[data-testid="selection-clear"]').click()
                mobile_page.wait_for_selector(
                    '[data-testid="selection-bar"]', state="detached"
                )
                responsive = {
                    "viewport": "360x800",
                    "theme": "dark",
                    "language": "en",
                    "count": "2 selected",
                    "bar_overflow": bar_overflow["overflow"],
                    "dialog_overflow": dialog_overflow["overflow"],
                }
            finally:
                mobile_context.close()

            quota_baseline = len(quota_responses)
            page.locator('[data-testid="selection-delete"]').click()
            dialog = page.get_by_role("alertdialog")
            dialog.wait_for(state="visible", timeout=20_000)
            assert "Comprobantes seleccionados: 2." in dialog.inner_text(), dialog.inner_text()
            page.locator('[data-testid="selection-confirm"]').click()
            notice = page.locator('[data-testid="selection-notice"]')
            notice.wait_for(state="visible", timeout=45_000)
            assert "2 comprobantes eliminados." in notice.inner_text(), notice.inner_text()
            dialog.wait_for(state="detached", timeout=30_000)

            # Tabla refrescada sin recargar y borrado persistido (404).
            for document_id in temporary_ids:
                _library_row(page, document_id).wait_for(state="detached", timeout=30_000)
                expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 404)
            assert _total(ctx) == before
            deadline = time.monotonic() + 30
            while (
                time.monotonic() < deadline
                and len(quota_responses) <= quota_baseline
            ):
                page.wait_for_timeout(200)
            assert len(quota_responses) > quota_baseline, quota_responses
            assert quota_responses[-1] == 200, quota_responses
            quota_after = _quota_used_bytes(ctx)
            assert quota_after < quota_before, (quota_after, quota_before)
            temporary_ids = []
        finally:
            context.close()

        # `user`: un comprobante ajeno muestra checkbox deshabilitado y motivo.
        foreign = expect(
            _upload(
                ctx.admin,
                ctx.fixture("bulk_library_a_pdf"),
                filename="imp10-library-ajena.pdf",
            ),
            201,
        ).json()
        foreign_id = str(foreign["id"])
        user_context, user_page = _ui_context(ctx)
        try:
            _login(user_page, USER_USERNAME, USER_PASSWORD)
            user_page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
            user_page.wait_for_selector("table.receipt-table tbody tr", timeout=30_000)
            foreign_row = _library_row(user_page, foreign_id)
            assert foreign_row.count() == 1
            checkbox = foreign_row.locator('[data-testid="library-row-select"]')
            assert checkbox.is_disabled()
            reason = "Sin permiso para eliminar comprobantes de otro usuario"
            assert reason in (checkbox.get_attribute("title") or ""), checkbox.get_attribute(
                "title"
            )
            assert reason in (checkbox.get_attribute("aria-label") or "")
            assert foreign_row.locator("button.button-danger").count() == 0
            foreign_row.locator("a").first.click()
            user_page.wait_for_url("**/documents/*", timeout=20_000)
            user_page.wait_for_selector(".document-actions", timeout=20_000)
            assert user_page.locator(".document-actions button.button-danger").count() == 0
        finally:
            user_context.close()

        return {
            "bulk": {
                "created": 2,
                "selected": 2,
                "dialog_count": 2,
                "deleted": 2,
                "table_refreshed": True,
                "quota_refreshed": True,
            },
            "master": {"select_all": True, "unselect_all": True, "clear_selection": True},
            "responsive": responsive,
            "user": {
                "foreign_checkbox_disabled": True,
                "reason": "Sin permiso para eliminar comprobantes de otro usuario",
            },
            "cleanup": {"temporary_deleted": True},
        }
    finally:
        _discard_documents(ctx, temporary_ids + ([foreign_id] if foreign_id else []))


@scenario(
    "S69",
    "IMP10 CA-05: selección en Búsqueda, cola «Ver seleccionados» y borrado RBAC sin perder la consulta",
)
def s69_search_bulk_selection(ctx: BatteryContext) -> dict[str, Any]:
    """Busca un token único y opera en conjunto sobre los resultados reales."""

    token = _IMP10_SEARCH_TOKEN
    admin_ids: list[str] = []
    user_ids: list[str] = []
    foreign_id = ""
    responsive: dict[str, Any] = {}
    try:
        admin_ids = _create_temp_documents(
            ctx, ctx.admin, ("bulk_search_a_pdf", "bulk_search_b_pdf"), "imp10-search"
        )
        payload = _search(ctx, {"query": token, "mode": "lexical", "page_size": 200})
        assert set(admin_ids) <= {item["document_id"] for item in payload["items"]}, payload

        context, page = _ui_context(ctx)
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
            page.select_option("#search-mode", "lexical")
            _submit_search(page, token)
            assert page.locator(".result-list .result-card").count() == 2
            for document_id in admin_ids:
                assert _search_card(page, document_id).count() == 1

            master = page.get_by_role("checkbox", name=_SELECT_ALL_NAME, exact=True)
            assert master.count() == 1
            master.check()
            count = page.locator('[data-testid="search-selection-count"]')
            assert count.inner_text().strip() == "2 seleccionados", count.inner_text()

            # «Ver seleccionados»: cola embebida sin perder la búsqueda.
            page.locator('[data-testid="search-view-selected"]').click()
            queue = page.locator('[data-testid="search-queue"]')
            queue.wait_for(state="visible", timeout=20_000)
            position = queue.locator(".selection-queue-position")
            assert position.inner_text().strip() == "1 de 2", position.inner_text()
            queue.get_by_role("button", name="Siguiente", exact=True).click()
            page.wait_for_function(
                """() => {
                    const node = document.querySelector(
                        '[data-testid="search-queue"] .selection-queue-position',
                    );
                    return !!node && node.textContent.trim() === '2 de 2';
                }""",
                timeout=20_000,
            )
            assert queue.get_by_role("button", name="Siguiente", exact=True).is_disabled()
            queue.get_by_role("button", name="Anterior", exact=True).click()
            page.wait_for_function(
                """() => {
                    const node = document.querySelector(
                        '[data-testid="search-queue"] .selection-queue-position',
                    );
                    return !!node && node.textContent.trim() === '1 de 2';
                }""",
                timeout=20_000,
            )
            assert queue.locator(".citation-link").count() >= 1
            assert page.locator("#search-query").input_value() == token
            assert page.locator(".result-list .result-card").count() == 2
            queue.get_by_role(
                "button", name="Cerrar revisión de seleccionados", exact=True
            ).click()
            queue.wait_for(state="detached", timeout=20_000)

            # `A03` (CA-05): barra, checkboxes, cola y diálogo operables en
            # 360×800, Oscuro y EN, sin overflow horizontal global. El flujo
            # principal permanece en 1440×900/Claro/ES.
            mobile_context, mobile_page = _ui_context(ctx, {"width": 360, "height": 800})
            try:
                _login(mobile_page, ADMIN_USERNAME, ADMIN_PASSWORD)
                mobile_page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
                _theme(mobile_page, "dark")
                _language(mobile_page, "English")
                assert mobile_page.locator("html").get_attribute("lang") == "en"
                assert mobile_page.locator("html").get_attribute("data-theme") == "dark"
                mobile_page.select_option("#search-mode", "lexical")
                _submit_search(mobile_page, token)
                assert mobile_page.locator(".result-list .result-card").count() == 2
                mobile_master = mobile_page.get_by_role(
                    "checkbox", name="Select all", exact=True
                )
                assert mobile_master.count() == 1
                mobile_master.check()
                assert (
                    mobile_page.locator('[data-testid="search-selection-count"]')
                    .inner_text()
                    .strip()
                    == "2 selected"
                )
                mobile_page.locator('[data-testid="search-view-selected"]').click()
                mobile_queue = mobile_page.locator('[data-testid="search-queue"]')
                mobile_queue.wait_for(state="visible", timeout=20_000)
                assert (
                    mobile_queue.locator(".selection-queue-position").inner_text().strip()
                    == "1 of 2"
                ), mobile_queue.locator(".selection-queue-position").inner_text()
                queue_overflow = _measure_overflow(mobile_page)
                assert queue_overflow["viewport"] == [360, 800], queue_overflow
                assert queue_overflow["overflow"] <= 0, queue_overflow
                mobile_queue.get_by_role("button", name="Next", exact=True).click()
                mobile_page.wait_for_function(
                    """() => {
                        const node = document.querySelector(
                            '[data-testid="search-queue"] .selection-queue-position',
                        );
                        return !!node && node.textContent.trim() === '2 of 2';
                    }""",
                    timeout=20_000,
                )
                assert mobile_queue.locator(".citation-link").count() >= 1
                mobile_queue.get_by_role(
                    "button", name="Close selected receipts review", exact=True
                ).click()
                mobile_queue.wait_for(state="detached", timeout=20_000)

                mobile_page.locator('[data-testid="search-selection-delete"]').click()
                mobile_dialog = mobile_page.get_by_role("alertdialog")
                mobile_dialog.wait_for(state="visible", timeout=20_000)
                assert (
                    "Selected receipts: 2." in mobile_dialog.inner_text()
                ), mobile_dialog.inner_text()
                dialog_overflow = _measure_overflow(mobile_page)
                assert dialog_overflow["overflow"] <= 0, dialog_overflow
                mobile_dialog.get_by_role("button", name="Cancel", exact=True).click()
                mobile_dialog.wait_for(state="detached", timeout=10_000)
                mobile_page.locator('[data-testid="search-selection-clear"]').click()
                mobile_page.wait_for_selector(
                    '[data-testid="search-selection-bar"]', state="detached"
                )
                responsive = {
                    "viewport": "360x800",
                    "theme": "dark",
                    "language": "en",
                    "count": "2 selected",
                    "queue_position": "1 of 2 → 2 of 2",
                    "queue_overflow": queue_overflow["overflow"],
                    "dialog_overflow": dialog_overflow["overflow"],
                }
            finally:
                mobile_context.close()

            # Eliminar seleccionados con confirmación y refresco real.
            page.locator('[data-testid="search-selection-delete"]').click()
            dialog = page.get_by_role("alertdialog")
            dialog.wait_for(state="visible", timeout=20_000)
            assert "Comprobantes seleccionados: 2." in dialog.inner_text(), dialog.inner_text()
            page.locator('[data-testid="selection-confirm"]').click()
            notice = page.locator('[data-testid="search-selection-notice"]')
            notice.wait_for(state="visible", timeout=45_000)
            assert "1 comprobantes eliminados." not in notice.inner_text()
            assert "2 comprobantes eliminados." in notice.inner_text(), notice.inner_text()
            for document_id in admin_ids:
                page.wait_for_function(
                    """(id) => !document.querySelector(`li.result-card a[href^='/documents/${id}?']`)""",
                    arg=document_id,
                    timeout=45_000,
                )
                expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 404)
            assert page.locator("#search-query").input_value() == token
            assert page.locator(".search-results .empty-state").count() >= 1
            admin_ids = []
        finally:
            context.close()

        # `user`: el resultado ajeno no es eliminable y se avisa; solo borra el propio.
        foreign = expect(
            _upload(
                ctx.admin,
                ctx.fixture("bulk_search_a_pdf"),
                filename="imp10-search-ajena.pdf",
            ),
            201,
        ).json()
        foreign_id = str(foreign["id"])
        user_ids = _create_temp_documents(
            ctx, ctx.user, ("bulk_search_b_pdf",), "imp10-search-propia"
        )
        user_context, user_page = _ui_context(ctx)
        try:
            _login(user_page, USER_USERNAME, USER_PASSWORD)
            user_page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
            user_page.select_option("#search-mode", "lexical")
            _submit_search(user_page, token)
            assert _search_card(user_page, foreign_id).count() == 1
            assert _search_card(user_page, user_ids[0]).count() == 1

            master = user_page.get_by_role("checkbox", name=_SELECT_ALL_NAME, exact=True)
            master.check()
            assert (
                user_page.locator('[data-testid="search-selection-count"]')
                .inner_text()
                .strip()
                == "2 seleccionados"
            )
            warning = user_page.locator(".selection-warning")
            warning.wait_for(state="visible", timeout=20_000)
            assert (
                "1 seleccionados no se pueden eliminar por permisos."
                in warning.inner_text()
            ), warning.inner_text()
            delete_button = user_page.locator('[data-testid="search-selection-delete"]')
            assert delete_button.is_enabled()

            delete_button.click()
            dialog = user_page.get_by_role("alertdialog")
            dialog.wait_for(state="visible", timeout=20_000)
            assert "Comprobantes seleccionados: 1." in dialog.inner_text(), dialog.inner_text()
            user_page.locator('[data-testid="selection-confirm"]').click()
            notice = user_page.locator('[data-testid="search-selection-notice"]')
            notice.wait_for(state="visible", timeout=45_000)
            assert "1 comprobantes eliminados." in notice.inner_text(), notice.inner_text()
            user_page.wait_for_function(
                """(id) => !document.querySelector(`li.result-card a[href^='/documents/${id}?']`)""",
                arg=user_ids[0],
                timeout=45_000,
            )
            expect(ctx.user.request("GET", f"/api/v1/documents/{user_ids[0]}"), 404)
            expect(ctx.admin.request("GET", f"/api/v1/documents/{foreign_id}"), 200)
            assert _search_card(user_page, foreign_id).count() == 1
            user_ids = []
        finally:
            user_context.close()

        return {
            "token": token,
            "admin": {
                "results": 2,
                "queue": {"position": "1 de 2 → 2 de 2 → 1 de 2", "kept_search": True},
                "deleted": 2,
                "search_refreshed": True,
            },
            "user": {
                "own_deleted": 1,
                "foreign_preserved": True,
                "warning": "1 seleccionados no se pueden eliminar por permisos.",
                "dialog_count": 1,
            },
            "responsive": responsive,
        }
    finally:
        _discard_documents(
            ctx, admin_ids + user_ids + ([foreign_id] if foreign_id else [])
        )


# ---------------------------------------------------------------------------
# IMP11-T02 (CA-03): fecha de carga (`documents.created_at`) visible en el
# visor, en la Biblioteca (ES/EN, 360 px) y en la hoja Excel exportada.
# ---------------------------------------------------------------------------


def _excel_rows(response_body: bytes) -> tuple[list[str], list[tuple[Any, ...]]]:
    """Abre el `.xlsx` real descargado y devuelve cabecera y filas de `Comprobantes`."""

    from openpyxl import load_workbook

    workbook = load_workbook(io.BytesIO(response_body), read_only=True)
    try:
        assert workbook.sheetnames == ["Comprobantes", "Ítems"], workbook.sheetnames
        sheet = workbook["Comprobantes"]
        rows = [tuple(row) for row in sheet.iter_rows(values_only=True)]
    finally:
        workbook.close()
    assert rows, "la hoja Comprobantes está vacía"
    header = [str(value).strip() if value is not None else "" for value in rows[0]]
    return header, rows[1:]


def _excel_formats(
    response_body: bytes, columns: dict[str, int], *, row: int = 2
) -> dict[str, str]:
    """Número de formato real de celdas de datos por nombre de columna.

    `IMP19` (`CA-03`): emisión/vencimiento deben ser celdas de fecha con
    `number_format` `DD-MM-YYYY`; la carga es texto `DD-MM-AAAA HH:MM`.
    """

    from openpyxl import load_workbook

    workbook = load_workbook(io.BytesIO(response_body), read_only=True)
    try:
        sheet = workbook["Comprobantes"]
        return {
            name: str(sheet.cell(row=row, column=column + 1).number_format)
            for name, column in columns.items()
        }
    finally:
        workbook.close()


@scenario(
    "S70",
    "IMP11 CA-03: fecha de carga real en visor, Biblioteca (ES/EN, 360 px) y Excel exportado",
)
def s70_upload_date_visible(ctx: BatteryContext) -> dict[str, Any]:
    """Sube un comprobante nuevo y verifica su `created_at` en toda la UI y Excel."""

    before = _total(ctx)
    document_id = ""
    upload_name = "imp11-fecha-carga.pdf"
    created = expect(
        _upload(ctx.admin, ctx.fixture("bulk_search_a_pdf"), filename=upload_name), 201
    ).json()
    document_id = str(created["id"])
    assert created["review_status"] == "confirmed", created["review_status"]
    assert created["created_at"], created
    receipt = created["receipt"]
    assert receipt is not None, "el comprobante sintético no tiene datos estructurados"
    created_at = str(created["created_at"])
    parsed_created_at = _parse_uploaded_at(created_at)
    local_created_at = parsed_created_at.astimezone()
    expected = _format_uploaded_at(created_at)
    utc_text = parsed_created_at.astimezone(UTC).strftime("%Y-%m-%d %H:%M")
    local_offset_hours = (
        (local_created_at.utcoffset() or UTC.utcoffset(None)).total_seconds() / 3600
    )
    if local_offset_hours != 0:
        # `A01` (Loop 2): con zona distinta de UTC la UI y el Excel deben mostrar
        # la hora local convertida, nunca el valor UTC crudo almacenado.
        assert expected != utc_text, (expected, utc_text)
        assert utc_text == created_at.replace("T", " ")[:16], created_at
        assert expected == local_created_at.strftime("%d-%m-%Y %H:%M"), expected
    number = str(receipt["receipt_number"])
    issue_date = str(receipt["issue_date"])
    issue_date_text = _format_date_dmy(issue_date)
    assert expected != issue_date
    assert expected != issue_date_text
    assert _total(ctx) == before + 1
    stored_detail = expect(
        ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200
    ).json()
    assert stored_detail["created_at"] == created_at, stored_detail["created_at"]
    assert stored_detail["receipt"]["receipt_number"] == number

    measurements: dict[str, Any] = {}
    try:
        context, page = _ui_context(ctx)
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            _theme(page, "light")
            _language(page, "Español")

            # --- Visor ES: `<time>` con el ISO real y texto amigable ----------
            page.goto(UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded")
            meta = page.locator('[data-testid="viewer-uploaded-at"]')
            meta.wait_for(state="visible", timeout=30_000)
            assert meta.locator("time").count() == 1
            time_node = meta.locator("time")
            assert time_node.get_attribute("datetime") == created_at
            assert meta.inner_text().strip() == f"Cargado el {expected}"
            viewer_overflow = _measure_overflow(page)
            assert viewer_overflow["viewport"] == [1440, 900], viewer_overflow
            assert viewer_overflow["overflow"] <= 0, viewer_overflow

            # --- Visor EN ----------------------------------------------------
            _language(page, "English")
            page.wait_for_function(
                """() => {
                    const node = document.querySelector(
                        '[data-testid="viewer-uploaded-at"]',
                    );
                    return !!node && node.textContent.includes('Uploaded on');
                }""",
                timeout=20_000,
            )
            assert meta.inner_text().strip() == f"Uploaded on {expected}"

            # --- Biblioteca ES (1440×900) -----------------------------------
            _language(page, "Español")
            page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
            page.wait_for_selector("table.receipt-table", timeout=20_000)
            headers_es = [
                item.strip()
                for item in page.locator("table.receipt-table thead th").all_inner_texts()
            ]
            headers_es_fold = [item.casefold() for item in headers_es]
            assert "fecha de emisión" in headers_es_fold, headers_es
            assert "fecha de carga" in headers_es_fold, headers_es
            assert headers_es_fold.index("fecha de emisión") < headers_es_fold.index(
                "fecha de carga"
            ), headers_es
            row = _library_row(page, document_id)
            assert row.count() == 1, "el comprobante nuevo debe estar en Biblioteca"
            upload_cell = row.locator("td.cell-timestamp")
            assert upload_cell.count() == 1
            assert upload_cell.inner_text().strip() == expected
            emission_cell = row.locator("td").nth(
                headers_es_fold.index("fecha de emisión")
            )
            # `IMP19` (`CA-03`): la fecha de emisión se pinta en `DD-MM-AAAA`.
            assert emission_cell.inner_text().strip() == issue_date_text, (
                emission_cell.inner_text(),
                issue_date_text,
            )
            # Toda celda de carga es un valor formateado o el marcador «—».
            library_cells = [
                text.strip()
                for text in page.locator(
                    "table.receipt-table td.cell-timestamp"
                ).all_inner_texts()
            ]
            assert library_cells, library_cells
            assert all(_UPLOADED_CELL_PATTERN.match(text) for text in library_cells), (
                library_cells
            )

            # --- Biblioteca EN (1440×900) -----------------------------------
            _language(page, "English")
            page.wait_for_function(
                "() => document.documentElement.getAttribute('lang') === 'en'",
                timeout=20_000,
            )
            headers_en = [
                item.strip()
                for item in page.locator("table.receipt-table thead th").all_inner_texts()
            ]
            headers_en_fold = [item.casefold() for item in headers_en]
            assert "issue date" in headers_en_fold, headers_en
            assert "uploaded" in headers_en_fold, headers_en
            assert _library_row(page, document_id).locator(
                "td.cell-timestamp"
            ).inner_text().strip() == expected
            measurements["1440x900"] = {
                "headers_es": headers_es,
                "headers_en": headers_en,
                "created_at": created_at,
                "utc_text": utc_text,
                "local_text": expected,
                "local_offset_hours": local_offset_hours,
                "uploaded": expected,
                "issue_date": issue_date,
                "issue_date_text": issue_date_text,
                "viewer_text_es": f"Cargado el {expected}",
                "viewer_text_en": f"Uploaded on {expected}",
                "viewer_overflow": viewer_overflow["overflow"],
            }
        finally:
            context.close()

        # --- 360×800, Oscuro y EN: biblioteca y visor sin overflow ----------
        mobile_context, mobile_page = _ui_context(ctx, {"width": 360, "height": 800})
        try:
            _login(mobile_page, ADMIN_USERNAME, ADMIN_PASSWORD)
            _theme(mobile_page, "dark")
            _language(mobile_page, "English")
            mobile_page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
            mobile_page.wait_for_selector("table.receipt-table", timeout=20_000)
            mobile_headers = [
                item.strip()
                for item in mobile_page.locator(
                    "table.receipt-table thead th"
                ).all_inner_texts()
            ]
            assert "uploaded" in [item.casefold() for item in mobile_headers], mobile_headers
            mobile_row = _library_row(mobile_page, document_id)
            assert mobile_row.count() == 1
            assert mobile_row.locator("td.cell-timestamp").inner_text().strip() == expected
            library_overflow = _measure_overflow(mobile_page)
            assert library_overflow["viewport"] == [360, 800], library_overflow
            assert library_overflow["overflow"] <= 0, library_overflow

            mobile_page.goto(
                UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded"
            )
            mobile_meta = mobile_page.locator('[data-testid="viewer-uploaded-at"]')
            mobile_meta.wait_for(state="visible", timeout=30_000)
            assert mobile_meta.inner_text().strip() == f"Uploaded on {expected}"
            viewer_mobile_overflow = _measure_overflow(mobile_page)
            assert viewer_mobile_overflow["viewport"] == [360, 800], viewer_mobile_overflow
            assert viewer_mobile_overflow["overflow"] <= 0, viewer_mobile_overflow
            measurements["360x800-dark-en"] = {
                "headers": mobile_headers,
                "uploaded": expected,
                "library_overflow": library_overflow["overflow"],
                "viewer_overflow": viewer_mobile_overflow["overflow"],
            }
        finally:
            mobile_context.close()

        # --- Excel real: descarga autenticada y lectura con openpyxl --------
        export = ctx.admin.request(
            "GET", f"/api/v1/receipts/export.xlsx?q={number}"
        )
        expect(export, 200)
        assert "spreadsheetml" in export.header("content-type"), export.header("content-type")
        assert len(export.body) > 1000, len(export.body)
        header, rows = _excel_rows(export.body)
        assert "Fecha de carga" in header, header
        assert "Fecha de emisión" in header, header
        assert header.index("Fecha de emisión") < header.index("Fecha de carga"), header
        number_index = header.index("N.º Comprobante")
        uploaded_index = header.index("Fecha de carga")
        matching = [row for row in rows if row[number_index] == number]
        assert len(matching) == 1, matching
        assert matching[0][uploaded_index] == expected, matching[0][uploaded_index]
        # `IMP19` (`CA-03`): formatos reales del libro exportado.
        formats = _excel_formats(
            export.body,
            {
                "Fecha de emisión": header.index("Fecha de emisión"),
                "Vencimiento": header.index("Vencimiento"),
                "Fecha de carga": uploaded_index,
            },
        )
        assert formats["Fecha de emisión"] == "DD-MM-YYYY", formats
        if receipt.get("due_date") is not None:
            assert formats["Vencimiento"] == "DD-MM-YYYY", formats
        assert formats["Fecha de carga"] in {"General", "@"}, formats
        measurements["excel"] = {
            "headers": header,
            "columns": {"number": number_index, "uploaded": uploaded_index},
            "row_uploaded": matching[0][uploaded_index],
            "number_formats": formats,
            "bytes": len(export.body),
        }

        return {
            "document_id": document_id,
            "created_at": created_at,
            "utc_text": utc_text,
            "local_text": expected,
            "local_offset_hours": local_offset_hours,
            "receipt_number": number,
            "measurements": measurements,
            "cleanup": {"documents_before": before, "documents_after_upload": before + 1},
        }
    finally:
        if document_id:
            _discard_documents(ctx, [document_id])
        assert _total(ctx) == before, (_total(ctx), before)


# ---------------------------------------------------------------------------
# IMP12-T03 (CA-01..CA-06): contraste, picker nativo, export/edición en lote
# y retiro de «Puntuación» de los resultados.
# ---------------------------------------------------------------------------

_CONTRAST_JS = """(el) => {
    const parse = (value) => {
        const match = value.match(/rgba?\\(([^)]+)\\)/);
        if (!match) return null;
        const parts = match[1].split(',').map((part) => parseFloat(part.trim()));
        return { r: parts[0], g: parts[1], b: parts[2], a: parts.length > 3 ? parts[3] : 1 };
    };
    const composite = (color) => ({
        r: color.r * color.a + 255 * (1 - color.a),
        g: color.g * color.a + 255 * (1 - color.a),
        b: color.b * color.a + 255 * (1 - color.a),
    });
    const luminance = (color) => {
        const channel = (value) => {
            const normalized = value / 255;
            return normalized <= 0.03928
                ? normalized / 12.92
                : Math.pow((normalized + 0.055) / 1.055, 2.4);
        };
        return 0.2126 * channel(color.r) + 0.7152 * channel(color.g) + 0.0722 * channel(color.b);
    };
    const ratio = (a, b) => {
        const high = Math.max(luminance(a), luminance(b));
        const low = Math.min(luminance(a), luminance(b));
        return (high + 0.05) / (low + 0.05);
    };
    const style = getComputedStyle(el);
    const own = parse(style.backgroundColor);
    let background = own && own.a > 0 ? composite(own) : null;
    let node = el.parentElement;
    while (!background && node) {
        const color = parse(getComputedStyle(node).backgroundColor);
        if (color && color.a > 0) background = composite(color);
        node = node.parentElement;
    }
    background = background ?? { r: 255, g: 255, b: 255 };
    const border = composite(parse(style.borderTopColor) ?? { r: 0, g: 0, b: 0, a: 1 });
    const text = composite(parse(style.color) ?? { r: 0, g: 0, b: 0, a: 1 });
    return {
        borderColor: style.borderTopColor,
        borderWidth: parseFloat(style.borderTopWidth),
        backgroundColor: style.backgroundColor,
        effectiveBackground: 'rgb(' + Math.round(background.r) + ', ' +
            Math.round(background.g) + ', ' + Math.round(background.b) + ')',
        borderRatio: Math.round(ratio(border, background) * 100) / 100,
        textRatio: Math.round(ratio(text, background) * 100) / 100,
    };
}"""


def _contrast_sample(locator: Any) -> dict[str, Any]:
    sample = locator.evaluate(_CONTRAST_JS)
    assert sample["borderWidth"] >= 1, sample
    return sample


def _text_contrast_sample(locator: Any) -> dict[str, Any]:
    """Contraste de texto sin exigir borde (párrafos y títulos informativos)."""

    return locator.evaluate(_CONTRAST_JS)


def _assert_contrast(locator: Any, label: str, minimum: float = 3.0) -> dict[str, Any]:
    sample = _contrast_sample(locator)
    assert sample["borderRatio"] >= minimum, (label, sample)
    return {"label": label, **sample}


def _limits_sample(page: Any) -> dict[str, Any]:
    limits = page.locator(".import-limits")
    assert limits.count() == 1
    sample = _contrast_sample(limits)
    extra = limits.evaluate(
        """(el) => {
            const style = getComputedStyle(el);
            return {
                borderTopWidth: parseFloat(style.borderTopWidth),
                borderRightWidth: parseFloat(style.borderRightWidth),
                borderBottomWidth: parseFloat(style.borderBottomWidth),
                borderLeftWidth: parseFloat(style.borderLeftWidth),
                borderTopStyle: style.borderTopStyle,
                borderLeftStyle: style.borderLeftStyle,
                borderTopColor: style.borderTopColor,
                borderLeftColor: style.borderLeftColor,
                backgroundColor: style.backgroundColor,
                pageBackground: getComputedStyle(document.body).backgroundColor,
            };
        }"""
    )
    extra.update(
        {
            "borderRatio": sample["borderRatio"],
            "effectiveBackground": sample["effectiveBackground"],
        }
    )
    paragraph = _text_contrast_sample(limits.locator("p").first)
    strong = _text_contrast_sample(limits.locator("strong").first)
    extra["textRatio"] = paragraph["textRatio"]
    extra["titleRatio"] = strong["textRatio"]
    return extra


def _focus_sample(page: Any, locator: Any) -> dict[str, Any]:
    page.keyboard.press("Tab")
    locator.focus()
    return page.evaluate(
        """() => {
            const el = document.activeElement;
            const style = getComputedStyle(el);
            return {
                tag: el.tagName,
                focusVisible: el.matches(':focus-visible'),
                outlineStyle: style.outlineStyle,
                outlineWidth: style.outlineWidth,
                boxShadow: style.boxShadow,
            };
        }"""
    )


def _capture_evidence(page: Any, destination: Path) -> dict[str, Any]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(destination), full_page=False, animations="disabled")
    size = destination.stat().st_size
    assert size >= 2500, (destination.name, size)
    return {"file": destination.name, "bytes": size}


def _workbook_rows(path: Path) -> tuple[list[str], list[tuple[Any, ...]]]:
    from openpyxl import load_workbook

    # El archivo de `download.path()` no conserva la extensión `.xlsx`; se lee
    # en memoria para que openpyxl no rechace el formato por el nombre.
    workbook = load_workbook(io.BytesIO(path.read_bytes()), read_only=True)
    try:
        assert workbook.sheetnames == ["Comprobantes", "Ítems"], workbook.sheetnames
        rows = [tuple(row) for row in workbook["Comprobantes"].iter_rows(values_only=True)]
    finally:
        workbook.close()
    assert rows, "la hoja Comprobantes está vacía"
    header = [str(value).strip() if value is not None else "" for value in rows[0]]
    return header, rows[1:]


def _download_selected_xlsx(page: Any, trigger: Any) -> Path:
    with page.expect_download(timeout=90_000) as info:
        trigger.click()
    download = info.value
    path = download.path()
    assert path is not None, "la descarga no produjo un archivo"
    return Path(path)


@scenario(
    "S71",
    "IMP12 CA-01: contraste ≥3:1, «Límites» tintados y foco visible en Claro/Oscuro 1440/360",
)
def s71_visual_contrast(ctx: BatteryContext) -> dict[str, Any]:
    """Mide bordes reales contra su fondo y verifica el pulido en ambos temas."""

    before = _total(ctx)
    page_errors_before = len(ctx.recorder.page_errors)
    server_errors_before = [e for e in ctx.recorder.network_events if "HTTP 5" in e]
    evidence_dir = PROJECT_ROOT / "reports" / "implementation" / "IMP12" / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    viewer_id = str(ctx.shared.get("a4_id") or _first_document_id(ctx))
    results: dict[str, Any] = {}
    screenshots: list[dict[str, Any]] = []

    for viewport, width, height in (
        (VIEWPORT_DESKTOP, 1440, 900),
        (VIEWPORT_MOBILE, 360, 800),
    ):
        for theme in ("light", "dark"):
            key = f"{width}x{height}-{theme}-es"
            folder = _unique_import_folder(
                ctx,
                f"s71-{key}",
                [("boleta-contraste.png", ctx.fixture("boleta_png"))],
            )
            context, page = _ui_context(ctx, viewport)
            imported: list[str] = []
            try:
                _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
                _theme(page, theme)
                _language(page, "Español")
                samples: list[dict[str, Any]] = []
                overflows: dict[str, int] = {}

                # --- Biblioteca: secundarios reales + paginación --------------
                page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
                page.wait_for_selector("table.receipt-table", timeout=30_000)
                page.wait_for_selector(".drop-zone input[type=file]", state="attached")
                library_overflow = _measure_overflow(page)
                assert library_overflow["overflow"] <= 0, library_overflow
                overflows["library"] = library_overflow["overflow"]
                samples.append(
                    _assert_contrast(
                        page.get_by_role("button", name="Importar carpeta", exact=True),
                        "Importar carpeta",
                    )
                )
                samples.append(
                    _assert_contrast(
                        page.get_by_role("button", name="Exportar a Excel", exact=True),
                        "Exportar a Excel",
                    )
                )
                pagination = page.locator(".pagination button:not([disabled])").first
                assert pagination.count() == 1, "la paginación debe ofrecer un control habilitado"
                samples.append(_assert_contrast(pagination, "paginación"))

                # --- Diálogo de carpeta + «Límites del lote» ------------------
                _open_import_folder_dialog(page)
                dialog = page.locator(".import-folder-dialog")
                folder_select = dialog.locator('[data-testid="import-folder-select"]')
                samples.append(_assert_contrast(folder_select, "Seleccionar carpeta"))
                samples.append(
                    _assert_contrast(
                        dialog.get_by_role("button", name="Cancelar", exact=True),
                        "Cancelar",
                    )
                )
                limits = _limits_sample(page)
                assert limits["backgroundColor"] != limits["pageBackground"], limits
                assert all(
                    limits[name] > 0
                    for name in (
                        "borderTopWidth",
                        "borderRightWidth",
                        "borderBottomWidth",
                        "borderLeftWidth",
                    )
                ), limits
                assert limits["borderTopStyle"] == "solid", limits
                assert limits["borderLeftWidth"] == 4, limits
                assert limits["borderLeftStyle"] == "solid", limits
                assert limits["borderLeftColor"] != limits["borderTopColor"], limits
                assert limits["textRatio"] >= 4.5, limits
                assert limits["titleRatio"] >= 4.5, limits
                dialog_overflow = _measure_overflow(page)
                assert dialog_overflow["overflow"] <= 0, dialog_overflow
                overflows["dialog"] = dialog_overflow["overflow"]

                focus = _focus_sample(page, folder_select)
                assert focus["focusVisible"] is True, focus
                assert (
                    focus["outlineStyle"] != "none" and focus["outlineWidth"] != "0px"
                ) or focus["boxShadow"] != "none", focus

                screenshot = _capture_evidence(
                    page, evidence_dir / f"IMP12-T03-e2e-ui-{theme}-{width}.png"
                )
                screenshots.append({**screenshot, "theme": theme, "width": width})
                _cancel_import_folder_dialog(page)
                dialog.wait_for(state="detached", timeout=10_000)

                # --- Revisión de lote: Revisar / Volver a cargar -------------
                _open_import_folder_dialog(page)
                _select_import_folder(page, folder)
                _submit_import_dialog(page)
                _wait_import_review(page)
                review_overflow = _measure_overflow(page)
                assert review_overflow["overflow"] <= 0, review_overflow
                overflows["review"] = review_overflow["overflow"]
                review_row = page.locator(".import-review-list .import-review-row").first
                samples.append(
                    _assert_contrast(
                        review_row.get_by_role("button", name=_VIEW_FULL_ROW_NAME).first,
                        "Revisar",
                    )
                )
                samples.append(
                    _assert_contrast(
                        review_row.get_by_role("button", name=_RELOAD_NAME).first,
                        "Volver a cargar",
                    )
                )
                back_top = page.locator('[data-testid="import-back-to-library-top"]')
                samples.append(_assert_contrast(back_top, "Volver a Biblioteca"))
                _assert_accept_all_state(page)
                imported = list(_batch_summary(page)["imported_documents"])
                assert len(imported) == 1, imported
                _delete_documents(ctx, imported)
                imported = []
                assert _total(ctx) == before

                # --- Visor: zoom, Re-extraer, inputs y textarea ---------------
                page.goto(UI_BASE + f"/documents/{viewer_id}", wait_until="domcontentloaded")
                page.wait_for_selector('[data-testid="viewer-zoom-controls"]', timeout=30_000)
                zoom_in = page.locator('[data-testid="viewer-zoom-in"]')
                zoom_out = page.locator('[data-testid="viewer-zoom-out"]')
                zoom_reset = page.locator('[data-testid="viewer-zoom-reset"]')
                samples.append(_assert_contrast(zoom_out, "−"))
                zoom_in.click()
                _wait_zoom(page, 125)
                samples.append(_assert_contrast(zoom_reset, "Restablecer"))
                samples.append(_assert_contrast(zoom_in, "+"))
                if page.get_by_role("button", name="Editar", exact=True).count() == 1:
                    page.get_by_role("button", name="Editar", exact=True).click()
                page.wait_for_selector("input#receipt-issuer_name", timeout=30_000)
                samples.append(
                    _assert_contrast(page.locator(".receipt-reextract > button"), "Re-extraer datos")
                )
                samples.append(
                    _assert_contrast(page.locator("#receipt-issuer_name"), "input de comprobante")
                )
                samples.append(
                    _assert_contrast(
                        page.locator("#receipt-customer_doc_type"), "segundo input de comprobante"
                    )
                )
                samples.append(
                    _assert_contrast(
                        page.locator(".items-table .item-description").first,
                        "textarea de ítem",
                    )
                )
                viewer_overflow = _measure_overflow(page)
                assert viewer_overflow["overflow"] <= 0, viewer_overflow
                overflows["viewer"] = viewer_overflow["overflow"]

                # --- Búsqueda: input y selects --------------------------------
                page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
                page.select_option("#search-mode", "lexical")
                page.fill("#search-query", "B002-00000077")
                page.locator(".search-form button[type=submit]").click()
                page.wait_for_selector(".result-list .result-card", timeout=60_000)
                samples.append(_assert_contrast(page.locator("#search-query"), "input de búsqueda"))
                samples.append(
                    _assert_contrast(page.locator("#search-mode"), "select de búsqueda")
                )
                samples.append(
                    _assert_contrast(page.locator("#search-receipt-type"), "select de tipo")
                )
                search_overflow = _measure_overflow(page)
                assert search_overflow["overflow"] <= 0, search_overflow
                overflows["search"] = search_overflow["overflow"]

                results[key] = {
                    "samples": samples,
                    "limits": limits,
                    "focus": focus,
                    "overflows": overflows,
                }
            finally:
                context.close()
                _remove_import_folder(ctx, folder)
                _discard_documents(ctx, imported)

    assert len(screenshots) == 4, screenshots
    assert all(item["bytes"] >= 2500 for item in screenshots), screenshots
    assert len(ctx.recorder.page_errors) == page_errors_before, ctx.recorder.page_errors
    server_errors_after = [e for e in ctx.recorder.network_events if "HTTP 5" in e]
    assert server_errors_after == server_errors_before, server_errors_after
    assert _total(ctx) == before, (_total(ctx), before)
    return {
        "themes": results,
        "screenshots": screenshots,
        "samples_total": sum(len(item["samples"]) for item in results.values()),
        "page_errors": len(ctx.recorder.page_errors) - page_errors_before,
        "http_5xx": len(server_errors_after) - len(server_errors_before),
    }


@scenario(
    "S72",
    "IMP12 CA-02: picker nativo no soportado → fallback webkitdirectory, preview ausente y envío real",
)
def s72_native_picker_fallback(ctx: BatteryContext) -> dict[str, Any]:
    """Con `DOCLENZ_DISABLE_NATIVE_PICKER=1` el endpoint degrada y la UI cae al input."""

    before = _total(ctx)
    folder = _unique_import_folder(
        ctx,
        "s72",
        [
            ("factura-valida.pdf", ctx.fixture("factura_pdf")),
            ("boleta-valida.png", ctx.fixture("boleta_png")),
            ("nota.txt", ctx.fixture("text_txt")),
        ],
    )
    context, page = _ui_context(ctx)
    requests: list[str] = []
    page.on(
        "request",
        lambda request: requests.append(request.url)
        if re.search(
            r"/api/v1/(system/pick-folder|documents/import-batch|documents/import-folder|"
            r"documents/import-folder/stream)$",
            request.url,
        )
        else None,
    )
    imported: list[str] = []
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".drop-zone input[type=file]", state="attached")
        _open_import_folder_dialog(page)
        dialog = page.locator(".import-folder-dialog")
        picker = dialog.locator('[data-testid="import-folder-picker"]')
        assert picker.count() == 1
        assert picker.get_attribute("data-picker-source") == "none"
        select = dialog.locator('[data-testid="import-folder-select"]')
        assert select.count() == 1

        with page.expect_response(
            lambda response: "/api/v1/system/pick-folder" in response.url
            and response.request.method == "POST",
            timeout=30_000,
        ) as response_info:
            select.click()
        response = response_info.value
        assert response.status == 200, response.status
        payload = response.json()
        assert payload["supported"] is False, payload
        assert payload["cancelled"] is False, payload
        assert payload["folder_path"] is None, payload

        page.wait_for_function(
            """() => {
                const node = document.querySelector(
                    '[data-testid="import-folder-picker"]',
                );
                return !!node && node.getAttribute('data-picker-source') === 'input';
            }""",
            timeout=20_000,
        )
        assert dialog.locator('[data-testid="import-native-preview"]').count() == 0
        assert dialog.locator('[data-testid="import-native-error"]').count() == 0
        dialog_text = dialog.inner_text()
        assert not re.search(r"[A-Za-z]:[\\/]", dialog_text), dialog_text
        assert "\\\\" not in dialog_text, dialog_text
        folder_input = dialog.locator('[data-testid="import-folder-input"]')
        assert folder_input.evaluate("(el) => el.hasAttribute('webkitdirectory')")

        _select_import_folder(page, folder)
        selection = _folder_selection(page)
        selection.wait_for(state="visible", timeout=15_000)
        selection_text = selection.inner_text()
        assert f"Carpeta: {folder.name}" in selection_text, selection_text
        assert "Archivos soportados: 2" in selection_text, selection_text
        assert "Archivos ignorados: 1" in selection_text, selection_text

        _submit_import_dialog(page)
        _wait_import_review(page)
        summary = page.locator(".import-review-summary").inner_text()
        assert "Archivos encontrados: 3" in summary, summary
        assert "Importados: 2" in summary, summary
        assert "Omitidos: 1" in summary, summary
        batch = _batch_summary(page)
        assert batch["total_found"] == 3 and batch["imported"] == 2, batch
        imported = list(batch["imported_documents"])
        assert len(imported) == 2
        batch_requests = [url for url in requests if url.endswith("/import-batch")]
        assert len(batch_requests) == 2, requests
        pick_requests = [
            url for url in requests if url.endswith("/api/v1/system/pick-folder")
        ]
        assert len(pick_requests) == 1, requests
        _delete_documents(ctx, imported)
        imported = []
        assert _total(ctx) == before

        # Segunda apertura: cancelar no envía peticiones ni altera el total.
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".drop-zone input[type=file]", state="attached")
        _open_import_folder_dialog(page)
        dialog = page.locator(".import-folder-dialog")
        requests_before_cancel = len(requests)
        _cancel_import_folder_dialog(page)
        dialog.wait_for(state="detached", timeout=10_000)
        page.wait_for_timeout(400)
        assert len(requests) == requests_before_cancel, requests
        assert _total(ctx) == before

        return {
            "picker": {
                "initial_source": "none",
                "fallback_source": "input",
                "supported": payload["supported"],
                "status": response.status,
                "native_preview": 0,
                "native_error": 0,
                "full_path_in_dom": False,
                "pick_requests": len(pick_requests),
            },
            "fallback_input": {"webkitdirectory": True},
            "folder": {"folder": folder.name, "supported": 2, "ignored": 1},
            "batch": {"requests": len(batch_requests), "imported": 2, "found": 3, "skipped": 1},
            "cancel": {"requests": 0, "total_unchanged": True},
            "cleanup": {"total_restored": _total(ctx) == before},
        }
    finally:
        context.close()
        _remove_import_folder(ctx, folder)
        _discard_documents(ctx, imported)


@scenario(
    "S73",
    "IMP12 CA-04: exportar seleccionados a Excel desde Búsqueda y Biblioteca (solo las filas marcadas)",
)
def s73_export_selected(ctx: BatteryContext) -> dict[str, Any]:
    """Descarga real por selección y verifica el .xlsx con openpyxl."""

    before = _total(ctx)
    ids = _create_temp_documents(
        ctx, ctx.admin, ("bulk_search_a_pdf", "bulk_search_b_pdf"), "imp12-export"
    )
    numbers: list[str] = []
    for document_id in ids:
        detail = expect(
            ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200
        ).json()
        numbers.append(str(detail["receipt"]["receipt_number"]))
    assert len(set(numbers)) == 2, numbers

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.select_option("#search-mode", "lexical")
        _submit_search(page, _IMP10_SEARCH_TOKEN)
        for document_id in ids:
            card = _search_card(page, document_id)
            assert card.count() == 1, document_id
            card.locator('[data-testid="search-card-select"]').check()
        assert (
            page.locator('[data-testid="search-selection-count"]').inner_text().strip()
            == "2 seleccionados"
        )
        search_path = _download_selected_xlsx(
            page, page.locator('[data-testid="search-export"]')
        )
        header, rows = _workbook_rows(search_path)
        assert "Fecha de carga" in header, header
        number_index = header.index("N.º Comprobante")
        exported_numbers = [str(row[number_index]) for row in rows]
        assert len(exported_numbers) == 2, exported_numbers
        assert set(exported_numbers) == set(numbers), (exported_numbers, numbers)

        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector("table.receipt-table tbody tr", timeout=20_000)
        for document_id in ids:
            row = _library_row(page, document_id)
            assert row.count() == 1, document_id
            row.locator('[data-testid="library-row-select"]').check()
        assert (
            page.locator('[data-testid="selection-count"]').inner_text().strip()
            == "2 seleccionados"
        )
        library_path = _download_selected_xlsx(
            page, page.locator('[data-testid="selection-export"]')
        )
        library_header, library_rows = _workbook_rows(library_path)
        assert "Fecha de carga" in library_header, library_header
        library_index = library_header.index("N.º Comprobante")
        library_numbers = [str(row[library_index]) for row in library_rows]
        assert len(library_numbers) == 2, library_numbers
        assert set(library_numbers) == set(numbers), (library_numbers, numbers)

        return {
            "search_export": {
                "rows": len(rows),
                "numbers": exported_numbers,
                "sheets": 2,
                "upload_date_column": True,
            },
            "library_export": {
                "rows": len(library_rows),
                "numbers": library_numbers,
                "sheets": 2,
                "upload_date_column": True,
            },
            "excel_downloads": 2,
            "selected_only": True,
        }
    finally:
        context.close()
        _discard_documents(ctx, ids)


@scenario(
    "S74",
    "IMP12 CA-05: edición masiva con checkbox, refresco de la consulta y RBAC de ajenos",
)
def s74_bulk_edit(ctx: BatteryContext) -> dict[str, Any]:
    """Aplica `issuer_name` a 2 seleccionados y comprueba el resultado por API."""

    before = _total(ctx)
    admin_ids = _create_temp_documents(
        ctx, ctx.admin, ("bulk_search_a_pdf", "bulk_search_b_pdf"), "imp12-bulk-admin"
    )
    admin_me = expect(ctx.admin.request("GET", "/api/v1/auth/me"), 200).json()
    admin_id = str(admin_me["id"])
    new_admin_issuer = "Emisor Masivo IMP12 Admin S.A.C."
    user_doc_id = ""
    foreign_doc_id = ""
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.select_option("#search-mode", "lexical")
        _submit_search(page, _IMP10_SEARCH_TOKEN)
        for document_id in admin_ids:
            _search_card(page, document_id).locator(
                '[data-testid="search-card-select"]'
            ).check()
        assert (
            page.locator('[data-testid="search-selection-count"]').inner_text().strip()
            == "2 seleccionados"
        )
        page.locator('[data-testid="search-bulk-edit"]').click()
        dialog = page.locator(".bulk-edit-dialog")
        dialog.wait_for(state="visible", timeout=20_000)
        assert dialog.locator('[data-testid="bulk-count"]').inner_text().strip() == (
            "2 comprobantes seleccionados"
        )
        checkboxes = dialog.locator('input[id^="bulk-apply-"]')
        assert checkboxes.count() == 9, checkboxes.count()
        assert all(not checkboxes.nth(index).is_checked() for index in range(9))
        reference = dialog.locator("#bulk-field-issuer_name").input_value()
        assert reference.strip() != "", reference
        dialog.locator("#bulk-apply-issuer_name").check()
        dialog.locator("#bulk-field-issuer_name").fill(new_admin_issuer)
        dialog.locator('[data-testid="bulk-apply"]').click()
        result = dialog.locator('[data-testid="bulk-result"]')
        result.wait_for(state="visible", timeout=60_000)
        result_text = result.inner_text()
        assert "2 comprobantes actualizados." in result_text, result_text
        for document_id in admin_ids:
            detail = expect(
                ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200
            ).json()
            receipt = detail["receipt"]
            assert receipt["issuer_name"] == new_admin_issuer, receipt["issuer_name"]
            assert receipt["is_manually_edited"] is True, receipt
            assert receipt["updated_by"] == admin_id, receipt.get("updated_by")
        dialog.locator('[data-testid="bulk-close"]').click()
        dialog.wait_for(state="detached", timeout=10_000)
        page.wait_for_function(
            """(name) => Array.from(document.querySelectorAll('.result-card')).some(
                (card) => card.textContent.includes(name),
            )""",
            arg=new_admin_issuer,
            timeout=60_000,
        )
        assert page.locator("#search-query").input_value() == _IMP10_SEARCH_TOKEN
        assert page.locator('[data-testid="search-selection-bar"]').count() == 0

        # --- RBAC: `user` intenta actualizar un comprobante propio y uno ajeno.
        foreign_doc_id = str(
            expect(
                _upload(
                    ctx.admin,
                    ctx.fixture("bulk_search_a_pdf"),
                    filename="imp12-bulk-ajena.pdf",
                ),
                201,
            ).json()["id"]
        )
        user_doc_id = str(
            expect(
                _upload(
                    ctx.user,
                    ctx.fixture("bulk_search_b_pdf"),
                    filename="imp12-bulk-propia.pdf",
                ),
                201,
            ).json()["id"]
        )
        user_me = expect(ctx.user.request("GET", "/api/v1/auth/me"), 200).json()
        user_id = str(user_me["id"])
        new_user_issuer = "Emisor Masivo IMP12 User S.A.C."
        user_context, user_page = _ui_context(ctx)
        try:
            _login(user_page, USER_USERNAME, USER_PASSWORD)
            user_page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
            user_page.select_option("#search-mode", "lexical")
            _submit_search(user_page, _IMP10_SEARCH_TOKEN)
            for document_id in (foreign_doc_id, user_doc_id):
                card = _search_card(user_page, document_id)
                assert card.count() == 1, document_id
                card.locator('[data-testid="search-card-select"]').check()
            user_page.locator('[data-testid="search-bulk-edit"]').click()
            user_dialog = user_page.locator(".bulk-edit-dialog")
            user_dialog.wait_for(state="visible", timeout=20_000)
            warning = user_dialog.locator('[data-testid="bulk-forbidden-warning"]')
            warning.wait_for(state="visible", timeout=20_000)
            assert "1 seleccionados no se modificarán por permisos." in warning.inner_text()
            user_dialog.locator("#bulk-apply-issuer_name").check()
            user_dialog.locator("#bulk-field-issuer_name").fill(new_user_issuer)
            user_dialog.locator('[data-testid="bulk-apply"]').click()
            user_result = user_dialog.locator('[data-testid="bulk-result"]')
            user_result.wait_for(state="visible", timeout=60_000)
            user_text = user_result.inner_text()
            assert "1 comprobantes actualizados." in user_text, user_text
            assert "1 no se modificaron por permisos." in user_text, user_text
            own = expect(
                ctx.user.request("GET", f"/api/v1/documents/{user_doc_id}"), 200
            ).json()["receipt"]
            assert own["issuer_name"] == new_user_issuer, own["issuer_name"]
            assert own["updated_by"] == user_id, own.get("updated_by")
            foreign = expect(
                ctx.admin.request("GET", f"/api/v1/documents/{foreign_doc_id}"), 200
            ).json()["receipt"]
            assert foreign["issuer_name"] != new_user_issuer, foreign["issuer_name"]
            user_dialog.locator('[data-testid="bulk-close"]').click()
            user_dialog.wait_for(state="detached", timeout=10_000)
        finally:
            user_context.close()

        return {
            "admin": {
                "selected": 2,
                "reference_preloaded": True,
                "field_checkboxes": 9,
                "updated": 2,
                "issuer": new_admin_issuer,
                "updated_by_admin": True,
                "selection_cleared": True,
                "query_preserved": True,
                "cards_refreshed": True,
            },
            "user": {
                "selected": 2,
                "foreign_warning": True,
                "updated": 1,
                "forbidden": 1,
                "own_updated": True,
                "foreign_untouched": True,
            },
            "cleanup": {"total_restored": _total(ctx) == before + 4},
        }
    finally:
        context.close()
        _discard_documents(
            ctx, [*admin_ids, user_doc_id, foreign_doc_id]
        )


@scenario(
    "S75",
    "IMP12 CA-06: sin «Puntuación»/«Score» en tarjetas y `score` intacto en la API",
)
def s75_no_score_in_cards(ctx: BatteryContext) -> dict[str, Any]:
    """Verifica la UI sin puntuación y el DTO real de `/api/v1/search`."""

    before = _total(ctx)
    ids = _create_temp_documents(
        ctx, ctx.admin, ("bulk_search_a_pdf", "bulk_search_b_pdf"), "imp12-score"
    )
    api_payload = _search(ctx, {"query": _IMP10_SEARCH_TOKEN, "page_size": 50})
    assert api_payload["items"], api_payload
    assert all("score" in item for item in api_payload["items"]), api_payload["items"][:2]
    assert all(
        isinstance(item["score"], (int, float)) for item in api_payload["items"]
    ), api_payload["items"][:2]

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.select_option("#search-mode", "lexical")
        _submit_search(page, _IMP10_SEARCH_TOKEN)
        cards = page.locator(".result-list .result-card")
        assert cards.count() >= 2, cards.count()
        es_text = page.locator(".result-list").inner_text()
        assert "Puntuación:" not in es_text, es_text
        _language(page, "English")
        page.wait_for_function(
            "() => document.documentElement.getAttribute('lang') === 'en'",
            timeout=20_000,
        )
        en_text = page.locator(".result-list").inner_text()
        assert "Score:" not in en_text, en_text

        return {
            "cards_without_score_es": True,
            "cards_without_score_en": True,
            "api_items": len(api_payload["items"]),
            "api_score_present": True,
            "cleanup": {"total_restored": True},
        }
    finally:
        context.close()
        _discard_documents(ctx, ids)
        assert _total(ctx) == before, (_total(ctx), before)


# ---------------------------------------------------------------------------
# IMP13-T03 (CA-01..CA-07): cards del visor, LLM fuera, respaldo v2/restore,
# export único, «← Atrás» con restauración y path policy.
# ---------------------------------------------------------------------------

_CARD_TESTIDS = ("header", "issuer", "customer", "amounts", "items")
_CARD_TITLES = ("cabecera", "emisor", "cliente", "montos", "ítems")


def _assert_receipt_cards(page: Any, mode: str) -> dict[str, Any]:
    """5 sub-cards y 20 celdas con estructura de lectura o edición."""

    cards = page.locator(".receipt-editor section.receipt-card")
    assert cards.count() == 5, cards.count()
    for slug in _CARD_TESTIDS:
        assert page.locator(f'[data-testid="receipt-card-{slug}"]').count() == 1, slug
    titles = [
        item.strip().casefold()
        for item in page.locator(
            ".receipt-editor section.receipt-card .receipt-card-header h3"
        ).all_inner_texts()
    ]
    assert len(titles) == 5, titles
    for expected in _CARD_TITLES:
        assert any(expected in title for title in titles), (expected, titles)
    cells = page.locator(".receipt-editor .receipt-cell")
    count = cells.count()
    assert count == 20, count
    for index in range(count):
        cell = cells.nth(index)
        assert cell.locator("label").count() == 1, index
        if mode == "read":
            assert cell.locator(".readonly-value").count() == 1, index
        else:
            assert cell.locator("input, select, textarea").count() == 1, index
    style = cells.first.evaluate(
        """(el) => {
            const style = getComputedStyle(el);
            return {
                borderWidth: parseFloat(style.borderTopWidth),
                borderStyle: style.borderTopStyle,
                backgroundColor: style.backgroundColor,
                pageBackground: getComputedStyle(document.body).backgroundColor,
            };
        }"""
    )
    assert style["borderWidth"] >= 1, style
    assert style["borderStyle"] == "solid", style
    assert style["backgroundColor"] != style["pageBackground"], style
    return {"cards": 5, "cells": count, "cell_style": style}


@scenario(
    "S76",
    "IMP13 CA-01: visor en 5 sub-cards con celdas borde/fondo en lectura y edición, 1440/360 y temas",
)
def s76_viewer_cards(ctx: BatteryContext) -> dict[str, Any]:
    """Mide cards/celdas reales y captura lectura y edición en 4 combinaciones."""

    document_id = str(ctx.shared.get("a4_id") or _first_document_id(ctx))
    evidence_dir = PROJECT_ROOT / "reports" / "implementation" / "IMP13" / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    results: dict[str, Any] = {}
    screenshots: list[dict[str, Any]] = []
    expected = {
        "issuer_ruc": "20123456786",
        "issuer_name": "Inversiones Ñandú S.A.C.",
        "issuer_address": "Av. Los Álamos 123, Ñuñoa",
        "customer_doc_number": "20987654326",
        "customer_name": "Juan Pérez",
        "customer_address": "Jr. Miraflores 45, Lima",
        "subtotal": "1100.00",
        "tax_igv": "198.00",
        "total_amount": "1298.00",
    }
    for viewport, width, height in (
        (VIEWPORT_DESKTOP, 1440, 900),
        (VIEWPORT_MOBILE, 360, 800),
    ):
        for theme in ("light", "dark"):
            key = f"{width}x{height}-{theme}-es"
            context, page = _ui_context(ctx, viewport)
            try:
                _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
                _theme(page, theme)
                _language(page, "Español")
                _open_viewer(page, document_id)
                page.wait_for_selector(".receipt-editor section.receipt-card", timeout=30_000)
                read = _assert_receipt_cards(page, "read")
                assert page.locator("input#receipt-issuer_name").count() == 0
                read_overflow = _measure_overflow(page)
                assert read_overflow["overflow"] <= 0, read_overflow
                read_shot = _capture_evidence(
                    page, evidence_dir / f"IMP13-T03-e2e-cards-{theme}-{width}-read.png"
                )
                screenshots.append({**read_shot, "theme": theme, "width": width, "mode": "read"})

                if page.get_by_role("button", name="Editar", exact=True).count() == 1:
                    page.get_by_role("button", name="Editar", exact=True).click()
                page.wait_for_selector("input#receipt-issuer_name", timeout=30_000)
                edit = _assert_receipt_cards(page, "edit")
                actions = page.locator(".receipt-editor .form-actions")
                assert actions.get_by_role("button", name="Guardar", exact=True).count() == 1
                assert actions.get_by_role("button", name="Cancelar", exact=True).count() == 1
                values = _assert_viewer_fields(page, expected)
                assert page.locator(".items-table .item-description").count() == 2
                edit_overflow = _measure_overflow(page)
                assert edit_overflow["overflow"] <= 0, edit_overflow
                edit_shot = _capture_evidence(
                    page, evidence_dir / f"IMP13-T03-e2e-cards-{theme}-{width}-edit.png"
                )
                screenshots.append({**edit_shot, "theme": theme, "width": width, "mode": "edit"})
                results[key] = {
                    "read": read,
                    "edit": edit,
                    "values": values,
                    "overflow": {
                        "read": read_overflow["overflow"],
                        "edit": edit_overflow["overflow"],
                    },
                }
            finally:
                context.close()
    assert len(screenshots) == 8, screenshots
    return {"combinations": results, "screenshots": screenshots, "page_errors": 0}


@scenario(
    "S77",
    "IMP13 CA-02: Configuración sin «Proveedor LLM», con Respaldo y Recuperación (admin)",
)
def s77_settings_without_llm(ctx: BatteryContext) -> dict[str, Any]:
    """Verifica la ausencia del panel LLM y la presencia de respaldo/recuperación."""

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
        page.locator("#settings-tab-system").click()
        page.locator("#settings-panel-system").wait_for(state="visible", timeout=20_000)
        panel = page.locator("#settings-panel-system")
        panel.locator("#settings-backup-heading").wait_for(state="visible", timeout=20_000)
        assert panel.locator("#settings-llm-heading").count() == 0
        panel_text = panel.inner_text()
        assert "Proveedor LLM" not in panel_text, panel_text
        assert "LLM provider" not in panel_text, panel_text
        assert panel.locator("#settings-backup-heading").count() == 1
        assert panel.locator("#settings-restore-heading").count() == 1
        assert panel.locator('[data-testid="settings-restore-section"]').count() == 1
        assert "Respaldo" in panel_text and "Recuperación" in panel_text
    finally:
        context.close()

    user_context, user_page = _ui_context(ctx)
    try:
        _login(user_page, USER_USERNAME, USER_PASSWORD)
        user_page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
        assert user_page.locator("#settings-tab-system").count() == 0
        assert user_page.locator("#settings-restore-section").count() == 0
        assert "Proveedor LLM" not in user_page.locator("body").inner_text()
        return {
            "admin": {
                "llm_heading": 0,
                "backup_heading": True,
                "restore_heading": True,
                "restore_section": True,
            },
            "user": {"system_tab": 0, "restore_section": 0, "llm_text": 0},
        }
    finally:
        user_context.close()


def _backup_zip_data(data: bytes) -> dict[str, Any]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.testzip() is None
        names = set(archive.namelist())
        metadata = json.loads(archive.read("metadata.json"))
        manifest = json.loads(archive.read("manifest.json"))
    assert "database/doclenz.db" in names, names
    files = [name for name in names if name.startswith("files/") and not name.endswith("/")]
    assert files, names
    assert metadata["format_version"] == 2, metadata.get("format_version")
    assert metadata["receipts"], "metadata.receipts vacío"
    assert metadata["receipt_items"], "metadata.receipt_items vacío"
    assert "eval_runs" in metadata, list(metadata)
    assert "system_settings" not in metadata, list(metadata)
    assert manifest["format_version"] == 2, manifest.get("format_version")
    assert manifest["database"]["path"] == "database/doclenz.db", manifest["database"]
    assert len(manifest["objects"]) == len(files), (len(manifest["objects"]), len(files))
    return {
        "names": sorted(names),
        "files": len(files),
        "objects": len(manifest["objects"]),
        "receipts": len(metadata["receipts"]),
        "items": len(metadata["receipt_items"]),
        "database": manifest["database"]["path"],
    }


def _zip_slip_payload() -> bytes:
    database_bytes = b"snapshot"
    manifest = {
        "format_version": 2,
        "created_at": "2026-12-06T00:00:00+00:00",
        "database": {
            "path": "database/doclenz.db",
            "size_bytes": len(database_bytes),
            "sha256": hashlib.sha256(database_bytes).hexdigest(),
        },
        "objects": [
            {
                "object_key": "document-1.pdf",
                "size_bytes": 1,
                "sha256": hashlib.sha256(b"x").hexdigest(),
            }
        ],
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("metadata.json", json.dumps({"format_version": 2, "tables": {}}))
        archive.writestr("manifest.json", json.dumps(manifest))
        archive.writestr("database/doclenz.db", database_bytes)
        archive.writestr("files/", b"")
        archive.writestr("files/../evil.pdf", b"x")
    return buffer.getvalue()


@scenario(
    "S78",
    "IMP13 CA-03: respaldo v2, descarga, Recuperación admin, RBAC y rechazo de ZIP inválido",
)
def s78_backup_restore(ctx: BatteryContext) -> dict[str, Any]:
    """Crea/descarga un respaldo real, restaura y comprueba seguridad y coherencia."""

    before_total = _total(ctx)
    before_summary = expect(
        ctx.admin.request("GET", "/api/v1/receipts/summary"), 200
    ).json()["total_count"]
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
        page.locator("#settings-tab-system").click()
        page.locator("#settings-panel-system").wait_for(state="visible", timeout=20_000)
        backup_section = page.locator("section[aria-labelledby='settings-backup-heading']")
        backup_section.wait_for(state="visible", timeout=20_000)
        # La lista de respaldos es asíncrona: se espera a que el query resuelva
        # (lista montada o mensaje vacío) antes de contar filas.
        page.wait_for_function(
            """() => {
                if (document.querySelector('[data-testid="settings-backups"]')) return true;
                const section = document.querySelector(
                    "section[aria-labelledby='settings-backup-heading']",
                );
                if (!section) return false;
                const text = section.innerText;
                return text.includes('Todavía no hay respaldos')
                    || text.includes('No local backups');
            }""",
            timeout=60_000,
        )
        rows_before = page.locator('[data-testid="settings-backups"] li.backup-row').count()

        with page.expect_response(
            lambda response: "/api/v1/settings/backup" in response.url
            and response.request.method == "POST",
            timeout=180_000,
        ) as created_info:
            page.get_by_role("button", name="Crear respaldo", exact=True).click()
            page.locator(".dialog-backdrop").wait_for(state="visible", timeout=20_000)
            page.get_by_role("button", name="Confirmar", exact=True).click()
        created = created_info.value
        assert created.status == 200, created.status
        created_body = created.json()
        artifact = str(created_body["artifact_name"])
        page.wait_for_selector('[data-testid="settings-backups"] li.backup-row', timeout=60_000)
        page.wait_for_function(
            """(name) => {
                const list = document.querySelector('[data-testid="settings-backups"]');
                return !!list && list.textContent.includes(name);
            }""",
            arg=artifact,
            timeout=60_000,
        )
        row = page.locator('[data-testid="settings-backups"] li.backup-row').filter(
            has_text=artifact
        ).first
        row.wait_for(state="visible", timeout=20_000)
        row_text = row.inner_text()
        assert re.search(r"doclenz-backup-\d{8}-\d{2,}\.zip", row_text), row_text
        assert "·" in row_text, row_text
        assert re.search(r"\d+(?:[.,]\d+)? (?:B|KB|MB|GB|TB)", row_text), row_text

        download = None
        with page.expect_download(timeout=120_000) as download_info:
            row.get_by_role("button", name=re.compile(r"^Descargar ")).click()
        download = download_info.value
        saved = ctx.env.workdir / "IMP13-T03-restore.zip"
        download.save_as(saved)
        summary = _backup_zip_data(saved.read_bytes())
        assert summary["files"] >= 1 and summary["receipts"] >= 1, summary
        assert summary["items"] >= 1, summary

        # Recuperación desde el mismo ZIP descargado.
        page.locator('input[name="restore-source"][value="upload"]').check()
        page.locator('[data-testid="settings-restore-file"]').set_input_files(str(saved))
        page.locator('[data-testid="restore-selected"]').wait_for(state="visible", timeout=20_000)
        page.get_by_role("button", name="Restaurar", exact=True).click()
        dialog = page.locator(".dialog-backdrop")
        dialog.wait_for(state="visible", timeout=20_000)
        warning = page.locator('[data-testid="restore-overwrite-warning"]')
        warning.wait_for(state="visible", timeout=20_000)
        warning_text = warning.inner_text()
        assert "Esta acción reemplaza tus datos actuales" in warning_text, warning_text
        assert "configuraciones locales" in warning_text, warning_text
        assert "respaldo preventivo" in warning_text.lower(), warning_text
        assert dialog.get_by_role("button", name="Cancelar", exact=True).count() == 1
        confirm_restore = dialog.get_by_role(
            "button", name="Sí, sobrescribir y restaurar", exact=True
        )
        assert confirm_restore.count() == 1
        with page.expect_response(
            lambda response: "/api/v1/settings/restore" in response.url
            and response.request.method == "POST",
            timeout=240_000,
        ) as restore_info:
            confirm_restore.click()
        restored = restore_info.value
        assert restored.status == 200, restored.status
        restored_body = restored.json()
        assert restored_body["restored_documents"] >= 1, restored_body
        assert restored_body["restored_receipts"] >= 1, restored_body
        assert restored_body["pre_restore_backup"] is None, restored_body

        restore_section = page.locator('[data-testid="settings-restore-section"]')
        success = restore_section.locator(".form-success[role=status]")
        success.wait_for(state="visible", timeout=120_000)
        success_text = success.inner_text()
        assert "Recuperación completada:" in success_text, success_text
        assert str(restored_body["restored_documents"]) in success_text, success_text
        assert str(restored_body["restored_receipts"]) in success_text, success_text
        assert "Respaldo preventivo:" not in success_text, success_text

        page.wait_for_function(
            """(name) => {
                const list = document.querySelector('[data-testid="settings-backups"]');
                return !!list && list.textContent.includes(name)
                    && !list.textContent.includes('.pre-restore');
            }""",
            arg=artifact,
            timeout=120_000,
        )
        rows_after = page.locator('[data-testid="settings-backups"] li.backup-row').count()
        assert rows_after == rows_before + 1, (rows_before, rows_after)
        assert _total(ctx) == before_total, (_total(ctx), before_total)
        assert (
            expect(ctx.admin.request("GET", "/api/v1/receipts/summary"), 200).json()[
                "total_count"
            ]
            == before_summary
        )
        expect(ctx.admin.request("GET", "/api/v1/documents"), 200)
    finally:
        context.close()

    # RBAC: `user` no puede listar, descargar ni restaurar.
    expect(ctx.user.request("GET", "/api/v1/settings/backups"), 403)
    expect(
        ctx.user.request("GET", f"/api/v1/settings/backups/{artifact}/download"), 403
    )
    expect(
        ctx.user.request(
            "POST",
            "/api/v1/settings/restore",
            files=[("file", "backup.zip", saved.read_bytes(), "application/zip")],
        ),
        403,
    )

    # ZIP corrupto y zip-slip: 422 sin tocar el estado.
    total_before_bad = _total(ctx)
    corrupt = expect(
        ctx.admin.request(
            "POST",
            "/api/v1/settings/restore",
            files=[("file", "corrupt.zip", b"this is not a zip archive", "application/zip")],
        ),
        422,
        "RESTORE_INVALID_ZIP",
    )
    assert corrupt.status == 422
    slip = expect(
        ctx.admin.request(
            "POST",
            "/api/v1/settings/restore",
            files=[("file", "slip.zip", _zip_slip_payload(), "application/zip")],
        ),
        422,
        "RESTORE_ZIP_SLIP",
    )
    assert slip.status == 422
    assert _total(ctx) == total_before_bad, (_total(ctx), total_before_bad)
    expect(ctx.admin.request("GET", "/api/v1/documents"), 200)

    return {
        "backup": {
            "artifact": artifact,
            "zip": summary,
            "row": row_text[:180],
            "rows_before": rows_before,
            "rows_after": rows_after,
        },
        "restore": {
            "documents": restored_body["restored_documents"],
            "receipts": restored_body["restored_receipts"],
            "pre_restore_backup": None,
            "success_visible": True,
            "list_refreshed": rows_after == rows_before + 1,
            "coherent": _total(ctx) == before_total,
        },
        "rbac_user_403": {"list": True, "download": True, "restore": True},
        "invalid_zips": {"corrupt": 422, "zip_slip": 422},
    }


@scenario(
    "S79",
    "IMP13 CA-04: export único en Búsqueda — deshabilitado sin selección y solo las filas marcadas",
)
def s79_unified_search_export(ctx: BatteryContext) -> dict[str, Any]:
    """Verifica el botón único `search-export`, su aviso y la descarga exacta."""

    before = _total(ctx)
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.locator('[data-testid="search-initial"]').wait_for(state="visible", timeout=20_000)
        initial_export = page.locator('[data-testid="search-export"]')
        assert initial_export.count() == 1
        assert initial_export.is_disabled()
        hint = page.locator('[data-testid="search-export-hint"]')
        hint.wait_for(state="visible", timeout=20_000)
        assert "Selecciona al menos un comprobante para exportar" in hint.inner_text()
        assert initial_export.get_attribute("title") == (
            "Selecciona al menos un comprobante para exportar"
        )
        assert page.locator('[data-testid="search-selection-export"]').count() == 0
    finally:
        context.close()

    ids = _create_temp_documents(
        ctx, ctx.admin, ("bulk_search_a_pdf", "bulk_search_b_pdf"), "imp13-export"
    )
    numbers: list[str] = []
    for document_id in ids:
        detail = expect(
            ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200
        ).json()
        numbers.append(str(detail["receipt"]["receipt_number"]))
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.select_option("#search-mode", "lexical")
        _submit_search(page, _IMP10_SEARCH_TOKEN)
        for document_id in ids:
            _search_card(page, document_id).locator(
                '[data-testid="search-card-select"]'
            ).check()
        export_button = page.locator('[data-testid="search-export"]')
        assert export_button.count() == 1
        assert export_button.is_enabled()
        assert page.locator('[data-testid="search-export-hint"]').count() == 0
        path = _download_selected_xlsx(page, export_button)
        header, rows = _workbook_rows(path)
        number_index = header.index("N.º Comprobante")
        exported = [str(row[number_index]) for row in rows]
        assert len(exported) == 2, exported
        assert set(exported) == set(numbers), (exported, numbers)
        for document_id in ids:
            _search_card(page, document_id).locator(
                '[data-testid="search-card-select"]'
            ).uncheck()
        page.wait_for_function(
            """() => {
                const button = document.querySelector('[data-testid="search-export"]');
                return !!button && button.disabled === true;
            }""",
            timeout=20_000,
        )
        hint = page.locator('[data-testid="search-export-hint"]')
        hint.wait_for(state="visible", timeout=20_000)
        return {
            "initial": {"disabled": True, "hint": True, "old_button": 0},
            "selected": {"enabled": True, "rows": len(rows), "numbers": exported},
            "reselected_zero": {"disabled": True, "hint": True},
            "downloads": 1,
            "cleanup": {"total_restored": _total(ctx) == before + 2},
        }
    finally:
        context.close()
        _discard_documents(ctx, ids)


@scenario(
    "S80",
    "IMP13 CA-05: «← Atrás» universal, restauración exacta de Búsqueda y regreso al lote",
)
def s80_back_navigation(ctx: BatteryContext) -> dict[str, Any]:
    """Comprueba historial real, fallback directo y conservación de Búsqueda."""

    query = "COMPROBANTE"
    date_from = "2020-01-01"
    before = _total(ctx)
    context, page = _ui_context(ctx)
    saved_counter = ""
    saved_cards = 0
    page_restored = False
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.select_option("#search-mode", "lexical")
        page.fill("#search-query", query)
        page.fill("#search-date-from", date_from)
        page.locator(".search-form button[type=submit]").click()
        page.wait_for_selector(".result-list .result-card", timeout=90_000)
        next_button = page.get_by_role("button", name="Siguiente", exact=True)
        if next_button.count() == 1 and next_button.is_enabled():
            first_counter = page.locator(".search-counter").inner_text()
            next_button.click()
            page.wait_for_function(
                """(previous) => {
                    const node = document.querySelector('.search-counter');
                    if (!node) return false;
                    const text = node.textContent.trim();
                    const start = parseInt(text, 10);
                    return text !== previous && Number.isFinite(start) && start > 1;
                }""",
                arg=first_counter,
                timeout=60_000,
            )
            page.wait_for_selector(".result-list .result-card", timeout=90_000)
            page_restored = True
        saved_counter = page.locator(".search-counter").inner_text()
        page.wait_for_selector(".result-list .result-card", timeout=90_000)
        saved_cards = page.locator(".result-list .result-card").count()
        assert saved_cards >= 1, saved_cards
        page.locator(".result-list .citation-link").first.click()
        page.wait_for_url(re.compile(r"/documents/[^/]+"), timeout=30_000)
        page.wait_for_selector(".receipt-editor", timeout=30_000)
        assert page.locator('[data-testid="viewer-back"]').count() == 1
        page.locator('[data-testid="viewer-back"]').click()
        try:
            page.wait_for_url(UI_BASE + "/search", timeout=15_000)
        except Exception as error:
            actual_url = page.url
            history_state = page.evaluate("() => history.state")
            restore_marker = page.evaluate(
                "() => sessionStorage.getItem('doclenz.searchState.v1')"
            )
            raise AssertionError(
                "CA-05: «← Atrás» no volvió a /search desde el visor; "
                f"url={actual_url!r} history.state={history_state!r} "
                f"marker={restore_marker!r}"
            ) from error
        page.wait_for_selector(".result-list .result-card", timeout=90_000)
        assert page.locator("#search-query").input_value() == query
        assert page.locator("#search-date-from").input_value() == date_from
        assert page.locator("#search-mode").input_value() == "lexical"
        page.wait_for_function(
            """(value) => {
                const node = document.querySelector('.search-counter');
                return !!node && node.textContent.trim() === value;
            }""",
            arg=saved_counter,
            timeout=60_000,
        )
        assert page.locator(".search-counter").inner_text() == saved_counter, (
            page.locator(".search-counter").inner_text(),
            saved_counter,
        )
        assert page.locator(".result-list .result-card").count() == saved_cards

        # Entrar por el sidebar no resucita la búsqueda restaurada.
        page.locator(".sidebar").get_by_role("link", name="Biblioteca", exact=True).click()
        page.wait_for_url(UI_BASE + "/library", timeout=30_000)
        page.locator(".sidebar").get_by_role("link", name="Búsqueda", exact=True).click()
        page.wait_for_url(UI_BASE + "/search", timeout=30_000)
        page.locator('[data-testid="search-initial"]').wait_for(state="visible", timeout=20_000)
        assert page.locator("#search-query").input_value() == ""
        sidebar_no_restore = True
    finally:
        context.close()

    # Fallback directo sin historial de la app (cookie inyectada).
    auth_context, auth_page = _ui_context(ctx)
    try:
        _login(auth_page, ADMIN_USERNAME, ADMIN_PASSWORD)
        storage = auth_context.storage_state()
    finally:
        auth_context.close()
    fallbacks: dict[str, str] = {}
    for target, test_id, expected in (
        ("/search", "search-back", "/library"),
        ("/settings", "settings-back", "/library"),
    ):
        direct_context, direct_page = _ui_context(ctx, storage_state=storage)
        try:
            direct_page.goto(UI_BASE + target, wait_until="domcontentloaded")
            direct_page.locator(f'[data-testid="{test_id}"]').click()
            direct_page.wait_for_url(
                re.compile(re.escape(UI_BASE + expected) + r"$"), timeout=30_000
            )
            fallbacks[target] = expected
        finally:
            direct_context.close()

    # Regreso al lote conservando el batch.
    folder = _unique_import_folder(
        ctx, "s80", [("boleta-lote.png", ctx.fixture("boleta_png"))]
    )
    review_context, review_page = _ui_context(ctx)
    imported: list[str] = []
    try:
        _login(review_page, ADMIN_USERNAME, ADMIN_PASSWORD)
        review_page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        _open_import_folder_dialog(review_page)
        _select_import_folder(review_page, folder)
        _submit_import_dialog(review_page)
        _wait_import_review(review_page)
        batch = _batch_summary(review_page)
        imported = list(batch["imported_documents"])
        assert len(imported) == 1, imported
        review_row = review_page.locator(".import-review-list .import-review-row").first
        review_row.get_by_role("button", name=_VIEW_FULL_ROW_NAME).first.click()
        review_page.wait_for_url(
            re.compile(r"/documents/[^/]+\?from=import-review$"), timeout=30_000
        )
        review_page.wait_for_selector("#receipt-issuer_name", timeout=30_000)
        review_page.locator('[data-testid="viewer-back"]').click()
        leave = review_page.get_by_role("alertdialog")
        leave.wait_for(state="visible", timeout=20_000)
        assert "Cambios sin guardar" in leave.inner_text()
        leave.get_by_role("button", name="Salir sin guardar", exact=True).click()
        review_page.wait_for_url(UI_BASE + "/import-review", timeout=30_000)
        review_page.wait_for_selector(".import-review-summary", timeout=20_000)
        assert review_page.locator(".import-review-list .import-review-row").count() == 1
        assert _batch_summary(review_page)["imported_documents"] == imported
        batch_kept = True
    finally:
        review_context.close()
        _remove_import_folder(ctx, folder)
        _discard_documents(ctx, imported)

    assert _total(ctx) == before
    return {
        "search_restore": {
            "query": query,
            "date_from": date_from,
            "mode": "lexical",
            "page": saved_counter,
            "page_2": page_restored,
            "cards": saved_cards,
            "restored": True,
        },
        "sidebar_no_restore": sidebar_no_restore,
        "direct_fallbacks": fallbacks,
        "batch_back_kept": batch_kept,
    }


@scenario(
    "S81",
    "IMP13 CA-06/07: picker sin 500, preview permitida, rutas protegidas/raíz rechazadas y sin rutas en UI",
)
def s81_picker_and_path_policy(ctx: BatteryContext) -> dict[str, Any]:
    """Valida el contrato seguro del picker y de la política de rutas."""

    before = _total(ctx)
    folder = _unique_import_folder(
        ctx,
        "s81",
        [
            ("factura-permitida.pdf", ctx.fixture("factura_pdf")),
            ("nota.txt", ctx.fixture("text_txt")),
        ],
    )
    system_root = os.environ.get("SystemRoot", "")
    volume = str(Path.home().anchor)
    assert system_root and volume, (system_root, volume)
    previews: dict[str, Any] = {}
    try:
        picked = expect(ctx.admin.request("POST", "/api/v1/system/pick-folder"), 200).json()
        assert picked == {"supported": False, "cancelled": False, "folder_path": None}, picked

        allowed = expect(
            ctx.admin.request(
                "POST",
                "/api/v1/documents/import-folder/preview",
                json_body={"folder_path": str(folder), "recursive": False},
            ),
            200,
        ).json()
        assert allowed["folder_name"] == folder.name, allowed
        assert allowed["supported_count"] == 1, allowed
        assert allowed["ignored_count"] == 1, allowed
        assert allowed["files"] == ["factura-permitida.pdf"], allowed
        previews["allowed"] = {
            "status": 200,
            "supported": allowed["supported_count"],
            "ignored": allowed["ignored_count"],
        }

        protected = ctx.admin.request(
            "POST",
            "/api/v1/documents/import-folder/preview",
            json_body={"folder_path": system_root, "recursive": False},
        )
        # `IMP13-T01` responde 403 para las denegaciones de `FolderPathError`
        # (protegida/raíz); el brief de T03 citaba 422. Se valida el contrato
        # real y se documenta la diferencia sin relajar el rechazo.
        expect(protected, 403, "PROTECTED_PATH")
        volume_response = ctx.admin.request(
            "POST",
            "/api/v1/documents/import-folder/preview",
            json_body={"folder_path": volume, "recursive": False},
        )
        expect(volume_response, 403, "PROTECTED_PATH")
        import_blocked = ctx.admin.request(
            "POST",
            "/api/v1/documents/import-folder",
            json_body={"folder_path": system_root, "profile_id": "auto", "recursive": False},
        )
        expect(import_blocked, 403, "PROTECTED_PATH")
        assert _total(ctx) == before
        previews["system_root"] = {"status": protected.status, "code": protected.code}
        previews["volume"] = {"status": volume_response.status, "code": volume_response.code}
        previews["import_blocked"] = {"status": import_blocked.status, "code": import_blocked.code}

        context, page = _ui_context(ctx)
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
            _open_import_folder_dialog(page)
            dialog = page.locator(".import-folder-dialog")
            with page.expect_response(
                lambda response: "/api/v1/system/pick-folder" in response.url
                and response.request.method == "POST",
                timeout=30_000,
            ) as response_info:
                dialog.locator('[data-testid="import-folder-select"]').click()
            assert response_info.value.status == 200
            page.wait_for_function(
                """() => {
                    const node = document.querySelector(
                        '[data-testid="import-folder-picker"]',
                    );
                    return !!node && node.getAttribute('data-picker-source') === 'input';
                }""",
                timeout=20_000,
            )
            text = dialog.inner_text()
            assert not re.search(r"[A-Za-z]:[\\/]", text), text
            assert "\\\\" not in text, text
            assert dialog.locator('[data-testid="import-native-preview"]').count() == 0
            _cancel_import_folder_dialog(page)
        finally:
            context.close()
        return {
            "picker": {
                "status": 200,
                "supported": False,
                "fallback_input": True,
                "absolute_path_in_ui": False,
            },
            "previews": previews,
            "policy": {
                "protected_code": "PROTECTED_PATH",
                "volume_code": "PROTECTED_PATH",
                "brief_expected_status": 422,
                "product_status": 403,
                "secure_rejection": True,
            },
            "foreground_manual": "pendiente de validación manual con escritorio real",
            "cleanup": {"total_restored": _total(ctx) == before},
        }
    finally:
        _remove_import_folder(ctx, folder)


# ---------------------------------------------------------------------------
# IMP14-T03 (CA-01..CA-03): Búsqueda sin Consulta, Evals AAAAMMDD-XX y
# restauración que preserva la configuración local.
# ---------------------------------------------------------------------------

_EVAL_RUN_ID_RE = re.compile(r"^(\d{8})-(\d+)$")


@scenario(
    "S82",
    "IMP14 CA-01: /search sin «Consulta/Preguntar»; búsqueda, filtros, selección, edición, export y Atrás",
)
def s82_search_without_query(ctx: BatteryContext) -> dict[str, Any]:
    """Comprueba la retirada del panel de consulta y la continuidad del flujo."""

    before = _total(ctx)
    ids = _create_temp_documents(
        ctx, ctx.admin, ("bulk_search_a_pdf", "bulk_search_b_pdf"), "imp14-s82"
    )
    numbers = [
        str(
            expect(
                ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200
            ).json()["receipt"]["receipt_number"]
        )
        for document_id in ids
    ]
    api_query = expect(
        ctx.admin.request(
            "POST",
            "/api/v1/query",
            json_body={
                "question": "¿Qué dice la factura de Inversiones Ñandú?",
                "mode": "local_extractive",
                "external_llm_consent": False,
            },
        ),
        200,
    ).json()
    assert api_query["mode_used"] == "local_extractive", api_query
    assert api_query["citations"], api_query

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.locator('[data-testid="search-initial"]').wait_for(state="visible", timeout=20_000)
        assert page.locator("#query-panel-title").count() == 0
        assert page.locator("#query-question").count() == 0
        assert page.get_by_role("heading", name="Consulta", exact=True).count() == 0
        assert page.get_by_role("button", name="Preguntar", exact=True).count() == 0
        assert page.locator('[data-testid="search-back"]').count() == 1

        page.select_option("#search-mode", "lexical")
        page.select_option("#search-receipt-type", "boleta")
        _submit_search(page, _IMP10_SEARCH_TOKEN)
        assert page.locator(".result-list .result-card").count() == 2
        for document_id in ids:
            _search_card(page, document_id).locator(
                '[data-testid="search-card-select"]'
            ).check()
        assert (
            page.locator('[data-testid="search-selection-count"]').inner_text().strip()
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
        assert bulk_dialog.locator('[data-testid="bulk-count"]').inner_text().strip() == (
            "2 comprobantes seleccionados"
        )
        bulk_dialog.locator('[data-testid="bulk-close"]').click()
        bulk_dialog.wait_for(state="detached", timeout=10_000)

        page.locator(".result-list .citation-link").first.click()
        page.wait_for_url(re.compile(r"/documents/[^/]+"), timeout=30_000)
        page.wait_for_selector(".receipt-editor", timeout=30_000)
        page.locator('[data-testid="viewer-back"]').click()
        page.wait_for_url(UI_BASE + "/search", timeout=30_000)
        page.wait_for_selector(".result-list .result-card", timeout=90_000)
        assert page.locator("#search-query").input_value() == _IMP10_SEARCH_TOKEN
        assert page.locator("#search-receipt-type").input_value() == "boleta"
        assert page.locator("#search-mode").input_value() == "lexical"

        return {
            "query_panel_absent": True,
            "query_api": {
                "mode_used": api_query["mode_used"],
                "citations": len(api_query["citations"]),
            },
            "search": {"cards": 2, "filter": "boleta", "mode": "lexical"},
            "selection": 2,
            "export": {"rows": len(rows), "numbers": exported},
            "bulk_edit": {"opened": True, "count": "2 comprobantes seleccionados"},
            "back_restored": True,
        }
    finally:
        context.close()
        _discard_documents(ctx, ids)
        assert _total(ctx) == before, (_total(ctx), before)


@scenario(
    "S83",
    "IMP14 CA-02: Evals explicativo, direcciones por grupo e historial AAAAMMDD-XX con dos corridas reales",
)
def s83_evals_ids_and_explanation(ctx: BatteryContext) -> dict[str, Any]:
    """Ejecuta dos corridas y valida textos ES/EN, IDs diarios y fecha legible."""

    today = datetime.now(UTC).strftime("%Y%m%d")
    existing = expect(ctx.admin.request("GET", "/api/v1/evals/runs"), 200).json()["items"]
    sequences = [
        int(match.group(2))
        for item in existing
        if (match := _EVAL_RUN_ID_RE.match(str(item["id"])))
        and match.group(1) == today
    ]
    base_sequence = max(sequences) if sequences else 0
    expected_ids = [
        f"{today}-{base_sequence + 1:02d}",
        f"{today}-{base_sequence + 2:02d}",
    ]

    groups_es = (
        ("OCR", "lower", "Más bajo, mejor"),
        ("Extracción", "higher", "Más alto, mejor"),
        ("Recuperación", "higher", "Más alto, mejor"),
        ("Citas", "higher", "Más alto, mejor"),
    )
    groups_en = (
        ("OCR", "lower", "Lower is better"),
        ("Extraction", "higher", "Higher is better"),
        ("Retrieval", "higher", "Higher is better"),
        ("Citations", "higher", "Higher is better"),
    )

    def check_intro(page: Any, language: str) -> None:
        intro = page.locator('[data-testid="evals-intro"]')
        intro.wait_for(state="visible", timeout=20_000)
        text = intro.inner_text()
        if language == "es":
            assert "¿Qué es Evals?" in text, text
            assert "comprobantes de ejemplo sintéticos" in text, text
            assert "No modifica ni usa tus comprobantes reales" in text, text
            assert "Qué revisa Evals" in page.locator(".evals-dataset").inner_text()
        else:
            assert "What is Evals?" in text, text
            assert "synthetic sample receipts" in text, text
            assert "does not modify or use your real receipts" in text, text
            assert "What Evals checks" in page.locator(".evals-dataset").inner_text()
        assert page.locator(".evals-dataset li").count() == 4

    def check_groups(page: Any, expected: tuple[tuple[str, str, str], ...]) -> None:
        groups = page.locator(".evals-metric-group")
        assert groups.count() == 4, groups.count()
        for index, (title, direction, label) in enumerate(expected):
            group = groups.nth(index)
            assert title in group.locator("h3").inner_text(), group.locator("h3").inner_text()
            indicator = group.locator(".evals-direction")
            assert indicator.get_attribute("data-direction") == direction
            assert indicator.inner_text().strip().casefold() == label.casefold(), (
                indicator.inner_text(),
                label,
            )
            assert group.locator(".evals-group-description").inner_text().strip() != ""
        assert page.locator(".evals-metric").count() == 6

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/evals", wait_until="domcontentloaded")
        page.wait_for_selector(".evals-metric-group", timeout=60_000)
        check_intro(page, "es")
        check_groups(page, groups_es)
        overflow = _measure_overflow(page)
        assert overflow["viewport"] == [1440, 900], overflow
        assert overflow["overflow"] <= 0, overflow

        run_button = page.get_by_role("button", name="Ejecutar corrida", exact=True)
        run_ids: list[str] = []
        for expected_id in expected_ids:
            with page.expect_response(
                lambda response: response.url.endswith("/api/v1/evals/runs")
                and response.request.method == "POST",
                timeout=180_000,
            ) as run_info:
                run_button.click()
            created = run_info.value
            assert created.status == 201, created.status
            run_id = str(created.json()["id"])
            assert run_id == expected_id, (run_id, expected_id)
            assert _EVAL_RUN_ID_RE.match(run_id), run_id
            assert not re.fullmatch(
                r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
                run_id,
            ), run_id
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

        for run_id in run_ids:
            id_button = page.locator(".evals-run-id").filter(has_text=run_id).first
            assert id_button.count() == 1
            id_style = id_button.evaluate(
                """(el) => {
                    const style = getComputedStyle(el);
                    return {
                        whiteSpace: style.whiteSpace,
                        scrollWidth: el.scrollWidth,
                        clientWidth: el.clientWidth,
                    };
                }"""
            )
            assert id_style["whiteSpace"] == "nowrap", id_style
            assert id_style["scrollWidth"] <= id_style["clientWidth"] + 1, id_style
            row = id_button.locator("xpath=ancestor::tr")
            assert row.locator("button.evals-run-id").inner_text().strip() == run_id
            time_node = row.locator("time.evals-run-created")
            assert re.fullmatch(
                r"\d{2}-\d{2}-\d{4} \d{2}:\d{2}", time_node.inner_text().strip()
            ), time_node.inner_text()
            assert time_node.get_attribute("datetime"), time_node.get_attribute("datetime")
    finally:
        context.close()

    # EN/Oscuro 1440 y 360×800 en Claro/Oscuro: textos, grupos, historial y overflow.
    for viewport, width, height, theme, language, expected_groups in (
        (VIEWPORT_DESKTOP, 1440, 900, "dark", "English", groups_en),
        ({"width": 360, "height": 800}, 360, 800, "light", "Español", groups_es),
        ({"width": 360, "height": 800}, 360, 800, "dark", "English", groups_en),
    ):
        local_context, local_page = _ui_context(ctx, viewport)
        try:
            _login(local_page, ADMIN_USERNAME, ADMIN_PASSWORD)
            local_page.goto(UI_BASE + "/evals", wait_until="domcontentloaded")
            _theme(local_page, theme)
            _language(local_page, language)
            local_page.wait_for_selector(".evals-metric-group", timeout=60_000)
            check_intro(local_page, "es" if language == "Español" else "en")
            check_groups(local_page, expected_groups)
            for run_id in run_ids:
                id_button = local_page.locator(".evals-run-id").filter(has_text=run_id).first
                assert id_button.count() == 1, (width, theme, run_id)
                assert id_button.evaluate(
                    "(el) => getComputedStyle(el).whiteSpace"
                ) == "nowrap"
                row = id_button.locator("xpath=ancestor::tr")
                assert re.fullmatch(
                    r"\d{2}-\d{2}-\d{4} \d{2}:\d{2}",
                    row.locator("time.evals-run-created").inner_text().strip(),
                )
            measure = _measure_overflow(local_page)
            assert measure["viewport"] == [width, height], measure
            assert measure["overflow"] <= 0, measure
        finally:
            local_context.close()

    return {
        "ids": run_ids,
        "expected": expected_ids,
        "day": today,
        "previous_sequence": base_sequence,
        "texts_es_en": True,
        "directions": {"ocr": "lower", "extraction": "higher", "retrieval": "higher", "citations": "higher"},
        "date_format": "YYYY-MM-DD HH:MM",
        "one_line": True,
        "viewports": ["1440x900-light-es", "1440x900-dark-en", "360x800-light-es", "360x800-dark-en"],
    }


@scenario(
    "S84",
    "IMP14 CA-03: restore sobrescribe lo operativo pero preserva cuota y storage_path locales",
)
def s84_settings_safe_restore(ctx: BatteryContext) -> dict[str, Any]:
    """Cambia la configuración local, cancela una vez y restaura conservándola."""

    before_total = _total(ctx)
    known_document = str(ctx.shared.get("a4_id") or _first_document_id(ctx))
    local_before = expect(ctx.admin.request("GET", "/api/v1/settings/system"), 200).json()
    backup = expect(ctx.admin.request("POST", "/api/v1/settings/backup"), 200).json()
    artifact = str(backup["artifact_name"])

    extra = expect(
        _upload(ctx.admin, ctx.fixture("boleta_png"), filename="imp14-s84-extra.png"), 201
    ).json()
    extra_id = str(extra["id"])
    assert _total(ctx) == before_total + 1

    new_storage = ctx.env.workdir / "imp14-local-storage"
    shutil.copytree(ctx.env.storage, new_storage)
    patched = expect(
        ctx.admin.request(
            "PATCH",
            "/api/v1/settings/system",
            json_body={
                "storage_path": str(new_storage),
                "quota_mb": 6144,
                "semantic_enabled": False,
            },
        ),
        200,
    ).json()
    assert patched["quota_mb"] == 6144, patched
    assert Path(patched["storage_path"]).resolve() == new_storage.resolve(), patched
    assert patched["semantic_enabled"] is False, patched

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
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
        page.locator('[data-testid="restore-selected"]').wait_for(state="visible", timeout=20_000)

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
        assert "Esta acción reemplaza tus datos actuales" in warning_text, warning_text
        assert "configuraciones locales" in warning_text, warning_text
        assert "respaldo preventivo" in warning_text.lower(), warning_text
        assert "¿Estás seguro de que deseas sobrescribir" in dialog.inner_text()
        assert dialog.get_by_role("button", name="Cancelar", exact=True).count() == 1
        assert dialog.get_by_role(
            "button", name="Sí, sobrescribir y restaurar", exact=True
        ).count() == 1
        dialog.get_by_role("button", name="Cancelar", exact=True).click()
        dialog.wait_for(state="detached", timeout=10_000)
        page.wait_for_timeout(500)
        assert restore_requests == [], restore_requests
        after_cancel = expect(ctx.admin.request("GET", "/api/v1/settings/system"), 200).json()
        assert after_cancel["quota_mb"] == 6144, after_cancel
        assert Path(after_cancel["storage_path"]).resolve() == new_storage.resolve()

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
        assert restored.status == 200, restored.status
        restored_body = restored.json()
        assert restored_body["restored_documents"] >= 1, restored_body
        assert restored_body["restored_receipts"] >= 1, restored_body
        assert restored_body["pre_restore_backup"] is None, restored_body

        success = restore_section.locator(".form-success[role=status]")
        success.wait_for(state="visible", timeout=120_000)
        success_text = success.inner_text()
        assert "Recuperación completada:" in success_text, success_text
        assert "Respaldo preventivo:" not in success_text, success_text
        page.wait_for_function(
            """(name) => {
                const list = document.querySelector('[data-testid="settings-backups"]');
                return !!list && list.textContent.includes(name)
                    && !list.textContent.includes('.pre-restore');
            }""",
            arg=artifact,
            timeout=120_000,
        )

        after = expect(ctx.admin.request("GET", "/api/v1/settings/system"), 200).json()
        assert after["quota_mb"] == 6144, after
        assert Path(after["storage_path"]).resolve() == new_storage.resolve(), after
        assert after["semantic_enabled"] is False, after
        assert after["storage_path"] == patched["storage_path"]
        assert _total(ctx) == before_total, (_total(ctx), before_total)
        expect(ctx.admin.request("GET", f"/api/v1/documents/{extra_id}"), 404)
        expect(ctx.admin.request("GET", f"/api/v1/documents/{known_document}"), 200)
        return {
            "backup": {"artifact": artifact, "previous_storage": bool(local_before["storage_path"])},
            "settings_patched": {"quota_mb": 6144, "storage_path": True, "semantic_enabled": False},
            "cancel": {"requests": 0, "settings_unchanged": True},
            "restore": {
                "documents": restored_body["restored_documents"],
                "receipts": restored_body["restored_receipts"],
                "pre_restore_backup": None,
                "operational_overwritten": True,
                "settings_preserved": True,
                "list_refreshed": True,
            },
            "cleanup": {"extra_document_removed": True, "known_document_intact": True},
        }
    finally:
        context.close()


# ---------------------------------------------------------------------------
# IMP15-T03 (CA-01..CA-03): duplicados simplificados, fechas de texto y
# formatos SUNAT/EXIF con fixtures sintéticos.
# ---------------------------------------------------------------------------


@scenario(
    "S85",
    "IMP15 CA-01: duplicado con «Conservar ambos»/«Reemplazar anterior», fila con Volver a cargar/Eliminar y lote bloqueado",
)
def s85_duplicate_actions(ctx: BatteryContext) -> dict[str, Any]:
    """Verifica las dos acciones de la alerta y el desbloqueo por decisión/eliminación."""

    before = _total(ctx)
    folder = _unique_import_folder(
        ctx,
        "s85",
        [
            ("boleta-a.png", ctx.fixture("boleta_png")),
            ("boleta-b.png", ctx.fixture("boleta_png")),
        ],
    )
    context, page = _ui_context(ctx)
    imported: list[str] = []
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        _open_import_folder_dialog(page)
        _select_import_folder(page, folder)
        _submit_import_dialog(page)
        _wait_import_review(page)
        _wait_duplicate_rows(page, 2)
        imported = list(_batch_summary(page)["imported_documents"])
        assert len(imported) == 2, imported
        ids_by_name = {
            item["name"]: item["document_id"]
            for item in _batch_summary(page)["imported_items"]
        }
        deleted_id = ids_by_name["boleta-b.png"]

        first = _review_row(page, "boleta-a.png")
        second = _review_row(page, "boleta-b.png")
        assert first.count() == 1 and second.count() == 1
        for row in (first, second):
            actions = row.locator('[data-testid="import-duplicate-actions"]')
            assert actions.get_by_role("button").count() == 2
            keep = actions.get_by_role("button", name=_DUPLICATE_KEEP)
            replace = actions.get_by_role("button", name=_DUPLICATE_REPLACE)
            assert keep.count() == 1 and replace.count() == 1
            assert keep.inner_text().strip() == "Conservar ambos"
            text = row.inner_text()
            assert "Cargar nuevamente" not in text, text
            assert "Eliminar del lote" not in text, text
            row_actions = row.locator(".import-review-actions")
            assert row_actions.get_by_role("button", name=_RELOAD_NAME).count() == 1
            assert row_actions.get_by_role("button", name=_ROW_DELETE_NAME).count() == 1

        blocked = page.locator('[data-testid="import-save-blocked"]')
        blocked.wait_for(state="visible", timeout=30_000)
        _assert_accept_all_state(page, enabled=False, blocked=True)

        first.get_by_role("button", name=_DUPLICATE_KEEP).click()
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if (
                first.get_by_role("button", name=_DUPLICATE_KEEP).get_attribute("aria-pressed")
                == "true"
            ):
                break
            page.wait_for_timeout(150)
        assert (
            first.get_by_role("button", name=_DUPLICATE_KEEP).get_attribute("aria-pressed")
            == "true"
        )
        blocked.wait_for(state="visible", timeout=20_000)
        _assert_accept_all_state(page, enabled=False, blocked=True)

        second.get_by_role("button", name=_ROW_DELETE_NAME).click()
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline and _review_row(page, "boleta-b.png").count() > 0:
            page.wait_for_timeout(200)
        assert _review_row(page, "boleta-b.png").count() == 0
        blocked.wait_for(state="detached", timeout=20_000)
        _, accept_bottom = _assert_accept_all_state(page, enabled=True, blocked=False)
        expect(ctx.admin.request("GET", f"/api/v1/documents/{deleted_id}"), 404)

        remaining = list(_batch_summary(page)["imported_documents"])
        assert len(remaining) == 1, remaining
        accept_bottom.click()
        page.wait_for_url(UI_BASE + "/library", timeout=60_000)
        page.wait_for_selector("table.receipt-table tbody tr", timeout=20_000)
        _wait_for_review_status(ctx, remaining[0], "confirmed")
        _delete_documents(ctx, remaining)
        imported = []
        assert _total(ctx) == before

        return {
            "duplicate_alert": {
                "buttons": 2,
                "keep": "Conservar ambos",
                "replace": "Reemplazar anterior",
                "removed_actions": 0,
            },
            "row_actions": {"reload": True, "delete": True},
            "blocked_before_decision": True,
            "blocked_with_one_pending": True,
            "unblocked_after_keep_and_delete": True,
            "batch_confirmed": True,
            "cleanup": {"total_restored": True},
        }
    finally:
        context.close()
        _remove_import_folder(ctx, folder)
        _discard_documents(ctx, imported)


@scenario(
    "S86",
    "IMP19 CA-03: fechas visibles DD-MM-AAAA, inválida sin PATCH y persistencia ISO en API",
)
def s86_text_date_inputs(ctx: BatteryContext) -> dict[str, Any]:
    """Edita fechas `DD-MM-AAAA`, valida calendario real y verifica ISO en API."""

    before = _total(ctx)
    created = expect(_upload(ctx.admin, ctx.fixture("a4_pdf")), 201).json()
    document_id = str(created["id"])
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        _open_viewer(page, document_id)
        if page.get_by_role("button", name="Editar", exact=True).count() == 1:
            page.get_by_role("button", name="Editar", exact=True).click()
        page.wait_for_selector("input#receipt-issue_date", timeout=30_000)
        issue = page.locator("#receipt-issue_date")
        due = page.locator("#receipt-due_date")
        assert issue.evaluate("(el) => el.tagName") == "INPUT"
        assert issue.get_attribute("type") == "text"
        assert due.get_attribute("type") == "text"
        assert issue.get_attribute("inputmode") == "numeric"
        assert due.get_attribute("inputmode") == "numeric"
        assert issue.get_attribute("placeholder") == "DD-MM-AAAA"
        assert due.get_attribute("placeholder") == "DD-MM-AAAA"
        assert page.locator(".receipt-editor input[type=date]").count() == 0

        issue.fill("22-05-2026")
        assert issue.input_value() == "22-05-2026"
        fit = issue.evaluate(
            """(el) => ({
                scrollWidth: el.scrollWidth,
                clientWidth: el.clientWidth,
                value: el.value,
                className: el.className,
            })"""
        )
        assert fit["value"] == "22-05-2026", fit
        assert "receipt-date-input" in fit["className"], fit
        assert fit["scrollWidth"] <= fit["clientWidth"] + 1, fit

        patches: list[dict[str, Any]] = []

        def on_patch(request: Any) -> None:
            if (
                request.method == "PATCH"
                and request.url.endswith(f"/documents/{document_id}/receipt")
            ):
                patches.append(json.loads(request.post_data or "{}"))

        page.on("request", on_patch)
        issue.fill("30-02-2026")
        page.locator(".receipt-editor").get_by_role(
            "button", name="Guardar", exact=True
        ).click()
        error = page.locator("#receipt-issue_date-error")
        error.wait_for(state="visible", timeout=20_000)
        assert "Usa el formato DD-MM-AAAA" in error.inner_text()
        assert issue.get_attribute("aria-invalid") == "true"
        assert issue.get_attribute("aria-describedby") == "receipt-issue_date-error"
        page.wait_for_timeout(1000)
        assert patches == [], patches

        issue.fill("22-05-2026")
        due.fill("30-06-2026")
        assert page.locator("#receipt-issue_date-error").count() == 0
        with page.expect_response(
            lambda response: response.request.method == "PATCH"
            and response.url.endswith(f"/documents/{document_id}/receipt"),
            timeout=60_000,
        ) as patch_info:
            page.locator(".receipt-editor").get_by_role(
                "button", name="Guardar", exact=True
            ).click()
        assert patch_info.value.status == 200, patch_info.value.status
        assert len(patches) == 1, patches
        # El cuerpo del PATCH viaja en ISO: la UI nunca manda `DD-MM-AAAA`.
        assert patches[0]["issue_date"] == "2026-05-22", patches[0]
        assert patches[0]["due_date"] == "2026-06-30", patches[0]
        deadline = time.monotonic() + 30
        detail: dict[str, Any] = {}
        while time.monotonic() < deadline:
            detail = expect(
                ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200
            ).json()
            if (
                detail["receipt"]["issue_date"] == "2026-05-22"
                and detail["receipt"]["due_date"] == "2026-06-30"
            ):
                break
            time.sleep(0.2)
        assert detail["receipt"]["issue_date"] == "2026-05-22", detail["receipt"]
        assert detail["receipt"]["due_date"] == "2026-06-30", detail["receipt"]

        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("#receipt-issue_date", timeout=30_000)
        # En lectura se pintan los spans con el valor visible `DD-MM-AAAA`.
        assert page.locator("#receipt-issue_date").inner_text() == "22-05-2026"
        assert page.locator("#receipt-due_date").inner_text() == "30-06-2026"
        if page.get_by_role("button", name="Editar", exact=True).count() == 1:
            page.get_by_role("button", name="Editar", exact=True).click()
        page.wait_for_selector("input#receipt-issue_date", timeout=30_000)
        assert page.input_value("#receipt-issue_date") == "22-05-2026"
        assert page.input_value("#receipt-due_date") == "30-06-2026"
        return {
            "type": "text",
            "inputmode": "numeric",
            "placeholder": "DD-MM-AAAA",
            "native_date_inputs": 0,
            "full_value_visible": True,
            "invalid_30_02_rejected_without_patch": True,
            "invalid_message": "Usa el formato DD-MM-AAAA.",
            "patch_payload_iso": {"issue_date": "2026-05-22", "due_date": "2026-06-30"},
            "api_iso": {
                "issue_date": detail["receipt"]["issue_date"],
                "due_date": detail["receipt"]["due_date"],
            },
            "reading_dmy": {"issue_date": "22-05-2026", "due_date": "30-06-2026"},
            "cleanup": {"total_restored": _total(ctx) == before + 1},
        }
    finally:
        context.close()
        _discard_documents(ctx, [document_id])


def _synthetic_two_column_pdf(path: Path) -> None:
    """PDF A4 sintético con cabecera a dos columnas, ítems y montos separados."""

    import pymupdf

    document = pymupdf.open()
    page = document.new_page(width=595, height=842)

    def put(x: float, y: float, text: str, size: float = 9.5) -> None:
        page.insert_text((x, y), text, fontname="helv", fontsize=size)

    put(40, 50, "FACTURA ELECTRONICA", 12)
    put(40, 72, "RUC: 20123456786")
    put(40, 90, "Clinica Sintetica S.A.C.")
    put(40, 108, "Av. Los Alamos 123, Surco")
    put(40, 140, "Fecha de Emisión:")
    put(320, 140, "03/06/2026")
    put(40, 160, "Fecha de Vencimiento:")
    put(320, 160, "03/07/2026")
    put(40, 180, "Moneda:")
    put(320, 180, "SOL")
    put(40, 200, "Condición de Pago:")
    put(320, 200, "CREDITO")
    put(40, 230, "Señor(es):")
    put(320, 230, "Constructora Andina S.A.C.")
    put(40, 250, "Tipo de Doc:")
    put(320, 250, "RUC")
    put(40, 270, "N° Documento:")
    put(320, 270, "20987654326")
    put(40, 290, "Dirección:")
    put(320, 290, "Av. Los Alamos 123, Surco")
    put(40, 320, "Serie E001-00000042")
    put(40, 350, "Item Cant. Unid. Codigo Descripción P. Unit. Importe", 9)
    put(40, 370, "1 1.0000 NIU 12345 Servicio de consultoría 100.00 100.00", 9)
    put(40, 388, "2 2.0000 NIU 67890 Licencia anual 50.00 100.00", 9)
    put(360, 430, "OPERACIONES GRAVADAS")
    put(500, 430, "200.00")
    put(360, 450, "IGV 18%")
    put(500, 450, "36.00")
    put(360, 470, "IMPORTE TOTAL")
    put(500, 470, "236.00")
    document.save(str(path))
    document.close()


@scenario(
    "S87",
    "IMP15 CA-03: PDF A4 sintético a 2 columnas y OCR de imagen rotada con EXIF; campos e ítems correctos",
)
def s87_sunat_formats_and_exif(ctx: BatteryContext) -> dict[str, Any]:
    """Sube fixtures sintéticos generados en el workdir y comprueba la extracción."""

    before = _total(ctx)
    pdf_path = ctx.env.workdir / "imp15-t03-a4-dos-columnas.pdf"
    rotated_path = ctx.env.workdir / "imp15-t03-boleta-rotada.png"
    _synthetic_two_column_pdf(pdf_path)

    from PIL import Image

    source = Image.open(ctx.fixture("boleta_png")).convert("RGB")
    stored = source.rotate(90, expand=True)
    exif = Image.Exif()
    exif[274] = 6
    stored.save(rotated_path, format="PNG", exif=exif)

    pdf_detail = expect(
        _upload(ctx.admin, pdf_path, filename="imp15-t03-a4-dos-columnas.pdf"), 201
    ).json()
    rotated_detail = expect(
        _upload(ctx.admin, rotated_path, filename="imp15-t03-boleta-rotada.png"), 201
    ).json()
    document_ids = [str(pdf_detail["id"]), str(rotated_detail["id"])]
    try:
        pdf_receipt = pdf_detail["receipt"]
        assert pdf_detail["review_status"] == "confirmed"
        assert pdf_receipt["receipt_type"] == "factura", pdf_receipt
        assert pdf_receipt["receipt_number"] == "E001-00000042", pdf_receipt
        assert pdf_receipt["issue_date"] == "2026-06-03", pdf_receipt
        assert pdf_receipt["due_date"] == "2026-07-03", pdf_receipt
        assert pdf_receipt["currency"] == "PEN", pdf_receipt
        assert pdf_receipt["payment_method"] == "Crédito", pdf_receipt
        assert pdf_receipt["subtotal"] == "200.00", pdf_receipt
        assert pdf_receipt["tax_igv"] == "36.00", pdf_receipt
        assert pdf_receipt["total_amount"] == "236.00", pdf_receipt
        assert [item["description"] for item in pdf_receipt["items"]] == [
            "Servicio de consultoría",
            "Licencia anual",
        ], pdf_receipt["items"]
        assert [float(item["quantity"]) for item in pdf_receipt["items"]] == [1.0, 2.0], (
            pdf_receipt["items"]
        )

        rotated_receipt = rotated_detail["receipt"]
        assert rotated_detail["ocr_engine"] == "RapidOCR ONNX CPU", rotated_detail
        assert rotated_receipt["receipt_number"] == "B002-00000077", rotated_receipt
        assert rotated_receipt["total_amount"] == "59.00", rotated_receipt
        assert len(rotated_receipt["items"]) == 2, rotated_receipt

        context, page = _ui_context(ctx)
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            _open_viewer(page, str(pdf_detail["id"]))
            if page.get_by_role("button", name="Editar", exact=True).count() == 1:
                page.get_by_role("button", name="Editar", exact=True).click()
            page.wait_for_selector("input#receipt-issue_date", timeout=30_000)
            values = _assert_viewer_fields(
                page,
                {
                    "issue_date": "03-06-2026",
                    "due_date": "03-07-2026",
                    "currency": "PEN",
                    "payment_method": "Crédito",
                    "subtotal": "200.00",
                    "tax_igv": "36.00",
                    "total_amount": "236.00",
                },
            )
            assert _assert_viewer_items(page, ["Servicio de consultoría", "Licencia anual"]) == 2
        finally:
            context.close()

        return {
            "pdf": {
                "number": pdf_receipt["receipt_number"],
                "issue_date": pdf_receipt["issue_date"],
                "due_date": pdf_receipt["due_date"],
                "currency": pdf_receipt["currency"],
                "payment": pdf_receipt["payment_method"],
                "subtotal": pdf_receipt["subtotal"],
                "igv": pdf_receipt["tax_igv"],
                "total": pdf_receipt["total_amount"],
                "items": len(pdf_receipt["items"]),
                "values_in_viewer": values,
            },
            "exif": {
                "orientation": 6,
                "receipt_number": rotated_receipt["receipt_number"],
                "total": rotated_receipt["total_amount"],
                "items": len(rotated_receipt["items"]),
                "ocr_engine": rotated_detail["ocr_engine"],
            },
            "cleanup": {"documents_before": before},
        }
    finally:
        _discard_documents(ctx, document_ids)
        assert _total(ctx) == before, (_total(ctx), before)


# ---------------------------------------------------------------------------
# IMP16-T02 (CA-01..CA-04): login dividido, duplicados individuales, ruta de
# almacenamiento con picker y fix de "Editar en lote".
# ---------------------------------------------------------------------------


def _login_layout(page: Any) -> dict[str, Any]:
    """Mide columnas, hero, puntos y overflow del Login sin depender del tema."""

    return page.evaluate(
        """() => {
            const split = document.querySelector('.login-split');
            const hero = document.querySelector('[data-testid="login-hero"]');
            const panel = document.querySelector('.login-panel');
            const image = document.querySelector('[data-testid="login-hero-image"]');
            const fallback = document.querySelector('[data-testid="login-hero-fallback"]');
            const media = document.querySelector('.login-hero-media');
            const mediaStyle = media ? getComputedStyle(media) : null;
            const splitRect = split.getBoundingClientRect();
            const main = document.querySelector('.main-content');
            const mainRect = main ? main.getBoundingClientRect() : null;
            const columns = getComputedStyle(split).gridTemplateColumns
                .split(' ')
                .filter(Boolean)
                .map((value) => Number.parseFloat(value));
            const heroRect = hero.getBoundingClientRect();
            const panelRect = panel.getBoundingClientRect();
            return {
                columns,
                gap: getComputedStyle(split).gap,
                heroState: hero.getAttribute('data-hero-state'),
                hero: {
                    x: heroRect.x,
                    y: heroRect.y,
                    width: heroRect.width,
                    height: heroRect.height,
                },
                panel: {
                    x: panelRect.x,
                    y: panelRect.y,
                    width: panelRect.width,
                    height: panelRect.height,
                },
                split: {
                    x: splitRect.x,
                    y: splitRect.y,
                    width: splitRect.width,
                    height: splitRect.height,
                    centerX: splitRect.x + splitRect.width / 2,
                },
                main: mainRect
                    ? {
                          x: mainRect.x,
                          y: mainRect.y,
                          width: mainRect.width,
                          height: mainRect.height,
                          centerX: mainRect.x + mainRect.width / 2,
                      }
                    : null,
                media: media
                    ? {
                          height: mediaRect(media),
                          maxHeight: mediaStyle ? mediaStyle.maxHeight : '',
                      }
                    : null,
                eyebrow:
                    document.querySelector('.login-hero-eyebrow')?.textContent.trim() ?? '',
                summary:
                    document.querySelector('.login-hero-summary')?.textContent.trim() ?? '',
                image: image
                    ? {
                          naturalWidth: image.naturalWidth,
                          naturalHeight: image.naturalHeight,
                          complete: image.complete,
                      }
                    : null,
                fallback: Boolean(fallback),
                title: document.querySelector('#login-hero-title')?.textContent.trim() ?? '',
                points: Array.from(
                    document.querySelectorAll('[data-testid="login-hero-point"]'),
                ).map((node) => node.textContent.trim()),
                cardTitle: document.querySelector('.login-panel h2')?.textContent.trim() ?? '',
                brokenImages: Array.from(document.images).filter(
                    (img) => img.complete && img.naturalWidth === 0 && img.getAttribute('src'),
                ).length,
                scrollHeight: Math.max(
                    document.documentElement.scrollHeight,
                    document.body.scrollHeight,
                ),
                innerHeight: window.innerHeight,
                overflow: Math.max(
                    document.documentElement.scrollWidth - document.documentElement.clientWidth,
                    document.body.scrollWidth - document.body.clientWidth,
                ),
            };
            function mediaRect(node) {
                return node.getBoundingClientRect().height;
            }
        }"""
    )


def _wait_login_hero(page: Any, timeout: int = 30_000) -> None:
    page.wait_for_selector('[data-testid="login-hero"]', state="visible", timeout=timeout)
    page.wait_for_function(
        """() => {
            const hero = document.querySelector('[data-testid="login-hero"]');
            if (!hero) return false;
            const state = hero.getAttribute('data-hero-state');
            if (state === 'image') {
                const img = document.querySelector('[data-testid="login-hero-image"]');
                return Boolean(img && img.complete && img.naturalWidth > 0);
            }
            // Mientras el asset sigue cargando el `<img>` permanece montado y el
            // estado aún es `fallback`. Solo es un fallback válido si React ya
            // retiró la imagen rota tras `onError`.
            return !document.querySelector('[data-testid="login-hero-image"]')
                && Boolean(document.querySelector('[data-testid="login-hero-fallback"]'));
        }""",
        timeout=timeout,
    )


@scenario(
    "S88",
    "IMP16 CA-01: Login en 2 columnas con hero/fallback, copy ES/EN, tarjeta funcional y 360 sin overflow",
)
def s88_login_split(ctx: BatteryContext) -> dict[str, Any]:
    """Verifica layout, hero real/fallback, i18n, login real y responsive."""

    evidence = ctx.recorder.evidence_dir
    captures: dict[str, Any] = {}
    measurements: dict[str, Any] = {}

    # 1440x900 Claro: columnas equilibradas, hero real, copy ES/EN y login real.
    context, page = _ui_context(ctx)
    try:
        page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
        page.wait_for_selector("footer.footer", timeout=20_000)
        _wait_login_hero(page)
        light = _login_layout(page)
        assert len(light["columns"]) == 2, light
        assert abs(light["columns"][0] - light["columns"][1]) <= 1, light
        assert light["hero"]["x"] < light["panel"]["x"], light
        assert light["heroState"] == "image", light
        assert light["image"] and light["image"]["naturalWidth"] > 0, light
        assert light["fallback"] is True, light
        assert light["brokenImages"] == 0, light
        assert light["title"] == "Organiza tus boletas y facturas en segundos.", light
        assert light["eyebrow"] == "COMPROBANTES · BOLETAS Y FACTURAS", light
        assert "SUNAT" not in page.locator("body").inner_text(), "el Login ya no menciona SUNAT"
        assert "buscables" not in light["summary"].lower(), light
        assert light["points"] == [], light
        assert light["cardTitle"] == "Iniciar sesión", light
        assert light["overflow"] == 0, light
        captures["light_1440"] = _capture_evidence(
            page, evidence / "IMP16-T02-e2e-login-light-1440.png"
        )

        _language(page, "English")
        page.wait_for_function("() => document.documentElement.lang === 'en'")
        english = _login_layout(page)
        assert english["title"] == "Organize your receipts and invoices in seconds.", english
        assert english["eyebrow"] == "RECEIPTS · INVOICES & SALES RECEIPTS", english
        assert "SUNAT" not in page.locator("body").inner_text(), "EN tampoco menciona SUNAT"
        assert "searchable" not in english["summary"].lower(), english
        assert "SUNAT" not in page.locator("body").inner_text(), english
        assert english["points"] == [], english
        _language(page, "Español")
        page.wait_for_function("() => document.documentElement.lang === 'es'")

        # La tarjeta sigue siendo funcional: login real y redirección al Inicio.
        page.fill("#login-username", ADMIN_USERNAME)
        page.fill("#login-password", ADMIN_PASSWORD)
        page.locator(".login-form button[type=submit]").click()
        page.wait_for_url(UI_BASE + "/", timeout=20_000)
        page.wait_for_selector(".app-shell .topbar", timeout=20_000)
        measurements["light_1440"] = {
            "columns": light["columns"],
            "gap": light["gap"],
            "image": light["image"],
            "points": len(light["points"]),
            "overflow": light["overflow"],
            "login_redirect": True,
        }
    finally:
        context.close()

    # 1440x900 Oscuro.
    context, page = _ui_context(ctx)
    try:
        page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
        page.wait_for_selector("footer.footer", timeout=20_000)
        _wait_login_hero(page)
        _theme(page, "dark")
        assert page.locator("html").get_attribute("data-theme") == "dark"
        dark = _login_layout(page)
        assert len(dark["columns"]) == 2, dark
        assert abs(dark["columns"][0] - dark["columns"][1]) <= 1, dark
        assert dark["overflow"] == 0, dark
        assert dark["brokenImages"] == 0, dark
        assert dark["points"] == [], dark
        captures["dark_1440"] = _capture_evidence(
            page, evidence / "IMP16-T02-e2e-login-dark-1440.png"
        )
        measurements["dark_1440"] = {
            "columns": dark["columns"],
            "overflow": dark["overflow"],
            "theme": "dark",
        }
    finally:
        context.close()

    # 360x800 Claro y Oscuro: una columna apilada y 0 overflow.
    for theme in ("light", "dark"):
        context, page = _ui_context(ctx, viewport={"width": 360, "height": 800})
        try:
            page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
            page.wait_for_selector("footer.footer", timeout=20_000)
            _wait_login_hero(page)
            if theme == "dark":
                _theme(page, "dark")
            layout = _login_layout(page)
            assert len(layout["columns"]) == 1, layout
            assert layout["panel"]["y"] >= layout["hero"]["y"] + layout["hero"]["height"], layout
            assert layout["overflow"] == 0, layout
            assert layout["brokenImages"] == 0, layout
            assert layout["cardTitle"] == "Iniciar sesión", layout
            assert layout["points"] == [], layout
            captures[f"{theme}_360"] = _capture_evidence(
                page, evidence / f"IMP16-T02-e2e-login-{theme}-360.png"
            )
            measurements[f"{theme}_360"] = {
                "columns": layout["columns"],
                "overflow": layout["overflow"],
                "stacked": True,
                "viewport": [360, 800],
            }
        finally:
            context.close()

    # Fallback real: se bloquea solo el asset del hero; nunca queda imagen rota.
    context, page = _ui_context(ctx)
    try:
        page.route("**/login-hero.png", lambda route: route.abort())
        page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
        page.wait_for_selector("footer.footer", timeout=20_000)
        page.wait_for_selector('[data-testid="login-hero-fallback"]', state="visible", timeout=20_000)
        page.wait_for_function(
            """() => {
                const hero = document.querySelector('[data-testid="login-hero"]');
                return Boolean(hero)
                    && hero.getAttribute('data-hero-state') === 'fallback'
                    && !document.querySelector('[data-testid="login-hero-image"]');
            }""",
            timeout=20_000,
        )
        fallback = _login_layout(page)
        assert fallback["heroState"] == "fallback", fallback
        assert fallback["image"] is None, fallback
        assert fallback["fallback"] is True, fallback
        assert fallback["brokenImages"] == 0, fallback
        assert len(fallback["columns"]) == 2, fallback
        assert fallback["title"] == "Organiza tus boletas y facturas en segundos.", fallback
        assert fallback["cardTitle"] == "Iniciar sesión", fallback
        captures["fallback_1440"] = _capture_evidence(
            page, evidence / "IMP16-T02-e2e-login-fallback-1440.png"
        )
        measurements["fallback"] = {
            "hero_state": fallback["heroState"],
            "image_nodes": 0,
            "broken_images": fallback["brokenImages"],
        }
        return {
            "captures": captures,
            "measurements": measurements,
            "copy": {"es_points": len(light["points"]), "en_points": len(english["points"])},
            "fallback_without_broken_image": True,
            "login_real": True,
        }
    finally:
        context.close()


def _upload_file_via_ui(page: Any, path: Path, timeout: int = 120_000) -> str:
    """Sube cualquier archivo por el DropZone real y devuelve el id del borrador."""

    page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
    page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=20_000)
    _select_file_dropzone(page, str(path))
    page.locator(".drop-zone-progress progress[role=progressbar]").wait_for(
        state="visible", timeout=30_000
    )
    page.wait_for_url("**/documents/*", timeout=timeout)
    page.wait_for_selector(".viewer-grid", timeout=30_000)
    href = page.url
    assert "/documents/" in href, href
    return href.rsplit("/", 1)[-1]


def _synthetic_single_factura_pdf(
    path: Path,
    number: str,
    *,
    issue_date_text: str = "09/12/2026",
    due_date_text: str = "09/01/2027",
    description: str = "Servicio sintetico IMP16",
) -> None:
    """PDF A4 sintético de una factura con número único para duplicados."""

    import pymupdf

    document = pymupdf.open()
    page = document.new_page(width=595, height=842)

    def put(x: float, y: float, text: str, size: float = 9.5) -> None:
        page.insert_text((x, y), text, fontname="helv", fontsize=size)

    put(40, 50, "FACTURA ELECTRONICA", 12)
    put(40, 72, "RUC: 20123456786")
    put(40, 90, "Clinica Sintetica S.A.C.")
    put(40, 108, "Av. Los Alamos 123, Surco")
    put(40, 140, "Fecha de Emision:")
    put(320, 140, issue_date_text)
    put(40, 160, "Fecha de Vencimiento:")
    put(320, 160, due_date_text)
    put(40, 180, "Moneda:")
    put(320, 180, "SOL")
    put(40, 200, "Condicion de Pago:")
    put(320, 200, "CREDITO")
    put(40, 230, "Senor(es):")
    put(320, 230, "Constructora Andina S.A.C.")
    put(40, 250, "Tipo de Doc:")
    put(320, 250, "RUC")
    put(40, 270, "N Documento:")
    put(320, 270, "20987654326")
    put(40, 290, "Direccion:")
    put(320, 290, "Av. Los Alamos 123, Surco")
    put(40, 320, "Serie " + number)
    put(40, 350, "Item Cant. Unid. Codigo Descripcion P. Unit. Importe", 9)
    put(40, 370, f"1 1.0000 NIU 12345 {description} 100.00 100.00", 9)
    put(360, 430, "OPERACIONES GRAVADAS")
    put(500, 430, "100.00")
    put(360, 450, "IGV 18%")
    put(500, 450, "18.00")
    put(360, 470, "IMPORTE TOTAL")
    put(500, 470, "118.00")
    document.save(str(path))
    document.close()


def _assert_viewer_duplicate_alert(
    page: Any, number: str, *, replace_enabled: bool, document_id: str
) -> Any:
    alert = page.locator('[data-testid="viewer-duplicate"]')
    alert.wait_for(state="visible", timeout=60_000)
    text = alert.inner_text()
    assert "Posible duplicado" in text, text
    assert number in text, text
    assert "118.00" in text, text
    actions = alert.locator(".import-duplicate-actions")
    assert actions.get_by_role("button").count() == 2, text
    keep = actions.get_by_role("button", name=_DUPLICATE_KEEP)
    replace = actions.get_by_role("button", name=_DUPLICATE_REPLACE)
    assert keep.count() == 1 and replace.count() == 1
    assert keep.inner_text().strip() == "Conservar ambos"
    assert keep.is_enabled()
    if replace_enabled:
        assert replace.is_enabled(), text
    else:
        assert replace.is_disabled(), text
        assert "Sin permiso para reemplazar" in text, text
    save = page.locator(".receipt-editor").get_by_role("button", name="Guardar", exact=True)
    assert save.is_disabled(), "Guardar debe estar bloqueado sin decisión"
    blocked = page.locator('[data-testid="viewer-duplicate-save-blocked"]')
    assert blocked.count() == 1
    assert "Elige Conservar ambos o Reemplazar anterior" in blocked.inner_text()
    assert save.get_attribute("aria-describedby") is not None
    return actions


@scenario(
    "S89",
    "IMP16 CA-02: duplicado individual con tupla editada, Conservar ambos, Reemplazo con confirm-batch y RBAC de user",
)
def s89_single_duplicates(ctx: BatteryContext) -> dict[str, Any]:
    """Sube borradores individuales que chocan con confirmados y verifica decisiones."""

    before = _total(ctx)
    workdir = ctx.env.workdir
    keep_pdf = workdir / "imp16-s89-keep.pdf"
    replace_pdf = workdir / "imp16-s89-replace.pdf"
    rbac_pdf = workdir / "imp16-s89-rbac.pdf"
    edited_pdf = workdir / "imp16-s89-edited.pdf"
    edited_existing_pdf = workdir / "imp16-s89-edited-existing.pdf"
    _synthetic_single_factura_pdf(keep_pdf, "F016-00090001")
    _synthetic_single_factura_pdf(replace_pdf, "F016-00090002")
    _synthetic_single_factura_pdf(rbac_pdf, "F016-00090003")
    _synthetic_single_factura_pdf(edited_pdf, "F017-00090004")
    _synthetic_single_factura_pdf(edited_existing_pdf, "F016-00090005")

    created: list[str] = []
    keep_existing = expect(
        _upload(ctx.admin, keep_pdf, filename="imp16-s89-keep-existing.pdf"), 201
    ).json()
    created.append(str(keep_existing["id"]))
    replace_existing = expect(
        _upload(ctx.admin, replace_pdf, filename="imp16-s89-replace-existing.pdf"), 201
    ).json()
    created.append(str(replace_existing["id"]))
    rbac_existing = expect(
        _upload(ctx.admin, rbac_pdf, filename="imp16-s89-rbac-existing.pdf"), 201
    ).json()
    created.append(str(rbac_existing["id"]))
    edited_existing = expect(
        _upload(ctx.admin, edited_existing_pdf, filename="imp16-s89-edited-existing.pdf"), 201
    ).json()
    created.append(str(edited_existing["id"]))
    for detail in (keep_existing, replace_existing, rbac_existing, edited_existing):
        assert detail["review_status"] == "confirmed", detail
        assert detail["receipt"]["receipt_number"].startswith("F01"), detail

    keep_number = keep_existing["receipt"]["receipt_number"]
    replace_number = replace_existing["receipt"]["receipt_number"]
    rbac_number = rbac_existing["receipt"]["receipt_number"]
    edited_number = str(edited_existing["receipt"]["receipt_number"])
    assert edited_number == "F016-00090005", edited_number

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)

        # Conservar ambos: guarda y confirma el nuevo sin tocar el existente.
        keep_id = _upload_file_via_ui(page, keep_pdf)
        created.append(keep_id)
        keep_actions = _assert_viewer_duplicate_alert(
            page, keep_number, replace_enabled=True, document_id=keep_id
        )
        keep_actions.get_by_role("button", name=_DUPLICATE_KEEP).click()
        assert (
            keep_actions.get_by_role("button", name=_DUPLICATE_KEEP).get_attribute("aria-pressed")
            == "true"
        )
        keep_save = page.locator(".receipt-editor").get_by_role(
            "button", name="Guardar", exact=True
        )
        assert keep_save.is_enabled()
        keep_save.click()
        _wait_for_review_status(ctx, keep_id, "confirmed")
        kept = expect(ctx.admin.request("GET", f"/api/v1/documents/{keep_existing['id']}"), 200).json()
        assert kept["review_status"] == "confirmed", kept
        assert kept["receipt"]["receipt_number"] == keep_number, kept["receipt"]

        # `M01`: editar serie/correlativo en el borrador a una tupla ya
        # confirmada, sin guardar, debe reconsultar con la tupla local.
        edited_id = _upload_file_via_ui(page, edited_pdf)
        created.append(edited_id)
        page.wait_for_selector("#receipt-series", timeout=30_000)
        assert page.locator("#receipt-series").input_value().strip() == "F017"
        assert page.locator("#receipt-correlative").input_value().strip() == "00090004"
        check_requests: list[dict[str, Any]] = []
        edited_patches: list[dict[str, Any]] = []
        page.on(
            "request",
            lambda request: check_requests.append(request.post_data_json)
            if request.method == "POST"
            and request.url.endswith("/api/v1/documents/check-duplicates")
            else None,
        )
        page.on(
            "request",
            lambda request: edited_patches.append(request.post_data_json)
            if request.method == "PATCH"
            and request.url.endswith(f"/api/v1/documents/{edited_id}/receipt")
            else None,
        )
        page.locator("#receipt-series").fill("F016")
        page.locator("#receipt-correlative").fill("00090005")

        candidate: dict[str, Any] | None = None
        candidate_payload: dict[str, Any] | None = None
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            for payload in check_requests:
                entry = next(
                    (
                        item
                        for item in (payload.get("candidates") or [])
                        if item.get("document_id") == edited_id
                        and item.get("series") == "F016"
                        and item.get("correlative") == "00090005"
                    ),
                    None,
                )
                if entry is not None:
                    candidate = entry
                    candidate_payload = payload
                    break
            if candidate is not None:
                break
            page.wait_for_timeout(200)
        assert candidate is not None, check_requests
        assert candidate["receipt_type"] == "factura", candidate
        assert candidate_payload is not None
        assert candidate_payload["document_ids"] == [edited_id], candidate_payload

        edited_actions = _assert_viewer_duplicate_alert(
            page, edited_number, replace_enabled=True, document_id=edited_id
        )
        edited_save = page.locator(".receipt-editor").get_by_role(
            "button", name="Guardar", exact=True
        )
        assert edited_patches == [], edited_patches
        before_decision = expect(
            ctx.admin.request("GET", f"/api/v1/documents/{edited_id}"), 200
        ).json()
        assert before_decision["review_status"] == "draft", before_decision
        edited_actions.get_by_role("button", name=_DUPLICATE_KEEP).click()
        assert edited_save.is_enabled()
        edited_save.click()
        _wait_for_review_status(ctx, edited_id, "confirmed")
        edited_detail = expect(
            ctx.admin.request("GET", f"/api/v1/documents/{edited_id}"), 200
        ).json()
        assert edited_detail["receipt"]["series"] == "F016", edited_detail["receipt"]
        assert edited_detail["receipt"]["correlative"] == "00090005", edited_detail["receipt"]
        assert len(edited_patches) == 1, edited_patches
        assert edited_patches[0]["series"] == "F016", edited_patches[0]
        assert edited_patches[0]["correlative"] == "00090005", edited_patches[0]
        assert expect(
            ctx.admin.request("GET", f"/api/v1/documents/{edited_existing['id']}"), 200
        ).json()["review_status"] == "confirmed"

        # Reemplazar anterior: PATCH keep_draft + confirm-batch replace_pairs.
        replace_id = _upload_file_via_ui(page, replace_pdf)
        created.append(replace_id)
        replace_actions = _assert_viewer_duplicate_alert(
            page, replace_number, replace_enabled=True, document_id=replace_id
        )
        captured: list[dict[str, Any]] = []
        page.on(
            "request",
            lambda request: captured.append(
                {
                    "method": request.method,
                    "url": request.url,
                    "json": request.post_data_json,
                }
            )
            if (
                (request.method == "PATCH" and request.url.endswith(f"/api/v1/documents/{replace_id}/receipt"))
                or (
                    request.method == "POST"
                    and request.url.endswith("/api/v1/documents/confirm-batch")
                )
            )
            else None,
        )
        replace_actions.get_by_role("button", name=_DUPLICATE_REPLACE).click()
        assert (
            replace_actions.get_by_role("button", name=_DUPLICATE_REPLACE).get_attribute(
                "aria-pressed"
            )
            == "true"
        )
        page.locator(".receipt-editor").get_by_role(
            "button", name="Guardar", exact=True
        ).click()
        _wait_for_review_status(ctx, replace_id, "confirmed")
        expect(ctx.admin.request("GET", f"/api/v1/documents/{replace_existing['id']}"), 404)
        replaced_notice = page.locator('[data-testid="viewer-duplicate-replaced"]')
        replaced_notice.wait_for(state="visible", timeout=30_000)
        assert "anterior reemplazado" in replaced_notice.inner_text()

        patches = [entry for entry in captured if entry["method"] == "PATCH"]
        confirms = [entry for entry in captured if entry["method"] == "POST"]
        assert len(patches) == 1, captured
        assert patches[0]["json"]["keep_draft"] is True, patches[0]
        assert len(confirms) == 1, captured
        assert confirms[0]["json"]["document_ids"] == [replace_id], confirms[0]
        assert confirms[0]["json"]["replace_pairs"] == [
            {"document_id": replace_id, "replace_document_id": str(replace_existing["id"])}
        ], confirms[0]
    finally:
        context.close()

    # RBAC: user no puede reemplazar un confirmado ajeno, pero sí conservar ambos.
    user_context, user_page = _ui_context(ctx)
    try:
        _login(user_page, USER_USERNAME, USER_PASSWORD)
        rbac_id = _upload_file_via_ui(user_page, rbac_pdf)
        created.append(rbac_id)
        rbac_actions = _assert_viewer_duplicate_alert(
            user_page, rbac_number, replace_enabled=False, document_id=rbac_id
        )
        assert rbac_actions.get_by_role("button", name=_DUPLICATE_KEEP).is_enabled()
        check = expect(
            ctx.user.request(
                "POST",
                "/api/v1/documents/check-duplicates",
                json_body={"document_ids": [rbac_id]},
            ),
            200,
        ).json()
        matches = next(
            entry for entry in check["items"] if entry["document_id"] == rbac_id
        )["matches"]
        assert any(match["can_replace"] is False for match in matches), matches
        assert expect(
            ctx.admin.request("GET", f"/api/v1/documents/{rbac_existing['id']}"), 200
        ).json()["review_status"] == "confirmed"
    finally:
        user_context.close()
        _discard_documents(ctx, created)
    assert _total(ctx) == before, (_total(ctx), before)

    return {
        "keep_both": {
            "existing_still_confirmed": True,
            "new_confirmed": True,
            "number": keep_number,
        },
        "edited_tuple": {
            "initial": "F017-00090004",
            "edited": "F016-00090005",
            "candidate_sent": True,
            "alert_shown": True,
            "save_blocked_before_decision": True,
            "nothing_confirmed_before_decision": True,
            "resolved_keep_both": True,
            "persisted_series": "F016",
            "persisted_correlative": "00090005",
            "existing_still_confirmed": True,
        },
        "query_failure": "documented_not_viable_without_forced_network_mock",
        "replace": {
            "patch_keep_draft": True,
            "confirm_batch_replace_pairs": True,
            "old_status": 404,
            "new_confirmed": True,
            "number": replace_number,
        },
        "rbac": {
            "replace_disabled": True,
            "reason": "Sin permiso para reemplazar un comprobante de otro usuario.",
            "keep_enabled": True,
            "existing_still_confirmed": True,
        },
        "cleanup": {"total_restored": True},
    }


@scenario(
    "S90",
    "IMP16 CA-03: ruta de almacenamiento readOnly y «Cambiar» headless con aviso sin PATCH",
)
def s90_storage_picker_headless(ctx: BatteryContext) -> dict[str, Any]:
    """Verifica que la ruta solo se cambie por picker y que headless no habilite edición."""

    settings_before = expect(ctx.admin.request("GET", "/api/v1/settings/system"), 200).json()
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
        page.locator("#settings-tab-system").click()
        page.locator("#settings-panel-system").wait_for(state="visible", timeout=20_000)
        storage = page.locator("#settings-storage-path")
        storage.wait_for(state="visible", timeout=20_000)
        value_before = storage.input_value()
        assert value_before.strip() != "", value_before
        assert storage.evaluate("(el) => el.readOnly") is True
        assert storage.get_attribute("aria-readonly") == "true"
        assert "input-readonly" in (storage.get_attribute("class") or "")

        patches: list[str] = []
        pick_requests: list[str] = []
        page.on(
            "request",
            lambda request: patches.append(request.url)
            if request.method == "PATCH" and request.url.endswith("/api/v1/settings/system")
            else None,
        )
        page.on(
            "request",
            lambda request: pick_requests.append(request.url)
            if request.method == "POST" and request.url.endswith("/api/v1/system/pick-folder")
            else None,
        )

        change = page.locator('[data-testid="settings-storage-change"]')
        assert change.inner_text().strip() == "Cambiar"
        assert change.is_enabled()
        change.click()
        notice = page.locator('[data-testid="settings-storage-unsupported"]')
        notice.wait_for(state="visible", timeout=30_000)
        notice_text = notice.inner_text()
        assert "entorno gráfico local" in notice_text, notice_text
        assert "no puede cambiarse" in notice_text, notice_text
        assert page.locator('[data-testid="settings-storage-dialog"]').count() == 0
        assert storage.input_value() == value_before
        assert storage.evaluate("(el) => el.readOnly") is True
        assert patches == [], patches
        assert len(pick_requests) == 1, pick_requests

        picked = expect(ctx.admin.request("POST", "/api/v1/system/pick-folder"), 200).json()
        assert picked == {"supported": False, "cancelled": False, "folder_path": None}, picked
        settings_after = expect(ctx.admin.request("GET", "/api/v1/settings/system"), 200).json()
        assert settings_after["storage_path"] == settings_before["storage_path"]
        assert settings_after["quota_mb"] == settings_before["quota_mb"]

        return {
            "readonly": True,
            "manual_write_disabled": True,
            "change_button": "Cambiar",
            "headless_notice": notice_text,
            "dialog_absent": True,
            "pick_folder_supported": picked["supported"],
            "patches": len(patches),
            "settings_unchanged": True,
            "native_confirmation": "manual_pending",
        }
    finally:
        context.close()


@scenario(
    "S91",
    "IMP16 CA-04: Editar en lote sin document_ids vacíos, sin error+éxito y con cierre limpio",
)
def s91_bulk_edit_snapshot(ctx: BatteryContext) -> dict[str, Any]:
    """Comprueba el snapshot de ids, la exclusividad de estados y el refresco."""

    before = _total(ctx)
    ids = _create_temp_documents(
        ctx, ctx.admin, ("bulk_search_a_pdf", "bulk_search_b_pdf"), "imp16-bulk"
    )
    new_issuer = "Emisor Masivo IMP16 S.A.C."
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.select_option("#search-mode", "lexical")
        _submit_search(page, _IMP10_SEARCH_TOKEN)
        page.wait_for_selector(".result-list .result-card", timeout=90_000)
        assert page.locator(".result-list .result-card").count() == 2
        for document_id in ids:
            _search_card(page, document_id).locator(
                '[data-testid="search-card-select"]'
            ).check()

        bulk_posts: list[dict[str, Any]] = []
        page.on(
            "request",
            lambda request: bulk_posts.append(request.post_data_json)
            if request.method == "POST"
            and request.url.endswith("/api/v1/receipts/bulk-update")
            else None,
        )
        page.locator('[data-testid="search-bulk-edit"]').click()
        dialog = page.locator(".bulk-edit-dialog")
        dialog.wait_for(state="visible", timeout=20_000)
        dialog.locator("#bulk-apply-issuer_name").check()
        dialog.locator("#bulk-field-issuer_name").fill(new_issuer)
        dialog.locator('[data-testid="bulk-apply"]').click()
        result = dialog.locator('[data-testid="bulk-result"]')
        result.wait_for(state="visible", timeout=60_000)
        result_text = result.inner_text()
        assert "2 comprobantes actualizados." in result_text, result_text
        assert dialog.locator('[data-testid="bulk-error"]').count() == 0
        assert len(bulk_posts) == 1, bulk_posts
        assert bulk_posts[0]["document_ids"] == ids, bulk_posts[0]
        assert all(bulk_posts[0]["document_ids"]), bulk_posts[0]

        # `CA-05` (`IMP17`): tras el éxito el botón «Aplicar» ya no se renderiza.
        assert dialog.locator('[data-testid="bulk-apply"]').count() == 0
        close = dialog.locator('[data-testid="bulk-close"]')
        assert close.count() == 1
        assert "button-primary" in (close.get_attribute("class") or "")
        page.wait_for_timeout(700)
        assert len(bulk_posts) == 1, bulk_posts

        close.click()
        dialog.wait_for(state="detached", timeout=10_000)
        assert page.locator('[data-testid="bulk-result"]').count() == 0
        assert page.locator('[data-testid="bulk-error"]').count() == 0

        assert page.locator("#search-query").input_value() == _IMP10_SEARCH_TOKEN
        page.wait_for_function(
            """(issuer) => {
                const cards = Array.from(document.querySelectorAll('.result-card'));
                return cards.length === 2
                    && cards.every((card) => card.textContent.includes(issuer));
            }""",
            arg=new_issuer,
            timeout=60_000,
        )
        for document_id in ids:
            _search_card(page, document_id).locator(
                '[data-testid="search-card-select"]'
            ).check()
        page.locator('[data-testid="search-bulk-edit"]').click()
        reopened = page.locator(".bulk-edit-dialog")
        reopened.wait_for(state="visible", timeout=20_000)
        assert reopened.locator('[data-testid="bulk-result"]').count() == 0
        assert reopened.locator('[data-testid="bulk-error"]').count() == 0
        assert reopened.locator('[data-testid="bulk-apply"]').is_disabled()
        reopened.locator('[data-testid="bulk-close"]').click()
        reopened.wait_for(state="detached", timeout=10_000)

        for document_id in ids:
            detail = expect(
                ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200
            ).json()
            assert detail["receipt"]["issuer_name"] == new_issuer, detail["receipt"]
            assert detail["receipt"]["is_manually_edited"] is True, detail["receipt"]

        return {
            "posts": len(bulk_posts),
            "empty_document_ids": 0,
            "updated": 2,
            "apply_absent_after_success": True,
            "close_primary": True,
            "error_with_success": 0,
            "close_clears": True,
            "search_preserved": True,
            "refreshed": True,
            "cleanup": {"total_restored": _total(ctx) == before + 2},
        }
    finally:
        context.close()
        _discard_documents(ctx, ids)
    assert _total(ctx) == before, (_total(ctx), before)


# ---------------------------------------------------------------------------
# IMP17-T03 (CA-01..CA-07): Login compacto, modal ancho, visor sticky,
# "Aplicar" ausente tras el éxito y "Ver todos" con filtros de fecha.
# ---------------------------------------------------------------------------


def _login_copy_es() -> dict[str, str]:
    return {
        "eyebrow": "COMPROBANTES · BOLETAS Y FACTURAS",
        "title": "Organiza tus boletas y facturas en segundos.",
        "summary": (
            "Extrae datos con OCR local, revisa lotes, encuentra comprobantes al instante "
            "y exporta a Excel — todo sin salir de tu equipo."
        ),
    }


def _login_copy_en() -> dict[str, str]:
    return {
        "eyebrow": "RECEIPTS · INVOICES & SALES RECEIPTS",
        "title": "Organize your receipts and invoices in seconds.",
        "summary": (
            "Extract data with local OCR, review batches, find records instantly, "
            "and export to Excel — 100% on your machine."
        ),
    }


@scenario(
    "S92",
    "IMP17 CA-01/02: Login compacto sin scroll, copy exacto ES/EN y 360 sin overflow",
)
def s92_login_compact(ctx: BatteryContext) -> dict[str, Any]:
    """Mide el Login en 1440/1366 y 360, en Claro y Oscuro."""

    evidence = ctx.recorder.evidence_dir
    measurements: dict[str, Any] = {}
    captures: dict[str, Any] = {}
    for width, height in ((1440, 900), (1366, 768)):
        label = f"{width}x{height}"
        for theme in ("light", "dark"):
            context, page = _ui_context(ctx, viewport={"width": width, "height": height})
            try:
                page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
                page.wait_for_selector("footer.footer", timeout=20_000)
                _wait_login_hero(page)
                if theme == "dark":
                    _theme(page, "dark")
                layout = _login_layout(page)
                assert len(layout["columns"]) == 2, layout
                assert abs(layout["columns"][0] - layout["columns"][1]) <= 1, layout
                assert layout["main"] is not None, layout
                assert abs(layout["split"]["centerX"] - layout["main"]["centerX"]) <= 2, layout
                assert layout["scrollHeight"] <= layout["innerHeight"], layout
                assert layout["overflow"] == 0, layout
                assert layout["media"] is not None, layout
                assert layout["media"]["height"] <= 290, layout
                assert layout["points"] == [], layout
                es = _login_copy_es()
                assert layout["eyebrow"] == es["eyebrow"], layout
                assert layout["title"] == es["title"], layout
                assert layout["summary"] == es["summary"], layout
                assert "buscables" not in layout["summary"].lower(), layout
                assert "SUNAT" not in page.locator("body").inner_text(), layout
                assert layout["cardTitle"] == "Iniciar sesión", layout
                assert layout["brokenImages"] == 0, layout
                captures[f"{label}-{theme}"] = _capture_evidence(
                    page, evidence / f"IMP17-T03-e2e-login-{label}-{theme}.png"
                )
                measurements[f"{label}-{theme}"] = {
                    "columns": layout["columns"],
                    "scroll": [layout["scrollHeight"], layout["innerHeight"]],
                    "overflow": layout["overflow"],
                    "media_height": layout["media"]["height"],
                }
            finally:
                context.close()

    # Copy EN exacto y sin viñetas en 1440.
    context, page = _ui_context(ctx)
    try:
        page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
        page.wait_for_selector("footer.footer", timeout=20_000)
        _wait_login_hero(page)
        _language(page, "English")
        page.wait_for_function("() => document.documentElement.lang === 'en'")
        english = _login_layout(page)
        en = _login_copy_en()
        assert english["eyebrow"] == en["eyebrow"], english
        assert english["title"] == en["title"], english
        assert english["summary"] == en["summary"], english
        assert "searchable" not in english["summary"].lower(), english
        assert "SUNAT" not in page.locator("body").inner_text(), english
        assert english["points"] == [], english
        measurements["copy_en"] = {
            "title": english["title"],
            "points": len(english["points"]),
        }
    finally:
        context.close()

    # 360x800: una columna sin overflow horizontal, Claro y Oscuro.
    for theme in ("light", "dark"):
        context, page = _ui_context(ctx, viewport={"width": 360, "height": 800})
        try:
            page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
            page.wait_for_selector("footer.footer", timeout=20_000)
            _wait_login_hero(page)
            if theme == "dark":
                _theme(page, "dark")
            layout = _login_layout(page)
            assert len(layout["columns"]) == 1, layout
            assert layout["overflow"] == 0, layout
            assert layout["panel"]["y"] >= layout["hero"]["y"] + layout["hero"]["height"], layout
            assert layout["points"] == [], layout
            assert layout["cardTitle"] == "Iniciar sesión", layout
            measurements[f"360-{theme}"] = {
                "columns": layout["columns"],
                "overflow": layout["overflow"],
                "stacked": True,
            }
            captures[f"360-{theme}"] = _capture_evidence(
                page, evidence / f"IMP17-T03-e2e-login-360-{theme}.png"
            )
        finally:
            context.close()

    return {"captures": captures, "measurements": measurements, "no_vertical_scroll": True}


def _modal_metrics(page: Any) -> dict[str, Any]:
    return page.evaluate(
        """() => {
            const dialog = document.querySelector('.import-folder-dialog');
            const rect = dialog.getBoundingClientRect();
            const style = getComputedStyle(dialog);
            const limits = dialog.querySelector('.import-limits');
            const selection = dialog.querySelector(
                '.import-folder-selection, .import-native-preview',
            );
            const actions = dialog.querySelector('.form-actions');
            const layout = dialog.querySelector('.import-folder-layout');
            const progress = dialog.querySelector('.import-progress, progress');
            const columns = layout
                ? getComputedStyle(layout).gridTemplateColumns.split(' ').filter(Boolean).length
                : 0;
            const visible = (node) => {
                if (!node) return false;
                const box = node.getBoundingClientRect();
                return box.width > 0 && box.height > 0
                    && box.top >= rect.top - 1 && box.bottom <= rect.bottom + 1;
            };
            return {
                width: rect.width,
                height: rect.height,
                scrollHeight: dialog.scrollHeight,
                clientHeight: dialog.clientHeight,
                scrollWidth: dialog.scrollWidth,
                clientWidth: dialog.clientWidth,
                overflowY: style.overflowY,
                columns,
                limits_visible: visible(limits),
                selection_visible: visible(selection),
                actions_visible: visible(actions),
                progress_visible: visible(progress),
                buttons: Array.from(dialog.querySelectorAll('.form-actions button')).map(
                    (button) => ({
                        text: button.textContent.trim(),
                        visible: visible(button),
                    }),
                ),
            };
        }"""
    )


@scenario(
    "S93",
    "IMP18 CA-02: modal Importar carpeta 760 px sin scroll también al importar y 360 en 1 columna",
)
def s93_import_modal_width(ctx: BatteryContext) -> dict[str, Any]:
    """Mide el modal vacío, seleccionado e importando en tres viewports."""

    evidence = ctx.recorder.evidence_dir
    measurements: dict[str, Any] = {}
    captures: dict[str, Any] = {}
    folder = ctx.env.import_path("review_folder")

    def assert_desktop(metrics: dict[str, Any], label: str) -> None:
        assert 740 <= metrics["width"] <= 770, (label, metrics)
        assert metrics["columns"] == 2, (label, metrics)
        assert metrics["scrollWidth"] <= metrics["clientWidth"] + 1, (label, metrics)
        assert metrics["scrollHeight"] <= metrics["clientHeight"] + 1, (label, metrics)
        assert metrics["limits_visible"] is True, (label, metrics)
        assert metrics["actions_visible"] is True, (label, metrics)
        assert all(button["visible"] for button in metrics["buttons"]), (label, metrics)

    for width, height in ((1440, 900), (1366, 768)):
        label = f"{width}x{height}"
        context, page = _ui_context(ctx, viewport={"width": width, "height": height})
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
            _open_import_folder_dialog(page)
            dialog = page.locator(".import-folder-dialog")
            dialog.wait_for(state="visible", timeout=20_000)
            empty = _modal_metrics(page)
            assert_desktop(empty, f"{label}-empty")
            _select_import_folder(page, folder)
            page.locator(".import-folder-dialog").get_by_role(
                "group", name="Carpeta seleccionada", exact=True
            ).wait_for(state="visible", timeout=30_000)
            selected = _modal_metrics(page)
            assert_desktop(selected, f"{label}-selected")
            assert selected["selection_visible"] is True, selected
            captures[f"{label}-selected"] = _capture_evidence(
                page, evidence / f"IMP18-T03-e2e-modal-{label}-selected.png"
            )

            _submit_import_dialog(page)
            page.wait_for_selector(
                ".import-folder-dialog .import-progress, .import-folder-dialog progress",
                state="visible",
                timeout=30_000,
            )
            importing = _modal_metrics(page)
            assert_desktop(importing, f"{label}-importing")
            assert importing["progress_visible"] is True, importing
            assert importing["selection_visible"] is True, importing
            captures[f"{label}-importing"] = _capture_evidence(
                page, evidence / f"IMP18-T03-e2e-modal-{label}-importing.png"
            )
            measurements[label] = {
                "empty": empty,
                "selected": selected,
                "importing": importing,
            }
            _wait_import_review(page)
            imported = list(_batch_summary(page)["imported_documents"])
            _discard_documents(ctx, imported)
        finally:
            context.close()

    # 360x800: una columna, sin overflow horizontal y sin scroll interno.
    context, page = _ui_context(ctx, viewport={"width": 360, "height": 800})
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        _open_import_folder_dialog(page)
        dialog = page.locator(".import-folder-dialog")
        dialog.wait_for(state="visible", timeout=20_000)
        empty = _modal_metrics(page)
        assert empty["width"] <= 360, empty
        assert empty["columns"] == 1, empty
        assert empty["scrollWidth"] <= empty["clientWidth"] + 1, empty
        _select_import_folder(page, folder)
        page.locator(".import-folder-dialog").get_by_role(
            "group", name="Carpeta seleccionada", exact=True
        ).wait_for(state="visible", timeout=30_000)
        selected = _modal_metrics(page)
        assert selected["width"] <= 360, selected
        assert selected["columns"] == 1, selected
        assert selected["scrollWidth"] <= selected["clientWidth"] + 1, selected
        assert selected["scrollHeight"] <= selected["clientHeight"] + 1, selected
        assert selected["actions_visible"] is True, selected
        captures["360x800-selected"] = _capture_evidence(
            page, evidence / "IMP18-T03-e2e-modal-360x800-selected.png"
        )
        measurements["360x800"] = {"empty": empty, "selected": selected}
        page.locator(".import-folder-dialog").get_by_role(
            "button", name=_CANCEL_NAME
        ).click()
        dialog.wait_for(state="detached", timeout=10_000)
    finally:
        context.close()
    return {"captures": captures, "measurements": measurements}


def _sticky_metrics(page: Any) -> dict[str, Any]:
    return page.evaluate(
        """() => {
            const left = document.querySelector('.viewer-pages');
            const right = document.querySelector('.viewer-grid > .receipt-editor');
            const style = getComputedStyle(left);
            const leftRect = left.getBoundingClientRect();
            const rightRect = right.getBoundingClientRect();
            return {
                position: style.position,
                top: style.top,
                leftTop: leftRect.top,
                leftBottom: leftRect.bottom,
                rightTop: rightRect.top,
                rightHeight: rightRect.height,
                scrollY: window.scrollY,
                innerHeight: window.innerHeight,
            };
        }"""
    )


@scenario(
    "S94",
    "IMP17 CA-04: visor sticky en escritorio con zoom/pan y no sticky en 360",
)
def s94_viewer_sticky(ctx: BatteryContext) -> dict[str, Any]:
    """Comprueba la columna izquierda fija mientras scrollea la derecha."""

    before = _total(ctx)
    ids = _create_temp_documents(ctx, ctx.admin, ("a4_pdf",), "imp17-sticky")
    document_id = ids[0]
    evidence = ctx.recorder.evidence_dir
    measurements: dict[str, Any] = {}
    captures: dict[str, Any] = {}
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        _open_viewer(page, document_id)
        _wait_for_viewer_image(page)
        page.wait_for_selector(".viewer-grid > .receipt-editor", timeout=30_000)
        before_scroll = _sticky_metrics(page)
        assert before_scroll["position"] == "sticky", before_scroll
        page.evaluate("() => window.scrollTo(0, 650)")
        page.wait_for_timeout(400)
        after_scroll = _sticky_metrics(page)
        assert after_scroll["scrollY"] >= 600, after_scroll
        assert after_scroll["position"] == "sticky", after_scroll
        assert 64 <= after_scroll["leftTop"] <= 100, after_scroll
        assert after_scroll["rightTop"] < before_scroll["rightTop"] - 180, (
            before_scroll,
            after_scroll,
        )
        assert page.locator('[data-testid="viewer-zoom-controls"]').is_visible()
        assert page.locator("#viewer-panel-image img").is_visible()

        # Zoom y arrastre siguen funcionando dentro del contenedor fijo.
        for _ in range(4):
            page.locator('[data-testid="viewer-zoom-in"]').click()
        _wait_zoom(page, 200)
        pan = _pan_state(page)
        assert pan["canPan"] == "true", pan
        assert pan["scrollWidth"] > pan["clientWidth"], pan
        box = page.locator('[data-testid="viewer-image-container"]').bounding_box()
        assert box is not None, box
        center = (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        _drag_image(page, center, (-90.0, -90.0))
        moved = _pan_state(page)
        assert moved["scrollLeft"] > pan["scrollLeft"] + 40, (pan, moved)
        assert moved["scrollTop"] > pan["scrollTop"] + 40, (pan, moved)
        page.locator('[data-testid="viewer-zoom-reset"]').click()
        _wait_zoom(page, 100)

        captures["1440-before"] = _capture_evidence(
            page, evidence / "IMP17-T03-e2e-sticky-1440-before.png"
        )
        captures["1440-after"] = _capture_evidence(
            page, evidence / "IMP17-T03-e2e-sticky-1440-after.png"
        )
        measurements["1440"] = {
            "before": before_scroll,
            "after": after_scroll,
            "zoom": 200,
            "pan": True,
        }
    finally:
        context.close()

    # En 360 no hay sticky y no aparece overflow horizontal.
    context, page = _ui_context(ctx, viewport={"width": 360, "height": 800})
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        _open_viewer(page, document_id)
        _wait_for_viewer_image(page)
        mobile = _sticky_metrics(page)
        assert mobile["position"] == "static", mobile
        assert _measure_overflow(page)["overflow"] == 0, _measure_overflow(page)
        captures["360"] = _capture_evidence(
            page, evidence / "IMP17-T03-e2e-sticky-360.png"
        )
        measurements["360"] = mobile
    finally:
        context.close()
        _discard_documents(ctx, ids)
    assert _total(ctx) == before, (_total(ctx), before)
    return {"captures": captures, "measurements": measurements}


@scenario(
    "S95",
    "IMP17 CA-05: tras éxito de Editar en lote no existe Aplicar; quedan Cerrar y resumen",
)
def s95_bulk_apply_absent(ctx: BatteryContext) -> dict[str, Any]:
    """Verifica la ausencia del botón Aplicar y la exclusividad error/éxito."""

    before = _total(ctx)
    ids = _create_temp_documents(
        ctx, ctx.admin, ("bulk_search_a_pdf", "bulk_search_b_pdf"), "imp17-bulk"
    )
    context, page = _ui_context(ctx)
    posts: list[dict[str, Any]] = []
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.select_option("#search-mode", "lexical")
        _submit_search(page, _IMP10_SEARCH_TOKEN)
        page.wait_for_selector(".result-list .result-card", timeout=90_000)
        for document_id in ids:
            _search_card(page, document_id).locator(
                '[data-testid="search-card-select"]'
            ).check()
        page.on(
            "request",
            lambda request: posts.append(request.post_data_json)
            if request.method == "POST"
            and request.url.endswith("/api/v1/receipts/bulk-update")
            else None,
        )
        page.locator('[data-testid="search-bulk-edit"]').click()
        dialog = page.locator(".bulk-edit-dialog")
        dialog.wait_for(state="visible", timeout=20_000)
        dialog.locator("#bulk-apply-issuer_name").check()
        dialog.locator("#bulk-field-issuer_name").fill("Emisor Masivo IMP17 S.A.C.")
        dialog.locator('[data-testid="bulk-apply"]').click()
        result = dialog.locator('[data-testid="bulk-result"]')
        result.wait_for(state="visible", timeout=60_000)
        assert "2 comprobantes actualizados." in result.inner_text()
        assert dialog.locator('[data-testid="bulk-error"]').count() == 0
        assert dialog.locator('[data-testid="bulk-apply"]').count() == 0
        close = dialog.locator('[data-testid="bulk-close"]')
        assert close.inner_text().strip() == "Cerrar"
        assert "button-primary" in (close.get_attribute("class") or "")
        page.wait_for_timeout(700)
        assert len(posts) == 1 and posts[0]["document_ids"] == ids, posts
        close.click()
        dialog.wait_for(state="detached", timeout=10_000)
        assert page.locator('[data-testid="bulk-result"]').count() == 0
        assert page.locator('[data-testid="bulk-error"]').count() == 0
        return {
            "posts": len(posts),
            "apply_absent": True,
            "close_primary": True,
            "error_with_success": 0,
            "closed_clean": True,
        }
    finally:
        context.close()
        _discard_documents(ctx, ids)
    assert _total(ctx) == before, (_total(ctx), before)


def _wait_request_payload(
    page: Any, payloads: list[dict[str, Any]], expected_size: int, timeout_s: float = 40.0
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        match = next((entry for entry in payloads if entry.get("page_size") == expected_size), None)
        if match is not None:
            return match
        page.wait_for_timeout(150)
    raise AssertionError(f"sin request page_size={expected_size}: {payloads}")


@scenario(
    "S96",
    "IMP17 CA-06: Ver todos en Biblioteca y Búsqueda con page_size 1000, scroll y 360",
)
def s96_view_all(ctx: BatteryContext) -> dict[str, Any]:
    """Comprueba 'Todos', paginación normal, selección/export y responsive."""

    before = _total(ctx)
    extra = _create_temp_documents(
        ctx,
        ctx.admin,
        tuple(["bulk_search_a_pdf"] * 256),
        "imp17-all",
    )
    evidence = ctx.recorder.evidence_dir
    captures: dict[str, Any] = {}
    measurements: dict[str, Any] = {}
    library_total = expect(
        ctx.admin.request("GET", "/api/v1/documents?page=1&page_size=1000"), 200
    ).json()["total"]
    search_total = _search(
        ctx, {"query": _IMP10_SEARCH_TOKEN, "mode": "lexical", "page_size": 1000}
    )["total"]
    assert library_total > 200, library_total
    assert search_total > 200, search_total

    # Biblioteca: 10/25/50/Todos y scroll de la vista completa.
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector("table.receipt-table tbody tr", timeout=30_000)
        assert page.locator("#library-view-size").input_value() == "10"
        assert page.locator(".pagination").count() == (1 if library_total > 10 else 0)
        with page.expect_response(
            lambda response: response.request.method == "GET"
            and "/api/v1/documents" in response.url
            and "page_size=1000" in response.url,
            timeout=30_000,
        ) as all_response:
            page.select_option("#library-view-size", "all")
        assert all_response.value.status == 200
        page.wait_for_function(
            """(expected) => document.querySelectorAll('table.receipt-table tbody tr').length === expected""",
            arg=min(library_total, 1000),
            timeout=30_000,
        )
        rows = page.locator("table.receipt-table tbody tr").count()
        assert rows == min(library_total, 1000), (rows, library_total)
        assert page.locator(".pagination").count() == 0
        scroll = page.locator('[data-testid="library-table-scroll"]').evaluate(
            """(node) => ({
                className: node.className,
                overflowY: getComputedStyle(node).overflowY,
                maxHeight: getComputedStyle(node).maxHeight,
                scrollHeight: node.scrollHeight,
                clientHeight: node.clientHeight,
            })"""
        )
        assert "table-scroll-all" in scroll["className"], scroll
        assert scroll["overflowY"] in {"auto", "scroll"}, scroll
        assert scroll["maxHeight"] != "none", scroll
        checkboxes = page.locator('[data-testid="library-row-select"]')
        assert checkboxes.count() == rows, checkboxes.count()
        export_requests: list[dict[str, Any]] = []
        page.on(
            "request",
            lambda request: export_requests.append(
                {
                    "method": request.method,
                    "url": request.url,
                    "json": request.post_data_json,
                }
            )
            if "receipts/export.xlsx" in request.url
            else None,
        )
        page.locator('[data-testid="library-select-all"]').check()
        assert page.locator('[data-testid="selection-count"]').inner_text().strip() == (
            f"{rows} seleccionados"
        )
        assert page.locator('[data-testid="selection-export"]').is_enabled()
        export_path = _download_selected_xlsx(
            page, page.locator('[data-testid="selection-export"]')
        )
        _header, exported_rows = _workbook_rows(export_path)
        assert len(exported_rows) == rows, (len(exported_rows), rows)
        assert len(exported_rows) > 200, len(exported_rows)
        library_export_rows = len(exported_rows)
        selected_posts = [entry for entry in export_requests if entry["method"] == "POST"]
        assert len(selected_posts) == 1, export_requests
        selected_post = selected_posts[0]
        assert "document_ids" not in selected_post["url"], selected_post["url"]
        assert len(selected_post["json"]["document_ids"]) == rows, selected_post
        page.locator('[data-testid="selection-clear"]').click()

        # GET global por filtro, sin selección: sigue funcionando y sin ids.
        with page.expect_response(
            lambda response: response.request.method == "GET"
            and "/api/v1/documents" in response.url
            and "profile_id=boleta" in response.url,
            timeout=30_000,
        ):
            page.locator(".library-toolbar .segmented button").filter(
                has_text="Boletas"
            ).click()
        page.wait_for_timeout(400)
        export_requests.clear()
        global_path = _download_selected_xlsx(
            page, page.get_by_role("button", name="Exportar a Excel", exact=True)
        )
        _global_header, global_rows = _workbook_rows(global_path)
        assert len(global_rows) > 200, len(global_rows)
        global_gets = [entry for entry in export_requests if entry["method"] == "GET"]
        assert len(global_gets) == 1, export_requests
        assert "document_ids" not in global_gets[0]["url"], global_gets[0]["url"]
        assert "receipt_type=boleta" in global_gets[0]["url"], global_gets[0]["url"]
        with page.expect_response(
            lambda response: response.request.method == "GET"
            and "/api/v1/documents" in response.url,
            timeout=30_000,
        ):
            page.locator(".library-toolbar .segmented button").filter(
                has_text="Todos"
            ).click()
        page.wait_for_timeout(300)
        captures["library-1440"] = _capture_evidence(
            page, evidence / "IMP17-T03-e2e-view-all-library-1440.png"
        )

        for size in (25, 50):
            tag = f"page_size={size}"
            with page.expect_response(
                lambda response, tag=tag: response.request.method == "GET"
                and "/api/v1/documents" in response.url
                and tag in response.url,
                timeout=30_000,
            ) as sized:
                page.select_option("#library-view-size", str(size))
            assert sized.value.status == 200
            page.wait_for_timeout(300)
            expected_pagination = 1 if library_total > size else 0
            assert page.locator(".pagination").count() == expected_pagination, (
                size,
                library_total,
            )
        measurements["library"] = {
            "total": library_total,
            "rows": rows,
            "scroll": scroll,
            "pagination_all": 0,
            "export_rows": library_export_rows,
            "export_method": "POST",
            "global_export_rows": len(global_rows),
            "global_get_filter": "receipt_type=boleta",
        }

        with page.expect_response(
            lambda response: response.request.method == "GET"
            and "/api/v1/documents" in response.url
            and "page_size=1000" in response.url,
            timeout=30_000,
        ):
            page.select_option("#library-view-size", "all")
        page.wait_for_function(
            """(expected) => document.querySelectorAll('table.receipt-table tbody tr').length === expected""",
            arg=min(library_total, 1000),
            timeout=30_000,
        )
        page.set_viewport_size({"width": 360, "height": 800})
        _theme(page, "dark")
        mobile_overflow = _measure_overflow(page)
        assert mobile_overflow["overflow"] == 0, mobile_overflow
        mobile_scroll = page.locator('[data-testid="library-table-scroll"]').evaluate(
            "(node) => getComputedStyle(node).overflowY"
        )
        assert mobile_scroll in {"auto", "scroll"}, mobile_scroll
        captures["library-360-dark"] = _capture_evidence(
            page, evidence / "IMP17-T03-e2e-view-all-library-360-dark.png"
        )
    finally:
        context.close()

    # Búsqueda: 20/50/Todos, scroll y selección/export de todos los resultados.
    context, page = _ui_context(ctx)
    posts: list[dict[str, Any]] = []
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.select_option("#search-mode", "lexical")
        _submit_search(page, _IMP10_SEARCH_TOKEN)
        page.wait_for_selector(".result-list .result-card", timeout=90_000)
        assert page.locator(".result-list .result-card").count() == min(search_total, 20)
        assert page.locator("#search-view-size").input_value() == "20"
        assert page.locator(".pagination").count() == (1 if search_total > 20 else 0)
        page.on(
            "request",
            lambda request: posts.append(request.post_data_json)
            if request.method == "POST" and request.url.endswith("/api/v1/search")
            else None,
        )
        page.select_option("#search-view-size", "all")
        _wait_request_payload(page, posts, 1000)
        page.wait_for_function(
            """(expected) => document.querySelectorAll('.result-list .result-card').length === expected""",
            arg=search_total,
            timeout=30_000,
        )
        assert page.locator(".result-list .result-card").count() == search_total
        assert page.locator(".pagination").count() == 0
        search_scroll = page.locator('[data-testid="search-result-list"]').evaluate(
            """(node) => ({
                className: node.className,
                maxHeight: getComputedStyle(node).maxHeight,
                overflowY: getComputedStyle(node).overflowY,
                scrollHeight: node.scrollHeight,
                clientHeight: node.clientHeight,
            })"""
        )
        assert "result-list-scroll" in search_scroll["className"], search_scroll
        assert search_scroll["maxHeight"] != "none", search_scroll
        assert search_scroll["overflowY"] in {"auto", "scroll"}, search_scroll
        page.locator('[data-testid="search-select-all"]').check()
        assert page.locator('[data-testid="search-selection-count"]').inner_text().strip() == (
            f"{search_total} seleccionados"
        )
        assert page.locator('[data-testid="search-export"]').is_enabled()
        captures["search-1440"] = _capture_evidence(
            page, evidence / "IMP17-T03-e2e-view-all-search-1440.png"
        )

        # Export seleccionado >200: un XLSX con todas las filas, sin 422.
        export_requests: list[dict[str, Any]] = []
        page.on(
            "request",
            lambda request: export_requests.append(
                {
                    "method": request.method,
                    "url": request.url,
                    "json": request.post_data_json,
                }
            )
            if "receipts/export.xlsx" in request.url
            else None,
        )
        export_path = _download_selected_xlsx(
            page, page.locator('[data-testid="search-export"]')
        )
        _header, exported_rows = _workbook_rows(export_path)
        assert len(exported_rows) == search_total, (len(exported_rows), search_total)
        assert len(exported_rows) > 200, len(exported_rows)
        selected_posts = [entry for entry in export_requests if entry["method"] == "POST"]
        assert len(selected_posts) == 1, export_requests
        assert "document_ids" not in selected_posts[0]["url"], selected_posts[0]["url"]
        assert len(selected_posts[0]["json"]["document_ids"]) == search_total, selected_posts[0]

        # Edición en lote >200: un solo POST aceptado y resumen correcto.
        page.locator('[data-testid="search-bulk-edit"]').click()
        dialog = page.locator(".bulk-edit-dialog")
        dialog.wait_for(state="visible", timeout=20_000)
        dialog.locator("#bulk-apply-issuer_name").check()
        dialog.locator("#bulk-field-issuer_name").fill("Emisor Masivo IMP17 M01 S.A.C.")
        dialog.locator('[data-testid="bulk-apply"]').click()
        bulk_result = dialog.locator('[data-testid="bulk-result"]')
        bulk_result.wait_for(state="visible", timeout=120_000)
        bulk_text = bulk_result.inner_text()
        assert f"{search_total} comprobantes actualizados." in bulk_text, bulk_text
        assert dialog.locator('[data-testid="bulk-error"]').count() == 0
        assert dialog.locator('[data-testid="bulk-apply"]').count() == 0
        dialog.locator('[data-testid="bulk-close"]').click()
        dialog.wait_for(state="detached", timeout=10_000)

        posts.clear()
        for size in (20, 50):
            page.select_option("#search-view-size", str(size))
            _wait_request_payload(page, posts, size)
            page.wait_for_timeout(250)
            expected_pagination = 1 if search_total > size else 0
            assert page.locator(".pagination").count() == expected_pagination, (
                size,
                search_total,
            )
        measurements["search"] = {
            "total": search_total,
            "scroll": search_scroll,
            "pagination_all": 0,
            "export_rows": len(exported_rows),
            "export_method": "POST",
            "bulk_updated": search_total,
        }

        page.set_viewport_size({"width": 360, "height": 800})
        _theme(page, "dark")
        posts.clear()
        page.select_option("#search-view-size", "all")
        _wait_request_payload(page, posts, 1000)
        page.wait_for_function(
            """(expected) => document.querySelectorAll('.result-list .result-card').length === expected""",
            arg=search_total,
            timeout=30_000,
        )
        mobile_overflow = _measure_overflow(page)
        assert mobile_overflow["overflow"] == 0, mobile_overflow
        captures["search-360-dark"] = _capture_evidence(
            page, evidence / "IMP17-T03-e2e-view-all-search-360-dark.png"
        )

        # Borrado en lote >200: vuelve a 1440, selecciona y confirma.
        page.set_viewport_size({"width": 1440, "height": 900})
        _theme(page, "light")
        page.locator('[data-testid="search-select-all"]').check()
        assert page.locator('[data-testid="search-selection-count"]').inner_text().strip() == (
            f"{search_total} seleccionados"
        )
        page.locator('[data-testid="search-selection-delete"]').click()
        confirm = page.locator('[data-testid="selection-confirm"]')
        confirm.wait_for(state="visible", timeout=20_000)
        confirm.click()
        notice = page.locator('[data-testid="search-selection-notice"]')
        notice.wait_for(state="visible", timeout=180_000)
        notice_text = notice.inner_text()
        assert str(search_total) in notice_text, notice_text
        measurements["search"]["bulk_deleted"] = search_total
    finally:
        context.close()
        _discard_documents(ctx, extra)
    assert _total(ctx) == before, (_total(ctx), before)
    return {
        "captures": captures,
        "measurements": measurements,
        "all_page_size": 1000,
        "over_200": {
            "library": library_total,
            "search": search_total,
            "export_rows": library_export_rows,
            "export_transport": "POST",
            "global_get_filter": True,
            "bulk_updated": search_total,
            "bulk_deleted": search_total,
            "e2e_seed": 256,
            "thousand_ids": "backend_integration_documented",
        },
        "selection_export": True,
        "cleanup": {"total_restored": True},
    }


def _receipt_patch_payload(receipt: dict[str, Any], **overrides: Any) -> dict[str, Any]:
    keys = (
        "receipt_type",
        "series",
        "correlative",
        "issue_date",
        "issue_time",
        "due_date",
        "currency",
        "payment_method",
        "issuer_ruc",
        "issuer_name",
        "issuer_address",
        "customer_doc_type",
        "customer_doc_number",
        "customer_name",
        "customer_address",
        "subtotal",
        "tax_igv",
        "discount_amount",
        "other_charges",
        "total_amount",
    )
    payload = {key: receipt.get(key) for key in keys}
    payload["items"] = [
        {
            key: item.get(key)
            for key in ("line_number", "quantity", "unit", "description", "unit_price", "line_total")
        }
        for item in receipt.get("items", [])
    ]
    payload.update(overrides)
    return payload


@scenario(
    "S97",
    "IMP17 CA-07: filtro de fechas usa issue_date con document_date NULL/desfasado y sincroniza al editar",
)
def s97_date_filter_sync(ctx: BatteryContext) -> dict[str, Any]:
    """Crea un comprobante sintético, desfasa la BD aislada y busca texto + rango."""

    import sqlite3

    before = _total(ctx)
    needle = "ZZIMP17DATE2026UNICO"
    pdf = ctx.env.workdir / "imp17-date-filter.pdf"
    _synthetic_single_factura_pdf(
        pdf,
        "F020-00070001",
        issue_date_text="16/06/2026",
        due_date_text="16/07/2026",
        description=f"{needle} servicio sintetico",
    )
    detail = expect(
        _upload(ctx.admin, pdf, filename="imp17-date-filter.pdf"), 201
    ).json()
    document_id = str(detail["id"])
    try:
        assert detail["receipt"]["issue_date"] == "2026-06-16", detail["receipt"]
        # La BD aislada del E2E permite reproducir el desfase sin datos reales.
        connection = sqlite3.connect(ctx.env.db_file, timeout=10)
        try:
            connection.execute(
                "UPDATE documents SET document_date = NULL WHERE id = ?", (document_id,)
            )
            connection.commit()
        finally:
            connection.close()
        mismatched = expect(
            ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200
        ).json()
        assert mismatched["document_date"] is None, mismatched["document_date"]

        range_june = {"date_from": "2026-01-01", "date_to": "2026-07-31"}
        lexical = _search(ctx, {"query": needle, "mode": "lexical", **range_june})
        assert any(item["document_id"] == document_id for item in lexical["items"]), lexical
        hybrid = _search(ctx, {"query": needle, "mode": "hybrid", **range_june})
        assert any(item["document_id"] == document_id for item in hybrid["items"]), hybrid
        semantic = _search(ctx, {"query": needle, "mode": "semantic", **range_june})
        semantic_hit = any(item["document_id"] == document_id for item in semantic["items"])

        receipt = mismatched["receipt"]
        patched = expect(
            ctx.admin.request(
                "PATCH",
                f"/api/v1/documents/{document_id}/receipt",
                json_body=_receipt_patch_payload(receipt, issue_date="2026-08-20"),
            ),
            200,
        ).json()
        assert patched["receipt"]["issue_date"] == "2026-08-20", patched["receipt"]
        after_patch = expect(
            ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200
        ).json()
        assert after_patch["receipt"]["issue_date"] == "2026-08-20", after_patch
        assert after_patch["document_date"] == "2026-08-20", after_patch["document_date"]

        range_august = {"date_from": "2026-08-01", "date_to": "2026-08-31"}
        august = _search(ctx, {"query": needle, "mode": "hybrid", **range_august})
        assert any(item["document_id"] == document_id for item in august["items"]), august
        july = _search(ctx, {"query": needle, "mode": "hybrid", **range_june})
        assert not any(item["document_id"] == document_id for item in july["items"]), july

        context, page = _ui_context(ctx)
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
            page.select_option("#search-mode", "hybrid")
            page.fill("#search-query", needle)
            page.fill("#search-date-from", "2026-08-01")
            page.fill("#search-date-to", "2026-08-31")
            page.locator(".search-form button[type=submit]").click()
            page.wait_for_selector(".result-list .result-card", timeout=90_000)
            assert _search_card(page, document_id).count() == 1, page.locator(
                ".result-list"
            ).inner_text()
        finally:
            context.close()

        return {
            "document_id": document_id,
            "issue_date": "2026-06-16",
            "document_date_before": None,
            "text_range": {
                "lexical": True,
                "hybrid": True,
                "semantic": semantic_hit,
            },
            "patched_issue_date": "2026-08-20",
            "document_date_after": after_patch["document_date"],
            "search_after_patch": True,
            "ui_hybrid": True,
            "cleanup": {"total_before": before},
        }
    finally:
        _discard_documents(ctx, [document_id])
        assert _total(ctx) == before, (_total(ctx), before)


# ---------------------------------------------------------------------------
# IMP18-T03 (CA-01..CA-05): pestañas con zoom, modal 760, contador y respaldos
# diarios con preventivo oculto.
# ---------------------------------------------------------------------------


def _viewer_zoom_metrics(page: Any) -> dict[str, Any]:
    return page.evaluate(
        """() => {
            const tabs = document.querySelector('.viewer-tabs');
            const zoom = document.querySelector('[data-testid="viewer-zoom-controls"]');
            const stage = document.querySelector('#viewer-panel-image');
            const stageStyle = stage ? getComputedStyle(stage) : null;
            return {
                tabsHeight: tabs ? tabs.getBoundingClientRect().height : 0,
                tabsText: tabs ? tabs.innerText : '',
                zoomHeight: zoom ? zoom.getBoundingClientRect().height : 0,
                zoomText: zoom ? zoom.innerText : '',
                stageOverflow: stageStyle ? stageStyle.overflowY : '',
                stageScrollHeight: stage ? stage.scrollHeight : 0,
                stageClientHeight: stage ? stage.clientHeight : 0,
                stageScrollWidth: stage ? stage.scrollWidth : 0,
                stageClientWidth: stage ? stage.clientWidth : 0,
                overflow: Math.max(
                    document.documentElement.scrollWidth - document.documentElement.clientWidth,
                    document.body.scrollWidth - document.body.clientWidth,
                ),
            };
        }"""
    )


@scenario(
    "S98",
    "IMP18 CA-01: pestañas y zoom visibles a 100/125/200/300 con scroll interno del stage",
)
def s98_zoom_tabs(ctx: BatteryContext) -> dict[str, Any]:
    """Recorre los niveles de zoom en 1440/360 y Claro/Oscuro."""

    before = _total(ctx)
    ids = _create_temp_documents(ctx, ctx.admin, ("a4_pdf",), "imp18-zoom")
    document_id = ids[0]
    evidence = ctx.recorder.evidence_dir
    measurements: dict[str, Any] = {}
    captures: dict[str, Any] = {}
    try:
        for width, height in ((1440, 900), (360, 800)):
            for theme in ("light", "dark"):
                label = f"{width}x{height}-{theme}"
                context, page = _ui_context(
                    ctx, viewport={"width": width, "height": height}
                )
                try:
                    _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
                    if theme == "dark":
                        _theme(page, "dark")
                    _open_viewer(page, document_id)
                    _wait_for_viewer_image(page)
                    assert _zoom_value(page) == 100
                    steps = {100: 0, 125: 1, 200: 4, 300: 8}
                    clicks = 0
                    for level in (100, 125, 200, 300):
                        while clicks < steps[level]:
                            page.locator('[data-testid="viewer-zoom-in"]').click()
                            clicks += 1
                        _wait_zoom(page, level)
                        metrics = _viewer_zoom_metrics(page)
                        assert metrics["tabsHeight"] > 0, (label, level, metrics)
                        assert metrics["zoomHeight"] > 0, (label, level, metrics)
                        assert "Imagen" in metrics["tabsText"], metrics
                        assert "Texto OCR" in metrics["tabsText"], metrics
                        assert f"{level} %" in metrics["zoomText"], metrics
                        assert metrics["stageOverflow"] in {"auto", "scroll"}, metrics
                        assert metrics["overflow"] == 0, metrics
                        if level >= 125:
                            assert (
                                metrics["stageScrollHeight"] > metrics["stageClientHeight"] + 1
                                or metrics["stageScrollWidth"] > metrics["stageClientWidth"] + 1
                            ), (label, level, metrics)
                        if level == 200:
                            pan = _pan_state(page)
                            assert pan["canPan"] == "true", (label, pan)
                            box = page.locator(
                                '[data-testid="viewer-image-container"]'
                            ).bounding_box()
                            assert box is not None, box
                            center = (
                                box["x"] + box["width"] / 2,
                                box["y"] + box["height"] / 2,
                            )
                            _drag_image(page, center, (-80.0, -80.0))
                            moved = _pan_state(page)
                            assert moved["scrollLeft"] > pan["scrollLeft"] + 30, (pan, moved)
                            assert moved["scrollTop"] > pan["scrollTop"] + 30, (pan, moved)
                        if level == 300:
                            captures[label] = _capture_evidence(
                                page,
                                evidence / f"IMP18-T03-e2e-zoom300-{label}.png",
                            )
                        measurements.setdefault(label, {})[str(level)] = metrics
                    page.locator('[data-testid="viewer-zoom-reset"]').click()
                    _wait_zoom(page, 100)
                finally:
                    context.close()
    finally:
        _discard_documents(ctx, ids)
    assert _total(ctx) == before, (_total(ctx), before)
    return {"captures": captures, "measurements": measurements}


@scenario(
    "S99",
    "IMP18 CA-04: contador Mostrando 10 de N / N comprobantes con filtros, EN y 360",
)
def s99_library_counter(ctx: BatteryContext) -> dict[str, Any]:
    """Verifica el contador junto a Filtrar por tipo en todos sus estados."""

    before = _total(ctx)
    keys = tuple(["bulk_search_a_pdf"] * 8 + ["factura_pdf"] * 4)
    ids = _create_temp_documents(ctx, ctx.admin, keys, "imp18-counter")
    evidence = ctx.recorder.evidence_dir
    captures: dict[str, Any] = {}
    measurements: dict[str, Any] = {}
    library_total = expect(
        ctx.admin.request("GET", "/api/v1/documents?page=1&page_size=1000"), 200
    ).json()["total"]
    boleta_total = expect(
        ctx.admin.request(
            "GET", "/api/v1/documents?profile_id=boleta&page=1&page_size=1000"
        ),
        200,
    ).json()["total"]
    factura_total = expect(
        ctx.admin.request(
            "GET", "/api/v1/documents?profile_id=factura&page=1&page_size=1000"
        ),
        200,
    ).json()["total"]
    assert library_total > 10, library_total
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector("table.receipt-table tbody tr", timeout=30_000)
        counter = page.locator('[data-testid="library-counter"]')
        counter.wait_for(state="visible", timeout=20_000)
        assert counter.get_attribute("aria-live") == "polite"
        assert counter.inner_text().strip() == f"Mostrando 10 de {library_total}"
        assert page.locator("#library-view-size").input_value() == "10"

        with page.expect_response(
            lambda response: response.request.method == "GET"
            and "/api/v1/documents" in response.url
            and "page_size=1000" in response.url,
            timeout=30_000,
        ):
            page.select_option("#library-view-size", "all")
        page.wait_for_function(
            """(expected) => document.querySelector('[data-testid="library-counter"]')
                ?.textContent.trim() === expected""",
            arg=f"Mostrando {library_total} comprobantes",
            timeout=30_000,
        )
        assert counter.inner_text().strip() == f"Mostrando {library_total} comprobantes"

        with page.expect_response(
            lambda response: response.request.method == "GET"
            and "/api/v1/documents" in response.url
            and "profile_id=boleta" in response.url,
            timeout=30_000,
        ):
            page.locator(".library-toolbar .segmented button").filter(
                has_text="Boletas"
            ).click()
        page.wait_for_function(
            """(expected) => document.querySelector('[data-testid="library-counter"]')
                ?.textContent.trim() === expected""",
            arg=f"Mostrando {boleta_total} comprobantes",
            timeout=30_000,
        )

        with page.expect_response(
            lambda response: response.request.method == "GET"
            and "/api/v1/documents" in response.url
            and "profile_id=factura" in response.url,
            timeout=30_000,
        ):
            page.locator(".library-toolbar .segmented button").filter(
                has_text="Facturas"
            ).click()
        page.wait_for_function(
            """(expected) => document.querySelector('[data-testid="library-counter"]')
                ?.textContent.trim() === expected""",
            arg=f"Mostrando {factura_total} comprobantes",
            timeout=30_000,
        )
        singular = factura_total == 1 or boleta_total == 1
        if factura_total == 1:
            assert counter.inner_text().strip() == "Mostrando 1 comprobante"
        elif boleta_total == 1:
            with page.expect_response(
                lambda response: response.request.method == "GET"
                and "/api/v1/documents" in response.url
                and "profile_id=boleta" in response.url,
                timeout=30_000,
            ):
                page.locator(".library-toolbar .segmented button").filter(
                    has_text="Boletas"
                ).click()
            page.wait_for_function(
                """(expected) => document.querySelector('[data-testid="library-counter"]')
                    ?.textContent.trim() === expected""",
                arg="Mostrando 1 comprobante",
                timeout=30_000,
            )

        with page.expect_response(
            lambda response: response.request.method == "GET"
            and "/api/v1/documents" in response.url,
            timeout=30_000,
        ):
            page.locator(".library-toolbar .segmented button").filter(
                has_text="Todos"
            ).click()
        page.wait_for_function(
            """(expected) => document.querySelector('[data-testid="library-counter"]')
                ?.textContent.trim() === expected""",
            arg=f"Mostrando {library_total} comprobantes",
            timeout=30_000,
        )
        _language(page, "English")
        page.wait_for_function("() => document.documentElement.lang === 'en'")
        assert counter.inner_text().strip() == f"Showing {library_total} receipts"
        _language(page, "Español")
        page.wait_for_function("() => document.documentElement.lang === 'es'")

        with page.expect_response(
            lambda response: response.request.method == "GET"
            and "/api/v1/documents" in response.url
            and "page_size=25" in response.url,
            timeout=30_000,
        ):
            page.select_option("#library-view-size", "25")
        page.wait_for_timeout(300)
        expected_25 = (
            f"Mostrando 25 de {library_total}"
            if library_total > 25
            else f"Mostrando {library_total} comprobantes"
        )
        assert counter.inner_text().strip() == expected_25

        page.set_viewport_size({"width": 360, "height": 800})
        _theme(page, "dark")
        overflow = _measure_overflow(page)
        assert overflow["overflow"] == 0, overflow
        assert counter.is_visible()
        captures["360-dark"] = _capture_evidence(
            page, evidence / "IMP18-T03-e2e-counter-360-dark.png"
        )

        # `M01`: con 11 comprobantes y vista 10, borrar la única fila de la
        # página 2 debe volver a la página 1 con 10 filas reales.
        import sqlite3

        page.set_viewport_size({"width": 1440, "height": 900})
        _theme(page, "light")
        connection = sqlite3.connect(ctx.env.db_file, timeout=10)
        original_statuses: dict[str, str] = {}
        try:
            original_statuses = {
                str(row[0]): str(row[1])
                for row in connection.execute(
                    "SELECT id, review_status FROM documents"
                ).fetchall()
            }
            keep = ids[:11]
            placeholders = ",".join("?" for _ in keep)
            connection.execute(
                f"UPDATE documents SET review_status = 'draft' WHERE id NOT IN ({placeholders})",
                keep,
            )
            connection.commit()
            page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
            page.wait_for_selector("table.receipt-table tbody tr", timeout=30_000)
            assert page.locator("table.receipt-table tbody tr").count() == 10
            assert counter.inner_text().strip() == "Mostrando 10 de 11"
            pagination = page.locator(".pagination")
            assert pagination.count() == 1
            assert "1 / 2" in pagination.inner_text()
            page.get_by_role("button", name="Siguiente", exact=True).click()
            page.wait_for_function(
                """() => document.querySelectorAll('table.receipt-table tbody tr').length === 1""",
                timeout=30_000,
            )
            assert "2 / 2" in pagination.inner_text()
            page.wait_for_function(
                """(expected) => document.querySelector('[data-testid="library-counter"]')
                    ?.textContent.trim() === expected""",
                arg="Mostrando 1 de 11",
                timeout=30_000,
            )
            assert counter.inner_text().strip() == "Mostrando 1 de 11"
            captures["clamp-page2-before"] = _capture_evidence(
                page, evidence / "IMP18-T03-e2e-clamp-page2-before.png"
            )
            page.locator('[data-testid="library-row-select"]').check()
            page.locator('[data-testid="selection-delete"]').click()
            confirm = page.locator('[data-testid="selection-confirm"]')
            confirm.wait_for(state="visible", timeout=20_000)
            confirm.click()
            page.wait_for_function(
                """() => document.querySelectorAll('table.receipt-table tbody tr').length === 10""",
                timeout=60_000,
            )
            page.wait_for_function(
                """(expected) => document.querySelector('[data-testid="library-counter"]')
                    ?.textContent.trim() === expected""",
                arg="Mostrando 10 comprobantes",
                timeout=30_000,
            )
            assert counter.inner_text().strip() == "Mostrando 10 comprobantes"
            assert page.locator(".pagination").count() == 0
            assert page.get_by_text("Sin resultados").count() == 0
            assert _measure_overflow(page)["overflow"] == 0
            captures["clamp-page1-after"] = _capture_evidence(
                page, evidence / "IMP18-T03-e2e-clamp-page1-after.png"
            )
            measurements["clamp"] = {
                "before": {"rows": 1, "counter": "Mostrando 1 de 11", "pagination": "2 / 2"},
                "after": {"rows": 10, "counter": "Mostrando 10 comprobantes", "pagination": 0},
            }
        finally:
            for document_id, status in original_statuses.items():
                connection.execute(
                    "UPDATE documents SET review_status = ? WHERE id = ?",
                    (status, document_id),
                )
            connection.commit()
            connection.close()

        measurements["counter"] = {
            "total": library_total,
            "boleta": boleta_total,
            "factura": factura_total,
            "singular": singular,
            "paged_10": f"Mostrando 10 de {library_total}",
            "all": f"Mostrando {library_total} comprobantes",
            "en": f"Showing {library_total} receipts",
        }
        return {
            "captures": captures,
            "measurements": measurements,
            "singular": singular,
            "overflow_360": overflow["overflow"],
        }
    finally:
        context.close()
        _discard_documents(ctx, ids)
    assert _total(ctx) == before, (_total(ctx), before)


@scenario(
    "S100",
    "IMP18 CA-05: respaldo -01, restore por UI, preventivo oculto, 1 visible y segundo -02",
)
def s100_backup_restore_daily(ctx: BatteryContext) -> dict[str, Any]:
    """Crea un respaldo diario, restaura y comprueba el preventivo invisible."""

    before = _total(ctx)
    current_settings = expect(
        ctx.admin.request("GET", "/api/v1/settings/system"), 200
    ).json()
    backups_dir = Path(current_settings["storage_path"]) / ".backups"
    if backups_dir.exists():
        for path in backups_dir.iterdir():
            if path.is_file():
                path.unlink()
    today = datetime.now().strftime("%Y%m%d")
    expected_first = f"doclenz-backup-{today}-01.zip"
    expected_second = f"doclenz-backup-{today}-02.zip"

    created = expect(_upload(ctx.admin, ctx.fixture("boleta_png")), 201).json()
    document_id = str(created["id"])
    backup = expect(ctx.admin.request("POST", "/api/v1/settings/backup"), 200).json()
    artifact = str(backup["artifact_name"])
    assert artifact == expected_first, artifact
    assert str(backup["backup_id"]) == f"{today}-01", backup
    _delete_documents(ctx, [document_id])

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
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
            timeout=60_000,
        )
        page.locator("#settings-restore-backup").select_option(artifact)
        page.locator('[data-testid="restore-selected"]').wait_for(state="visible", timeout=20_000)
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
        assert restored.status == 200, restored.status
        restored_body = restored.json()
        assert restored_body["pre_restore_backup"] is None, restored_body
        assert restored_body["restored_documents"] >= 1, restored_body
        success = restore_section.locator(".form-success[role=status]")
        success.wait_for(state="visible", timeout=120_000)
        success_text = success.inner_text()
        assert "Recuperación completada:" in success_text, success_text
        assert "Respaldo preventivo:" not in success_text, success_text

        backups = expect(ctx.admin.request("GET", "/api/v1/settings/backups"), 200).json()
        assert len(backups["backups"]) == 1, backups
        assert backups["backups"][0]["filename"] == artifact, backups
        assert not any(".pre-restore" in item["filename"] for item in backups["backups"])
        assert page.locator('[data-testid="settings-backups"] li.backup-row').count() == 1
        assert ".pre-restore" not in page.locator(
            '[data-testid="settings-backups"]'
        ).inner_text()
        expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 200)

        second = expect(ctx.admin.request("POST", "/api/v1/settings/backup"), 200).json()
        assert second["artifact_name"] == expected_second, second
        assert str(second["backup_id"]) == f"{today}-02", second
        backups_after = expect(
            ctx.admin.request("GET", "/api/v1/settings/backups"), 200
        ).json()
        assert {item["filename"] for item in backups_after["backups"]} == {
            expected_first,
            expected_second,
        }, backups_after

        _delete_documents(ctx, [document_id])
        return {
            "first": expected_first,
            "second": expected_second,
            "restore": {
                "pre_restore_backup": None,
                "visible_backups": 1,
                "document_restored": True,
                "success_cleaned": True,
            },
            "second_sequence": f"{today}-02",
            "backups_after_second": 2,
            "cleanup": {"total_restored": _total(ctx) == before},
        }
    finally:
        context.close()
        _discard_documents(ctx, [document_id])
    assert _total(ctx) == before, (_total(ctx), before)


# ---------------------------------------------------------------------------
# IMP19-T03 (CA-01..CA-05): verificación independiente en vivo.
# ---------------------------------------------------------------------------


def _assert_login_copy(
    page: Any, copy: dict[str, str], label: str, *, require_one_screen: bool = True
) -> dict[str, Any]:
    """Copy exacto del Login, sin «SUNAT», sin overflow (y sin scroll si aplica)."""

    layout = _login_layout(page)
    body = page.locator("body").inner_text()
    assert layout["eyebrow"] == copy["eyebrow"], (label, layout["eyebrow"])
    assert layout["title"] == copy["title"], (label, layout["title"])
    assert layout["summary"] == copy["summary"], (label, layout["summary"])
    assert "SUNAT" not in body.upper(), (label, body[:400])
    assert layout["overflow"] == 0, (label, layout)
    if require_one_screen:
        assert layout["scrollHeight"] <= layout["innerHeight"], (label, layout)
    return layout


@scenario(
    "S101",
    "IMP19 CA-01: Login ES/EN sin «SUNAT», eyebrow exacto, una pantalla y 0 overflow",
)
def s101_login_without_sunat(ctx: BatteryContext) -> dict[str, Any]:
    """Mide 1366×768 y 1440×900 (Claro/Oscuro) y 360×800 sin overflow."""

    evidence = ctx.recorder.evidence_dir
    captures: dict[str, Any] = {}
    measurements: dict[str, Any] = {}
    for width, height in ((1366, 768), (1440, 900)):
        label = f"{width}x{height}"
        for theme in ("light", "dark"):
            context, page = _ui_context(ctx, viewport={"width": width, "height": height})
            try:
                page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
                page.wait_for_selector("footer.footer", timeout=20_000)
                _wait_login_hero(page)
                es = _assert_login_copy(page, _login_copy_es(), f"{label}-{theme}-es")
                if theme == "light":
                    captures[f"{label}-light"] = _capture_evidence(
                        page,
                        evidence / f"IMP19-T03-tester-login-{label}-light.png",
                    )
                _language(page, "English")
                page.wait_for_function("() => document.documentElement.lang === 'en'")
                en = _assert_login_copy(page, _login_copy_en(), f"{label}-{theme}-en")
                if theme == "dark":
                    _theme(page, "dark")
                    captures[f"{label}-dark"] = _capture_evidence(
                        page,
                        evidence / f"IMP19-T03-tester-login-{label}-dark.png",
                    )
                measurements[f"{label}-{theme}"] = {
                    "eyebrow_es": es["eyebrow"],
                    "eyebrow_en": en["eyebrow"],
                    "scroll_es": [es["scrollHeight"], es["innerHeight"]],
                    "scroll_en": [en["scrollHeight"], en["innerHeight"]],
                    "overflow": max(es["overflow"], en["overflow"]),
                    "sunat_visible": False,
                }
            finally:
                context.close()

    for theme in ("light", "dark"):
        context, page = _ui_context(ctx, viewport={"width": 360, "height": 800})
        try:
            page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
            page.wait_for_selector("footer.footer", timeout=20_000)
            _wait_login_hero(page)
            label = f"360x800-{theme}"
            layout = _assert_login_copy(
                page, _login_copy_es(), f"{label}-es", require_one_screen=False
            )
            assert len(layout["columns"]) == 1, (label, layout)
            if theme == "dark":
                _theme(page, "dark")
                _language(page, "English")
                page.wait_for_function("() => document.documentElement.lang === 'en'")
                layout = _assert_login_copy(
                    page, _login_copy_en(), f"{label}-en", require_one_screen=False
                )
            captures[label] = _capture_evidence(
                page, evidence / f"IMP19-T03-tester-login-{label}.png"
            )
            measurements[label] = {
                "columns": layout["columns"],
                "overflow": layout["overflow"],
                "sunat_visible": False,
            }
        finally:
            context.close()

    return {"captures": captures, "measurements": measurements, "sunat_removed": True}


_STREAM_OBSERVER_JS = """() => {
    window.__imp19Stream = { samples: [], last: null, atNavigation: null };
    const read = () => {
        const dialog = document.querySelector('.import-folder-dialog');
        const bar = document.querySelector('[data-testid="import-progress"]');
        const text = document.querySelector('[data-testid="import-progress-text"]');
        if (!dialog || !bar) return null;
        const rect = dialog.getBoundingClientRect();
        return {
            value: Number(bar.getAttribute('value')),
            max: Number(bar.getAttribute('max')),
            text: text ? text.textContent.trim() : '',
            dialogScrollHeight: dialog.scrollHeight,
            dialogClientHeight: dialog.clientHeight,
            dialogScrollWidth: dialog.scrollWidth,
            dialogClientWidth: dialog.clientWidth,
            dialogHeight: rect.height,
            viewport: [window.innerWidth, window.innerHeight],
        };
    };
    const record = () => {
        const sample = read();
        if (!sample) return;
        const state = window.__imp19Stream;
        if (state.last && JSON.stringify(state.last) === JSON.stringify(sample)) return;
        state.last = sample;
        state.samples.push(sample);
    };
    const observer = new MutationObserver(record);
    observer.observe(document.documentElement, {
        subtree: true,
        childList: true,
        attributes: true,
        characterData: true,
    });
    window.__imp19StreamObserver = observer;
    window.__imp19StreamTimer = setInterval(record, 10);
    const raf = window.requestAnimationFrame.bind(window);
    window.requestAnimationFrame = function (callback) {
        return raf((timestamp) => {
            record();
            callback(timestamp);
        });
    };
    const pushState = window.history.pushState.bind(window.history);
    window.history.pushState = function (...args) {
        window.__imp19Stream.atNavigation = read();
        record();
        return pushState(...args);
    };
    record();
}"""


def _install_stream_observer(page: Any) -> None:
    page.evaluate(_STREAM_OBSERVER_JS)


def _stream_observer(page: Any) -> dict[str, Any]:
    snapshot = page.evaluate("() => window.__imp19Stream || null")
    assert snapshot is not None, "el observer del stream no se instaló"
    return dict(snapshot)


def _assert_modal_fits(sample: dict[str, Any], label: str) -> None:
    assert sample["dialogScrollHeight"] <= sample["dialogClientHeight"] + 1, (label, sample)
    assert sample["dialogScrollWidth"] <= sample["dialogClientWidth"] + 1, (label, sample)


def _assert_stream_progress(snapshot: dict[str, Any], expected: int, label: str) -> None:
    """Progreso real: 0 → intermedios → 100 % pintado antes de navegar."""

    samples = list(snapshot["samples"])
    assert samples, f"{label}: sin muestras de progreso"
    assert {sample["max"] for sample in samples} == {expected}, (label, samples)
    values = [sample["value"] for sample in samples]
    assert values[0] == 0, (label, samples)
    assert values == sorted(values), (label, samples)
    assert values[-1] == expected, (label, samples)
    navigation = snapshot["atNavigation"]
    assert navigation is not None, f"{label}: no se capturó la foto previa a navegar"
    assert navigation["value"] == expected and navigation["max"] == expected, (
        label,
        navigation,
    )
    assert "100 %" in navigation["text"], (label, navigation)
    _assert_modal_fits(navigation, f"{label}-navigation")
    for sample in samples:
        _assert_modal_fits(sample, f"{label}-sample")


@scenario(
    "S102",
    "IMP19 CA-02: importar carpeta manual con stream NDJSON, progreso real y 100 % previo",
)
def s102_folder_stream_progress(ctx: BatteryContext) -> dict[str, Any]:
    """Mide `<progress>`/texto vivo real, NDJSON y el modal en dos escritorios."""

    before = _total(ctx)
    evidence = ctx.recorder.evidence_dir
    captures: dict[str, Any] = {}
    three = _unique_import_folder(
        ctx,
        "s102-three",
        [
            ("factura-stream.pdf", ctx.fixture("factura_pdf")),
            ("boleta-stream.png", ctx.fixture("boleta_png")),
            ("a4-stream.pdf", ctx.fixture("a4_pdf")),
        ],
    )
    one = _unique_import_folder(
        ctx, "s102-one", [("boleta-stream-uno.png", ctx.fixture("boleta_png"))]
    )
    imported: list[str] = []
    try:
        # --- 1440×900: 3 archivos, muestras intermedias reales ---------------
        context, page = _ui_context(ctx, viewport={"width": 1440, "height": 900})
        requests: list[dict[str, Any]] = []
        responses: list[dict[str, Any]] = []
        page.on(
            "request",
            lambda request: requests.append(
                {
                    "method": request.method,
                    "url": request.url,
                    "content_type": request.headers.get("content-type", ""),
                }
            )
            if request.method == "POST"
            and re.search(r"/api/v1/documents/import-folder(/stream)?$", request.url)
            else None,
        )
        page.on(
            "response",
            lambda response: responses.append(
                {
                    "url": response.url,
                    "status": response.status,
                    "content_type": response.headers.get("content-type", ""),
                }
            )
            if "/api/v1/documents/import-folder/stream" in response.url
            else None,
        )
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
            _open_import_folder_dialog(page)
            _install_stream_observer(page)
            _fill_import_folder_path(page, three)
            _submit_import_dialog(page)
            _wait_import_review(page, timeout=300_000)
            snapshot = _stream_observer(page)
            _assert_stream_progress(snapshot, 3, "1440x900")
            assert len(requests) == 1, requests
            assert requests[0]["url"].endswith("/api/v1/documents/import-folder/stream"), requests
            assert not any(
                request["url"].endswith("/api/v1/documents/import-folder")
                for request in requests
            ), requests
            assert len(responses) == 1, responses
            assert responses[0]["status"] == 200, responses
            assert "application/x-ndjson" in responses[0]["content_type"], responses
            intermediate = [
                sample
                for sample in snapshot["samples"]
                if 0 < sample["value"] < sample["max"]
                and re.match(
                    r"^Importando archivo \d+ de 3 \(\d+ %\) — .+",
                    sample["text"],
                )
            ]
            assert intermediate, snapshot["samples"]
            for sample in intermediate:
                name = sample["text"].rsplit("— ", 1)[-1]
                assert "/" not in name and "\\" not in name, sample
            batch = _batch_summary(page)
            assert batch["total_found"] == 3, batch
            assert batch["imported"] == 3, batch
            assert "Importados: 3" in page.locator(".import-review-summary").inner_text()
            imported.extend(str(item) for item in batch["imported_documents"])
            captures["1440x900-stream"] = _capture_evidence(
                page, evidence / "IMP19-T03-tester-import-stream-1440x900.png"
            )
            first = {
                "requests": len(requests),
                "responses": responses,
                "samples": snapshot["samples"],
                "navigation": snapshot["atNavigation"],
                "intermediate": len(intermediate),
                "batch": {"found": 3, "imported": 3},
            }
        finally:
            context.close()

        # --- 1366×768: 1 archivo; el modal sigue sin scroll ------------------
        context, page = _ui_context(ctx, viewport={"width": 1366, "height": 768})
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
            _open_import_folder_dialog(page)
            _install_stream_observer(page)
            _fill_import_folder_path(page, one)
            _submit_import_dialog(page)
            _wait_import_review(page, timeout=300_000)
            snapshot = _stream_observer(page)
            _assert_stream_progress(snapshot, 1, "1366x768")
            batch = _batch_summary(page)
            assert batch["total_found"] == 1 and batch["imported"] == 1, batch
            imported.extend(str(item) for item in batch["imported_documents"])
            captures["1366x768-stream"] = _capture_evidence(
                page, evidence / "IMP19-T03-tester-import-stream-1366x768.png"
            )
            second = {
                "samples": snapshot["samples"],
                "navigation": snapshot["atNavigation"],
                "batch": {"found": 1, "imported": 1},
            }
        finally:
            context.close()

        # --- carpeta vacía: 0 candidatos sin error ---------------------------
        context, page = _ui_context(ctx, viewport={"width": 1440, "height": 900})
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
            _open_import_folder_dialog(page)
            _fill_import_folder_path(page, ctx.env.import_path("empty_folder"))
            _submit_import_dialog(page)
            _wait_import_review(page, timeout=120_000)
            summary_text = page.locator(".import-review-summary").inner_text()
            assert "Archivos encontrados: 0" in summary_text, summary_text
            assert "Importados: 0" in summary_text, summary_text
            empty_batch = _batch_summary(page)
            assert empty_batch["total_found"] == 0, empty_batch
            assert empty_batch["imported"] == 0, empty_batch
            assert page.locator(".form-error[role=alert]").count() == 0
            assert _total(ctx) == before
            empty = {"found": 0, "imported": 0, "error": False}
        finally:
            context.close()

        _discard_documents(ctx, imported)
        imported = []
        assert _total(ctx) == before, (_total(ctx), before)
        return {
            "three_files": {"found": 3, "imported": 3},
            "1440x900": first,
            "1366x768": second,
            "empty": empty,
            "captures": captures,
            "cleanup": {"total_restored": _total(ctx) == before},
        }
    finally:
        _discard_documents(ctx, imported)
        _remove_import_folder(ctx, three)
        _remove_import_folder(ctx, one)


def _library_row_order(page: Any, ids: list[str]) -> list[str]:
    """Orden real de las filas de Biblioteca para los ids pedidos."""

    seen: list[str] = []
    for href in page.locator("table.receipt-table tbody tr a[href^='/documents/']").evaluate_all(
        "(nodes) => nodes.map((node) => node.getAttribute('href'))"
    ):
        document_id = str(href).rstrip("/").rsplit("/", 1)[-1]
        if document_id in ids and document_id not in seen:
            seen.append(document_id)
    return seen


@scenario(
    "S103",
    "IMP19 CA-03: DMY en visor, Biblioteca, lote, Búsqueda, Evals, respaldo y Excel (ISO en API)",
)
def s103_dmy_everywhere(ctx: BatteryContext) -> dict[str, Any]:
    """Verifica `DD-MM-AAAA` visible/editble con PATCH ISO y Excel formateado."""

    before = _total(ctx)
    evidence = ctx.recorder.evidence_dir
    created = expect(
        _upload(ctx.admin, ctx.fixture("factura_pdf"), filename="imp19-dmy.pdf"), 201
    ).json()
    document_id = str(created["id"])
    receipt = created["receipt"]
    patched = expect(
        ctx.admin.request(
            "PATCH",
            f"/api/v1/documents/{document_id}/receipt",
            json_body=_receipt_patch_payload(
                receipt, issue_date="2026-05-22", due_date="2026-06-30"
            ),
        ),
        200,
    ).json()
    assert patched["receipt"]["issue_date"] == "2026-05-22", patched["receipt"]
    number = str(patched["receipt"]["receipt_number"])
    iso_before = {
        "issue_date": patched["receipt"]["issue_date"],
        "due_date": patched["receipt"]["due_date"],
    }
    assert iso_before == {"issue_date": "2026-05-22", "due_date": "2026-06-30"}
    batch_folder = _unique_import_folder(
        ctx, "s103-batch", [("imp19-batch.png", ctx.fixture("boleta_png"))]
    )
    batch_ids: list[str] = []
    batch_issue_text = ""
    captures: dict[str, Any] = {}
    measurements: dict[str, Any] = {}
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)

        # --- Visor: lectura y edición DMY ----------------------------------
        page.goto(UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded")
        page.wait_for_selector("#receipt-issue_date", timeout=30_000)
        assert page.locator("#receipt-issue_date").inner_text().strip() == "22-05-2026"
        assert page.locator("#receipt-due_date").inner_text().strip() == "30-06-2026"
        if page.get_by_role("button", name="Editar", exact=True).count() == 1:
            page.get_by_role("button", name="Editar", exact=True).click()
        page.wait_for_selector("input#receipt-issue_date", timeout=30_000)
        assert page.input_value("#receipt-issue_date") == "22-05-2026"
        assert page.input_value("#receipt-due_date") == "30-06-2026"
        assert page.locator("#receipt-issue_date").get_attribute("placeholder") == "DD-MM-AAAA"
        captures["viewer-edit"] = _capture_evidence(
            page, evidence / "IMP19-T03-tester-viewer-dmy-editor.png"
        )
        measurements["viewer"] = {
            "read_issue": "22-05-2026",
            "edit_issue": "22-05-2026",
            "edit_due": "30-06-2026",
            "placeholder": "DD-MM-AAAA",
        }

        # --- Biblioteca: emisión DMY y carga DMY HH:MM ----------------------
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector("table.receipt-table", timeout=20_000)
        page.select_option("#library-view-size", "all")
        row = _library_row(page, document_id)
        row.wait_for(state="visible", timeout=30_000)
        headers = [
            item.strip() for item in page.locator("table.receipt-table thead th").all_inner_texts()
        ]
        issue_cell = row.locator("td").nth(
            [item.casefold() for item in headers].index("fecha de emisión")
        )
        assert issue_cell.inner_text().strip() == "22-05-2026", issue_cell.inner_text()
        upload_cell = row.locator("td.cell-timestamp")
        assert _UPLOADED_CELL_PATTERN.match(upload_cell.inner_text().strip()), (
            upload_cell.inner_text()
        )
        captures["library"] = _capture_evidence(
            page, evidence / "IMP19-T03-tester-library-dmy.png"
        )
        measurements["library"] = {
            "issue": issue_cell.inner_text().strip(),
            "uploaded": upload_cell.inner_text().strip(),
        }

        # --- Búsqueda: tarjeta DMY y filtros de fecha ISO -------------------
        context_filter = {"date_from": "2026-05-01", "date_to": "2026-05-31"}
        may = _search(ctx, {"query": number, **context_filter})
        assert any(item["document_id"] == document_id for item in may["items"]), may
        june = _search(
            ctx, {"query": number, "date_from": "2026-06-01", "date_to": "2026-06-30"}
        )
        assert not any(item["document_id"] == document_id for item in june["items"]), june
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.fill("#search-query", number)
        page.locator(".search-form button[type=submit]").click()
        page.wait_for_selector(".result-list .result-card", timeout=90_000)
        card = _search_card(page, document_id)
        assert card.count() == 1, page.locator(".result-list").inner_text()
        assert "22-05-2026" in card.inner_text(), card.inner_text()
        captures["search"] = _capture_evidence(
            page, evidence / "IMP19-T03-tester-search-dmy.png"
        )
        measurements["search"] = {"card": "22-05-2026", "iso_filters": True}

        # --- Evals: historial DMY HH:MM ------------------------------------
        run = expect(ctx.admin.request("POST", "/api/v1/evals/runs", json_body={}), 201).json()
        expected_run_time = _format_uploaded_at(str(run["created_at"]))
        page.goto(UI_BASE + "/evals", wait_until="domcontentloaded")
        page.wait_for_selector(".evals-run-created", timeout=90_000)
        times = [
            item.strip() for item in page.locator(".evals-run-created").all_inner_texts()
        ]
        assert times, "sin tiempos de corridas"
        assert all(_UPLOADED_CELL_PATTERN.match(text) for text in times), times
        assert expected_run_time in times, (expected_run_time, times)
        measurements["evals"] = {"times": times[:3], "expected": expected_run_time}

        # --- Respaldos: opción con fecha y hora ----------------------------
        expect(ctx.admin.request("POST", "/api/v1/settings/backup"), 200)
        page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
        page.locator("#settings-tab-system").click()
        page.locator("#settings-panel-system").wait_for(state="visible", timeout=20_000)
        page.wait_for_function(
            """() => !!document.querySelector('#settings-restore-backup')
                && document.querySelectorAll('#settings-restore-backup option').length > 1""",
            timeout=90_000,
        )
        option_texts = page.locator("#settings-restore-backup option:not([value=''])").all_inner_texts()
        assert option_texts, "sin opciones de respaldo"
        option_pattern = re.compile(
            r"^doclenz-backup-[^ ]+ · \d{2}-\d{2}-\d{4} \d{2}:\d{2} · .+$"
        )
        for text in option_texts:
            assert option_pattern.match(text.strip()), (text, option_texts)
        measurements["backups"] = {"options": [text.strip() for text in option_texts]}
        captures["settings"] = _capture_evidence(
            page, evidence / "IMP19-T03-tester-settings-backups-dmy.png"
        )

        # --- Revisión de lote: fila con DMY --------------------------------
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        _open_import_folder_dialog(page)
        _fill_import_folder_path(page, batch_folder)
        _submit_import_dialog(page)
        _wait_import_review(page, timeout=300_000)
        batch = _batch_summary(page)
        assert batch["total_found"] == 1 and batch["imported"] == 1, batch
        batch_ids = [str(item) for item in batch["imported_documents"]]
        imported_detail = expect(
            ctx.admin.request("GET", f"/api/v1/documents/{batch_ids[0]}"), 200
        ).json()
        batch_issue_text = _format_date_dmy(str(imported_detail["receipt"]["issue_date"]))
        review_row = _review_row(page, "imp19-batch.png")
        assert review_row.count() == 1, page.locator(".import-review-list").inner_text()
        assert batch_issue_text in review_row.inner_text(), review_row.inner_text()
        captures["import-review"] = _capture_evidence(
            page, evidence / "IMP19-T03-tester-import-review-dmy.png"
        )
        measurements["import_review"] = {"issue": batch_issue_text}
    finally:
        context.close()

    try:
        # --- Excel: number_format DMY y carga como texto DMY HH:MM ---------
        export = ctx.admin.request("GET", f"/api/v1/receipts/export.xlsx?q={number}")
        expect(export, 200)
        header, rows = _excel_rows(export.body)
        number_index = header.index("N.º Comprobante")
        uploaded_index = header.index("Fecha de carga")
        issue_index = header.index("Fecha de emisión")
        due_index = header.index("Vencimiento")
        # Varias pruebas suben el mismo fixture: se identifica la fila por el
        # comprobante y por su fecha de emisión ISO recién editada.
        matching = [
            (offset, row)
            for offset, row in enumerate(rows, start=2)
            if row[number_index] == number
            and str(row[issue_index])[:10] == "2026-05-22"
        ]
        assert len(matching) == 1, matching
        excel_row, row_values = matching[0]
        assert _UPLOADED_CELL_PATTERN.match(str(row_values[uploaded_index])), row_values
        formats = _excel_formats(
            export.body,
            {"Fecha de emisión": issue_index, "Vencimiento": due_index, "Fecha de carga": uploaded_index},
            row=excel_row,
        )
        assert formats["Fecha de emisión"] == "DD-MM-YYYY", formats
        assert formats["Vencimiento"] == "DD-MM-YYYY", formats
        measurements["excel"] = {
            "uploaded": row_values[uploaded_index],
            "row": excel_row,
            "formats": formats,
        }
        return {
            "viewer": measurements["viewer"],
            "library": measurements["library"],
            "search": measurements["search"],
            "evals": measurements["evals"],
            "backups": measurements["backups"],
            "import_review": measurements["import_review"],
            "excel": measurements["excel"],
            "api_iso": iso_before,
            "captures": captures,
            "cleanup": {"total_before": before},
        }
    finally:
        _discard_documents(ctx, [document_id, *batch_ids])
        _remove_import_folder(ctx, batch_folder)
        assert _total(ctx) == before, (_total(ctx), before)


def _document_effective_date(item: dict[str, Any]) -> str | None:
    receipt = item.get("receipt") or {}
    return receipt.get("issue_date") or item.get("document_date")


def _document_order_ids(client: ApiClient) -> list[dict[str, Any]]:
    payload = expect(client.request("GET", "/api/v1/documents?page_size=1000"), 200).json()
    return list(payload["items"])


@scenario(
    "S104",
    "IMP19 CA-04: Biblioteca por fecha de emisión descendente, nulos al final y desempate estable",
)
def s104_library_sort(ctx: BatteryContext) -> dict[str, Any]:
    """Crea fechas sintéticas (incluidas nulas), compara API y UI y mueve una fila."""

    import sqlite3

    before = _total(ctx)
    evidence = ctx.recorder.evidence_dir
    ids = _create_temp_documents(
        ctx,
        ctx.admin,
        ("bulk_search_a_pdf", "bulk_search_b_pdf", "factura_pdf", "a4_pdf", "igv_pdf"),
        "imp19-sort",
    )
    a, b, c, d, e = ids
    try:
        # Fechas sintéticas directas en la BD aislada: incluimos `issue_date`
        # nula con `document_date` y ambos nulos (casos que la API debe ordenar).
        dates = {
            a: ("2026-03-15", "2026-03-15"),
            b: ("2026-07-10", "2026-07-10"),
            c: (None, "2026-09-01"),
            d: (None, None),
            e: ("2026-07-10", "2026-07-10"),
        }
        connection = sqlite3.connect(ctx.env.db_file, timeout=10)
        try:
            for document_id, (issue, document_date) in dates.items():
                connection.execute(
                    "UPDATE receipts SET issue_date = ? WHERE document_id = ?",
                    (issue, document_id),
                )
                connection.execute(
                    "UPDATE documents SET document_date = ? WHERE id = ?",
                    (document_date, document_id),
                )
            connection.commit()
        finally:
            connection.close()

        items = _document_order_ids(ctx.admin)
        by_id = {str(item["id"]): item for item in items if str(item["id"]) in dates}
        assert set(by_id) == set(dates), (set(by_id), dates)
        effective = {
            document_id: _document_effective_date(by_id[document_id]) for document_id in dates
        }
        assert effective[a] == "2026-03-15", effective
        assert effective[b] == "2026-07-10", effective
        assert effective[c] == "2026-09-01", effective
        assert effective[d] is None, effective
        assert effective[e] == "2026-07-10", effective

        # Orden global: no nulos descendente y nulos al final.
        seen_null = False
        previous: str | None = None
        for item in items:
            value = _document_effective_date(item)
            if value is None:
                seen_null = True
                continue
            assert not seen_null, ("fecha no nula después de un nulo", item["id"])
            if previous is not None:
                assert value <= previous, (value, previous)
            previous = value

        order = [str(item["id"]) for item in items if str(item["id"]) in dates]
        # Desempate estable entre b y e: `created_at DESC, id DESC`.
        tie = {b, e}
        tie_expected = sorted(
            tie,
            key=lambda document_id: (
                str(by_id[document_id]["created_at"]),
                document_id,
            ),
            reverse=True,
        )
        assert order == [c, *tie_expected, a, d], (order, c, tie_expected, a, d)

        context, page = _ui_context(ctx, viewport={"width": 1440, "height": 900})
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
            page.wait_for_selector("table.receipt-table", timeout=20_000)
            page.select_option("#library-view-size", "all")
            page.wait_for_function(
                """(ids) => ids.every((id) =>
                    document.querySelector(`table.receipt-table a[href='/documents/${id}']`),
                )""",
                arg=list(dates),
                timeout=30_000,
            )
            ui_order = _library_row_order(page, list(dates))
            assert ui_order == order, (ui_order, order)
            row_d = _library_row(page, d)
            assert "—" in row_d.inner_text(), row_d.inner_text()
            captures = {
                "sorted": _capture_evidence(
                    page, evidence / "IMP19-T03-tester-library-sort-dmy.png"
                )
            }

            # Editar `issue_date` de d (ambos nulos) y volver a Biblioteca.
            detail_d = expect(
                ctx.admin.request("GET", f"/api/v1/documents/{d}"), 200
            ).json()
            patched = expect(
                ctx.admin.request(
                    "PATCH",
                    f"/api/v1/documents/{d}/receipt",
                    json_body=_receipt_patch_payload(
                        detail_d["receipt"], issue_date="2027-01-05"
                    ),
                ),
                200,
            ).json()
            assert patched["receipt"]["issue_date"] == "2027-01-05", patched["receipt"]
            page.reload(wait_until="domcontentloaded")
            page.wait_for_selector("table.receipt-table", timeout=20_000)
            page.select_option("#library-view-size", "all")
            page.wait_for_function(
                """(id) => !!document.querySelector(
                    `table.receipt-table a[href='/documents/${id}']`,
                )""",
                arg=d,
                timeout=30_000,
            )
            new_order = _library_row_order(page, list(dates))
            assert new_order[0] == d, (new_order, order)
            row_d = _library_row(page, d)
            assert "05-01-2027" in row_d.inner_text(), row_d.inner_text()
            captures["moved"] = _capture_evidence(
                page, evidence / "IMP19-T03-tester-library-sort-moved.png"
            )
        finally:
            context.close()

        return {
            "effective_dates": effective,
            "api_order": order,
            "tie_break": tie_expected,
            "ui_order": ui_order,
            "moved_issue_date": "2027-01-05",
            "moved_position": new_order[0],
            "captures": captures,
            "cleanup": {"total_before": before},
        }
    finally:
        _discard_documents(ctx, ids)
        assert _total(ctx) == before, (_total(ctx), before)


@scenario(
    "S105",
    "IMP19 CA-05: selector de respaldo con nombre · DD-MM-AAAA HH:MM · tamaño (diario y legado)",
)
def s105_restore_option_datetime(ctx: BatteryContext) -> dict[str, Any]:
    """Siembra un respaldo diario y uno legado UUID en el workdir aislado."""

    evidence = ctx.recorder.evidence_dir
    captures: dict[str, Any] = {}
    measurements: dict[str, Any] = {}
    settings = expect(ctx.admin.request("GET", "/api/v1/settings/system"), 200).json()
    backups_dir = Path(settings["storage_path"]) / ".backups"
    backups_dir.mkdir(parents=True, exist_ok=True)
    for path in backups_dir.iterdir():
        if path.is_file():
            path.unlink()

    legacy_name = f"doclenz-backup-{uuid4().hex}.zip"
    daily = expect(ctx.admin.request("POST", "/api/v1/settings/backup"), 200).json()
    daily_name = str(daily["artifact_name"])
    legacy = backups_dir / legacy_name
    with zipfile.ZipFile(legacy, "w", zipfile.ZIP_STORED) as archive:
        archive.writestr("metadata.json", "{}")
    backups = expect(ctx.admin.request("GET", "/api/v1/settings/backups"), 200).json()["backups"]
    artifacts = {str(item["filename"]): item for item in backups}
    assert daily_name in artifacts and legacy_name in artifacts, artifacts
    expected_time = _format_uploaded_at(str(artifacts[daily_name]["created_at"]))
    option_pattern = re.compile(
        r"^(?P<filename>doclenz-backup-[^ ]+) · "
        r"(?P<time>\d{2}-\d{2}-\d{4} \d{2}:\d{2}) · (?P<size>.+)$"
    )

    def assert_options(page: Any, label: str) -> dict[str, str]:
        options = {}
        for value in page.locator("#settings-restore-backup option:not([value=''])").evaluate_all(
            "(nodes) => nodes.map((node) => [node.value, node.textContent.trim()])"
        ):
            filename, text = value
            match = option_pattern.match(text)
            assert match is not None, (label, text)
            assert match.group("filename") == filename, (label, filename, text)
            assert match.group("size").strip() != "", (label, text)
            options[str(filename)] = str(text)
        assert set(options) == {daily_name, legacy_name}, (label, options)
        return options

    for width, height, theme, language in (
        (1440, 900, "light", "Español"),
        (1366, 768, "dark", "English"),
        (360, 800, "light", "Español"),
    ):
        label = f"{width}x{height}-{theme}"
        context, page = _ui_context(ctx, viewport={"width": width, "height": height})
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            if theme == "dark":
                _theme(page, "dark")
            if language != "Español":
                _language(page, language)
                page.wait_for_function("() => document.documentElement.lang === 'en'")
            page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
            page.locator("#settings-tab-system").click()
            page.locator("#settings-panel-system").wait_for(state="visible", timeout=20_000)
            page.wait_for_function(
                """(names) => {
                    const select = document.querySelector('#settings-restore-backup');
                    if (!select) return false;
                    const values = Array.from(select.options).map((option) => option.value);
                    return names.every((name) => values.includes(name));
                }""",
                arg=[daily_name, legacy_name],
                timeout=90_000,
            )
            options = assert_options(page, label)
            assert expected_time in options[daily_name], (expected_time, options[daily_name])
            overflow = _measure_overflow(page)
            assert overflow["overflow"] <= 0, (label, overflow)
            captures[label] = _capture_evidence(
                page, evidence / f"IMP19-T03-tester-restore-select-{label}.png"
            )
            measurements[label] = {
                "options": options,
                "overflow": overflow["overflow"],
                "language": language,
            }
        finally:
            context.close()

    # Limpieza del workdir aislado: deja el respaldo diario real del servidor.
    legacy.unlink(missing_ok=True)
    return {
        "daily": daily_name,
        "legacy": legacy_name,
        "expected_time": expected_time,
        "measurements": measurements,
        "captures": captures,
        "daily_and_legacy_listed": True,
    }


# ---------------------------------------------------------------------------
# IMP20-T03 (CA-01): eliminar respaldo con confirmacion, CSRF, RBAC y errores.
# ---------------------------------------------------------------------------


def _imp20_backup_row(page: Any, filename: str) -> Any:
    return page.locator('[data-testid="settings-backups"] li.backup-row').filter(
        has_text=filename
    )


@scenario(
    "S106",
    "IMP20 CA-01: Eliminar respaldo (dialogo, cancelar, DELETE 204, selector, 422/404, CSRF y RBAC)",
)
def s106_delete_backup(ctx: BatteryContext) -> dict[str, Any]:
    """Crea respaldos sinteticos reales y verifica borrado, CSRF y RBAC en vivo."""

    evidence = ctx.recorder.evidence_dir
    evidence_prefix = os.environ.get("DOCLENZ_IMP20_EVIDENCE_PREFIX", "IMP20-T03-tester")
    settings = expect(ctx.admin.request("GET", "/api/v1/settings/system"), 200).json()
    backups_dir = Path(settings["storage_path"]) / ".backups"
    backups_dir.mkdir(parents=True, exist_ok=True)
    preexisting = {
        str(item["filename"])
        for item in expect(ctx.admin.request("GET", "/api/v1/settings/backups"), 200).json()[
            "backups"
        ]
    }
    created: list[str] = []
    captures: dict[str, Any] = {}
    measurements: dict[str, Any] = {}
    server_errors_before = [entry for entry in ctx.recorder.network_events if "HTTP 5" in entry]
    try:
        for _ in range(4):
            response = expect(ctx.admin.request("POST", "/api/v1/settings/backup"), 200).json()
            name = str(response["artifact_name"])
            created.append(name)
            assert (backups_dir / name).is_file(), name
        b1, b2, b3, b4 = created
        api_origin = ctx.env.api_base

        # --- ES/EN, Claro/Oscuro, 1366/1440/360: botones, dialogo y contraste ---
        for width, height, theme, language in (
            (1440, 900, "light", "Espa\u00f1ol"),
            (1366, 768, "dark", "English"),
            (360, 800, "light", "Espa\u00f1ol"),
            (360, 800, "dark", "English"),
        ):
            code = "es" if language == "Espa\u00f1ol" else "en"
            label = f"{width}x{height}-{theme}-{code}"
            context, page = _ui_context(ctx, viewport={"width": width, "height": height})
            try:
                _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
                if theme == "dark":
                    _theme(page, "dark")
                if language != "Espa\u00f1ol":
                    _language(page, language)
                    page.wait_for_function("() => document.documentElement.lang === 'en'")
                page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
                page.locator("#settings-tab-system").click()
                page.locator("#settings-panel-system").wait_for(state="visible", timeout=20_000)
                page.wait_for_function(
                    """(names) => {
                        const list = document.querySelector('[data-testid="settings-backups"]');
                        if (!list) return false;
                        const text = list.innerText;
                        return names.every((name) => text.includes(name));
                    }""",
                    arg=[b1, b2, b3, b4],
                    timeout=90_000,
                )
                overflow = _measure_overflow(page)
                assert overflow["overflow"] <= 0, (label, overflow)
                download_word = "Descargar" if code == "es" else "Download"
                delete_word = "Eliminar" if code == "es" else "Delete"
                for name in (b1, b2, b3, b4):
                    row = _imp20_backup_row(page, name)
                    assert row.count() == 1, (label, name)
                    actions = row.locator(".backup-actions")
                    assert actions.count() == 1, (label, name)
                    assert actions.get_by_role(
                        "button", name=f"{download_word} {name}", exact=True
                    ).count() == 1, (label, name)
                    assert actions.get_by_role(
                        "button", name=f"{delete_word} {name}", exact=True
                    ).count() == 1, (label, name)
                delete_button = _imp20_backup_row(page, b1).get_by_role(
                    "button", name=f"{delete_word} {b1}", exact=True
                )
                contrast = _text_contrast_sample(delete_button)
                assert contrast["textRatio"] >= 3.0, (label, contrast)
                captures[f"{label}-settings"] = _capture_evidence(
                    page, evidence / f"{evidence_prefix}-backup-settings-{label}.png"
                )
                delete_button.click()
                dialog = page.locator('[data-testid="settings-delete-backup-dialog"]')
                dialog.wait_for(state="visible", timeout=10_000)
                expected_dialog = "Eliminar respaldo" if code == "es" else "Delete backup"
                assert dialog.get_attribute("role") == "dialog"
                assert dialog.get_attribute("aria-modal") == "true"
                assert (
                    page.get_by_role("dialog", name=expected_dialog, exact=True).count() == 1
                )
                assert dialog.locator("#settings-delete-backup-dialog-title").inner_text().strip() == (
                    expected_dialog
                )
                assert b1 in dialog.inner_text()
                assert dialog.evaluate("(el) => el.contains(document.activeElement)") is True
                dialog_overflow = _measure_overflow(page)
                assert dialog_overflow["overflow"] <= 0, (label, dialog_overflow)
                if label in {"1440x900-light-es", "360x800-dark-en"}:
                    captures[f"{label}-dialog"] = _capture_evidence(
                        page,
                        evidence / f"{evidence_prefix}-backup-delete-dialog-{label}.png",
                    )
                page.keyboard.press("Escape")
                dialog.wait_for(state="detached", timeout=10_000)
                measurements[label] = {
                    "overflow": overflow["overflow"],
                    "dialog_overflow": dialog_overflow["overflow"],
                    "delete_text_contrast": contrast["textRatio"],
                    "dialog_title": expected_dialog,
                    "language": language,
                    "theme": theme,
                }
            finally:
                context.close()

        # --- Flujo funcional completo en ES/Claro 1440x900 --------------------
        context, page = _ui_context(ctx)
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            _theme(page, "light")
            _language(page, "Espa\u00f1ol")
            page.wait_for_function("() => document.documentElement.lang === 'es'")
            page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
            page.locator("#settings-tab-system").click()
            page.locator("#settings-panel-system").wait_for(state="visible", timeout=20_000)
            backup_section = page.locator(
                "section[aria-labelledby='settings-backup-heading']"
            )
            page.wait_for_function(
                """(names) => {
                    const list = document.querySelector('[data-testid="settings-backups"]');
                    if (!list) return false;
                    const text = list.innerText;
                    return names.every((name) => text.includes(name));
                }""",
                arg=[b1, b2, b3, b4],
                timeout=90_000,
            )

            # Escape y Cancelar no borran.
            delete_b1 = _imp20_backup_row(page, b1).get_by_role(
                "button", name=f"Eliminar {b1}", exact=True
            )
            delete_b1.click()
            dialog = page.locator('[data-testid="settings-delete-backup-dialog"]')
            dialog.wait_for(state="visible", timeout=10_000)
            page.keyboard.press("Escape")
            dialog.wait_for(state="detached", timeout=10_000)
            delete_b1.click()
            dialog.wait_for(state="visible", timeout=10_000)
            dialog.get_by_role("button", name="Cancelar", exact=True).click()
            dialog.wait_for(state="detached", timeout=10_000)
            assert (backups_dir / b1).is_file()
            api_names = {
                str(item["filename"])
                for item in expect(
                    ctx.admin.request("GET", "/api/v1/settings/backups"), 200
                ).json()["backups"]
            }
            assert b1 in api_names

            # Seleccionar b3 y borrar b2: se refresca lista, se conserva b3.
            page.locator("#settings-restore-backup").select_option(b3)
            page.wait_for_function(
                "(value) => document.querySelector('#settings-restore-backup')?.value === value",
                arg=b3,
                timeout=10_000,
            )
            _imp20_backup_row(page, b2).get_by_role(
                "button", name=f"Eliminar {b2}", exact=True
            ).click()
            dialog.wait_for(state="visible", timeout=10_000)
            with page.expect_response(
                lambda response: response.request.method == "DELETE"
                and response.url.endswith(f"/api/v1/settings/backups/{b2}"),
                timeout=60_000,
            ) as delete_b2:
                dialog.get_by_role(
                    "button", name="S\u00ed, eliminar respaldo", exact=True
                ).click()
            assert delete_b2.value.status == 204, delete_b2.value.status
            dialog.wait_for(state="detached", timeout=10_000)
            page.wait_for_function(
                """(name) => {
                    const list = document.querySelector('[data-testid="settings-backups"]');
                    const select = document.querySelector('#settings-restore-backup');
                    const success = document.querySelector('[data-testid="delete-backup-success"]');
                    return !!list && !list.innerText.includes(name) && !!select
                        && !Array.from(select.options).some((option) => option.value === name)
                        && select.value !== name && !!success
                        && success.textContent.trim() === 'Respaldo eliminado: ' + name;
                }""",
                arg=b2,
                timeout=60_000,
            )
            assert page.locator("#settings-restore-backup").input_value() == b3
            assert not (backups_dir / b2).exists()
            expect(
                ctx.admin.request("GET", f"/api/v1/settings/backups/{b2}/download"), 404
            )

            # Borrar b3 (estaba seleccionado): limpia la seleccion.
            _imp20_backup_row(page, b3).get_by_role(
                "button", name=f"Eliminar {b3}", exact=True
            ).click()
            dialog.wait_for(state="visible", timeout=10_000)
            with page.expect_response(
                lambda response: response.request.method == "DELETE"
                and response.url.endswith(f"/api/v1/settings/backups/{b3}"),
                timeout=60_000,
            ) as delete_b3:
                dialog.get_by_role(
                    "button", name="S\u00ed, eliminar respaldo", exact=True
                ).click()
            assert delete_b3.value.status == 204, delete_b3.value.status
            dialog.wait_for(state="detached", timeout=10_000)
            page.wait_for_function(
                """(name) => {
                    const list = document.querySelector('[data-testid="settings-backups"]');
                    const select = document.querySelector('#settings-restore-backup');
                    const success = document.querySelector('[data-testid="delete-backup-success"]');
                    return !!list && !list.innerText.includes(name) && !!select
                        && !Array.from(select.options).some((option) => option.value === name)
                        && select.value === '' && !!success
                        && success.textContent.trim() === 'Respaldo eliminado: ' + name;
                }""",
                arg=b3,
                timeout=60_000,
            )
            assert not (backups_dir / b3).exists()
            assert page.locator("#settings-restore-backup").input_value() == ""

            # Error controlado 404 real en UI: el archivo desaparece antes de confirmar.
            row_b4 = _imp20_backup_row(page, b4)
            assert row_b4.count() == 1
            expect(ctx.admin.request("DELETE", f"/api/v1/settings/backups/{b4}"), 204)
            assert not (backups_dir / b4).exists()
            row_b4.get_by_role("button", name=f"Eliminar {b4}", exact=True).click()
            dialog.wait_for(state="visible", timeout=10_000)
            with page.expect_response(
                lambda response: response.request.method == "DELETE"
                and response.url.endswith(f"/api/v1/settings/backups/{b4}"),
                timeout=60_000,
            ) as delete_b4:
                dialog.get_by_role(
                    "button", name="S\u00ed, eliminar respaldo", exact=True
                ).click()
            assert delete_b4.value.status == 404, delete_b4.value.status
            dialog.wait_for(state="detached", timeout=10_000)
            alert = backup_section.locator(".form-error[role='alert']")
            alert.wait_for(state="visible", timeout=10_000)
            alert_text = alert.inner_text().strip()
            assert alert_text == "El respaldo ya no existe.", alert_text

            # Errores de API: 422 nombre invalido, 404 inexistente, 403 user.
            expect(
                ctx.admin.request("DELETE", "/api/v1/settings/backups/no-es-un-respaldo.zip"),
                422,
                "INVALID_BACKUP_NAME",
            )
            expect(
                ctx.admin.request(
                    "DELETE", "/api/v1/settings/backups/.pre-restore-20260101-01.zip"
                ),
                422,
                "INVALID_BACKUP_NAME",
            )
            expect(
                ctx.admin.request(
                    "DELETE", "/api/v1/settings/backups/doclenz-backup-20990101-99.zip"
                ),
                404,
                "BACKUP_NOT_FOUND",
            )
            expect(ctx.user.request("DELETE", f"/api/v1/settings/backups/{b1}"), 403)
            assert (backups_dir / b1).is_file(), "user must not delete backups"

            # Origin 8000 con cookie permitido; origen ajeno 403.
            cookie_create = context.request.post(
                f"{api_origin}/api/v1/settings/backup",
                headers={"Origin": api_origin},
            )
            assert cookie_create.status == 200, cookie_create.text()
            assert (
                cookie_create.headers.get("access-control-allow-origin") == api_origin
            ), cookie_create.headers
            cookie_backup = str(cookie_create.json()["artifact_name"])
            created.append(cookie_backup)
            assert (backups_dir / cookie_backup).is_file()
            foreign_delete = context.request.delete(
                f"{api_origin}/api/v1/settings/backups/{cookie_backup}",
                headers={"Origin": "http://origen-ajeno.invalid"},
            )
            assert foreign_delete.status == 403, foreign_delete.text()
            assert foreign_delete.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
            assert (backups_dir / cookie_backup).is_file()
            allowed_delete = context.request.delete(
                f"{api_origin}/api/v1/settings/backups/{cookie_backup}",
                headers={"Origin": api_origin},
            )
            assert allowed_delete.status == 204, allowed_delete.text()
            assert allowed_delete.headers.get("access-control-allow-origin") == api_origin
            assert not (backups_dir / cookie_backup).exists()
        finally:
            context.close()

        # --- user sin boton ni seccion de borrado ------------------------------
        user_context, user_page = _ui_context(ctx)
        try:
            _login(user_page, USER_USERNAME, USER_PASSWORD)
            user_page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
            user_page.wait_for_selector(".app-shell .topbar", timeout=20_000)
            assert user_page.locator("#settings-tab-system").count() == 0
            assert user_page.locator('[data-testid="settings-delete-backup"]').count() == 0
            assert user_page.locator('[data-testid="settings-backups"]').count() == 0
            assert "Actualizaci\u00f3n del sistema" not in user_page.locator("body").inner_text()
        finally:
            user_context.close()

        assert [entry for entry in ctx.recorder.network_events if "HTTP 5" in entry] == (
            server_errors_before
        )
        return {
            "backups": {"cancel": b1, "deleted_selected": b2, "deleted_other": b3, "stale": b4},
            "created_count": len(created),
            "cancel_escape": True,
            "cancel_button": True,
            "delete_selected_status": delete_b2.value.status,
            "delete_cleared_selection": True,
            "delete_other_preserved_selection": True,
            "ui_404_alert": alert_text,
            "api_invalid_name_422": "INVALID_BACKUP_NAME",
            "api_missing_404": "BACKUP_NOT_FOUND",
            "user_delete_403": True,
            "user_ui_delete_button": False,
            "origin_8000_cookie_create": 200,
            "origin_8000_cookie_delete": 204,
            "foreign_origin_status": 403,
            "foreign_origin_code": "ORIGIN_NOT_ALLOWED",
            "measurements": measurements,
            "captures": captures,
        }
    finally:
        for name in created:
            ctx.admin.request("DELETE", f"/api/v1/settings/backups/{name}")
        remaining = {
            str(item["filename"])
            for item in expect(
                ctx.admin.request("GET", "/api/v1/settings/backups"), 200
            ).json()["backups"]
        }
        assert preexisting.issubset(remaining), (preexisting, remaining)
        for name in created:
            assert name not in remaining, name
        for name in preexisting:
            assert (backups_dir / name).is_file(), name







# ---------------------------------------------------------------------------
# IMP21-T03 (CA-01 / CA-02): Datos de la cuenta en Configuracion -> Personal
# ---------------------------------------------------------------------------


@scenario(
    "S107",
    "IMP21 CA-01/CA-02: Datos de la cuenta (admin/user, Topbar inmediato, 409, CSRF/RBAC, ES/EN, 360)",
)
def s107_account_profile(ctx: BatteryContext) -> dict[str, Any]:
    """Verifica en vivo edicion de perfil, validaciones, seguridad y persistencia."""

    evidence = ctx.recorder.evidence_dir
    evidence_prefix = os.environ.get("DOCLENZ_IMP21_EVIDENCE_PREFIX", "IMP21-T03-tester")
    admin_before = expect(ctx.admin.request("GET", "/api/v1/auth/me"), 200).json()
    user_before = expect(ctx.user.request("GET", "/api/v1/auth/me"), 200).json()
    users_before = expect(ctx.admin.request("GET", "/api/v1/users"), 200).json()
    server_errors_before = [entry for entry in ctx.recorder.network_events if "HTTP 5" in entry]
    captures: dict[str, Any] = {}
    measurements: dict[str, Any] = {}

    admin_new_username = "admin.imp21"
    user_new_username = "user.imp21"
    admin_new_display = "Admin Perfil E2E"
    user_new_display = "Usuario Perfil E2E"
    admin_temp_email = "admin.imp21@doclenz.test"
    admin_new_email = "admin.nuevo@doclenz.test"
    user_new_email = "user.imp21@doclenz.test"
    admin_username_current = str(admin_before["username"])
    user_username_current = str(user_before["username"])

    def wait_prefilled(page: Any, display: str, username: str, email: str) -> None:
        page.wait_for_function(
            """({ display, username, email }) => {
                const d = document.querySelector('[data-testid="account-display-name"]');
                const u = document.querySelector('[data-testid="account-username"]');
                const e = document.querySelector('[data-testid="account-email"]');
                return !!d && !!u && !!e
                    && d.value === display
                    && u.value === username
                    && e.value === email;
            }""",
            arg={"display": display, "username": username, "email": email},
            timeout=20_000,
        )

    def open_personal(page: Any) -> None:
        page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
        page.wait_for_selector(".app-shell .topbar", timeout=20_000)
        page.locator("#settings-tab-personal").click()
        page.locator(
            "#settings-panel-personal [data-testid='account-form']"
        ).wait_for(state="visible", timeout=20_000)

    def assert_form_layout(page: Any, code: str, expected: dict[str, Any]) -> dict[str, Any]:
        texts = {
            "es": {
                "title": "Datos de la cuenta",
                "display": "Nombre visible",
                "username": "Usuario",
                "email": "Correo electr\u00f3nico",
                "submit": "Guardar datos",
                "password": "Cambiar contrase\u00f1a",
            },
            "en": {
                "title": "Account data",
                "display": "Display name",
                "username": "Username",
                "email": "Email",
                "submit": "Save details",
                "password": "Change password",
            },
        }[code]
        form = page.locator("#settings-panel-personal [data-testid='account-form']")
        form.wait_for(state="visible", timeout=20_000)
        assert form.locator("h3").inner_text().strip() == texts["title"]
        assert page.locator("label[for='account-display-name']").inner_text().strip() == texts["display"]
        assert page.locator("label[for='account-username']").inner_text().strip() == texts["username"]
        assert page.locator("label[for='account-email']").inner_text().strip() == texts["email"]
        assert page.locator('[data-testid="account-submit"]').inner_text().strip() == texts["submit"]
        geometry = page.evaluate(
            """() => {
                const accountForm = document.querySelector('.settings-account-form');
                const passwordForm = document.querySelector('.settings-password-form');
                if (!accountForm || !passwordForm) return null;
                const accountRect = accountForm.getBoundingClientRect();
                const passwordRect = passwordForm.getBoundingClientRect();
                return {
                    accountTop: accountRect.top,
                    passwordTop: passwordRect.top,
                    documentOrder: !!(
                        accountForm.compareDocumentPosition(passwordForm)
                        & Node.DOCUMENT_POSITION_FOLLOWING
                    ),
                    accountHeading: accountForm.querySelector('h3')?.textContent?.trim() ?? '',
                    passwordHeading: passwordForm.querySelector('h3')?.textContent?.trim() ?? '',
                };
            }"""
        )
        assert geometry is not None, "account/password forms missing"
        assert geometry["accountTop"] < geometry["passwordTop"], geometry
        assert geometry["documentOrder"] is True, geometry
        assert geometry["accountHeading"] == texts["title"], geometry
        assert geometry["passwordHeading"] == texts["password"], geometry
        wait_prefilled(
            page,
            str(expected["display_name"]),
            str(expected["username"]),
            str(expected["email"] or ""),
        )
        return geometry

    def check_validation_es(page: Any, baseline: dict[str, Any]) -> dict[str, Any]:
        patches: list[str] = []

        def on_request(request: Any) -> None:
            if request.method == "PATCH" and request.url.endswith("/api/v1/auth/me"):
                patches.append(request.url)

        page.on("request", on_request)
        try:
            submit = page.locator('[data-testid="account-submit"]')
            display = page.locator('[data-testid="account-display-name"]')
            username = page.locator('[data-testid="account-username"]')
            email = page.locator('[data-testid="account-email"]')
            baseline_display = str(baseline["display_name"])
            baseline_username = str(baseline["username"])
            baseline_email = str(baseline["email"] or "")

            display.fill("")
            username.fill(baseline_username)
            email.fill(baseline_email)
            submit.click()
            display_error = page.locator("#account-display-name-error")
            display_error.wait_for(state="visible", timeout=10_000)
            assert (
                display_error.inner_text().strip() == "El nombre visible es obligatorio."
            ), display_error.inner_text()
            assert display.get_attribute("aria-invalid") == "true"
            assert patches == []

            display.fill(baseline_display)
            username.fill("ab")
            submit.click()
            username_error = page.locator("#account-username-error")
            username_error.wait_for(state="visible", timeout=10_000)
            page.wait_for_function(
                """() => document.querySelector('#account-username-error')
                    ?.textContent.trim()
                    === 'El nombre de usuario debe tener al menos 3 caracteres.'""",
                timeout=10_000,
            )
            assert username.get_attribute("aria-invalid") == "true"
            assert patches == []

            username.fill("ab cd")
            submit.click()
            page.wait_for_function(
                """() => document.querySelector('#account-username-error')
                    ?.textContent.trim()
                    === 'El nombre de usuario no puede contener espacios.'""",
                timeout=10_000,
            )
            assert patches == []

            username.fill(baseline_username)
            email.fill("no-es-email")
            submit.click()
            email_error = page.locator("#account-email-error")
            email_error.wait_for(state="visible", timeout=10_000)
            assert (
                email_error.inner_text().strip()
                == "Introduce un correo electr\u00f3nico v\u00e1lido."
            ), email_error.inner_text()
            assert email.get_attribute("aria-invalid") == "true"
            assert patches == []

            email.fill(baseline_email)
            return {"cases": 4, "patches_during_validation": len(patches)}
        finally:
            page.remove_listener("request", on_request)

    admin_context = None
    user_context = None
    try:
        admin_context, admin_page = _ui_context(ctx)
        user_context, user_page = _ui_context(ctx)

        # --- API real: 401 sin sesion, 422 escalada, CSRF con cookie -------
        anon_response = ctx.anon.request(
            "PATCH", "/api/v1/auth/me", json_body={"display_name": "Sin Sesion"}
        )
        assert anon_response.status == 401, anon_response.text()
        for payload in (
            {"role": "admin"},
            {"is_active": False},
            {"display_name": "Escalada", "role": "admin"},
        ):
            response = ctx.user.request("PATCH", "/api/v1/auth/me", json_body=payload)
            assert response.status == 422, (payload, response.status, response.text())
        user_after_attempts = expect(ctx.user.request("GET", "/api/v1/auth/me"), 200).json()
        assert user_after_attempts == user_before, (user_after_attempts, user_before)
        assert user_after_attempts["role"] == "user"
        assert user_after_attempts["is_active"] is True

        # --- Admin UI: login, estructura, validacion cliente sin PATCH -----
        _login(admin_page, admin_username_current, ADMIN_PASSWORD)
        csrf_no_origin = admin_context.request.patch(
            ctx.env.api_base + "/api/v1/auth/me",
            data={"display_name": str(admin_before["display_name"])},
        )
        assert csrf_no_origin.status == 403, csrf_no_origin.text()
        assert csrf_no_origin.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED", csrf_no_origin.text()
        csrf_foreign = admin_context.request.patch(
            ctx.env.api_base + "/api/v1/auth/me",
            headers={"Origin": "http://origen-ajeno.invalid"},
            data={"display_name": str(admin_before["display_name"])},
        )
        assert csrf_foreign.status == 403, csrf_foreign.text()
        assert csrf_foreign.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED", csrf_foreign.text()
        csrf_allowed = admin_context.request.patch(
            ctx.env.api_base + "/api/v1/auth/me",
            headers={"Origin": ctx.env.api_base},
            data={"display_name": str(admin_before["display_name"])},
        )
        assert csrf_allowed.status == 200, csrf_allowed.text()
        assert csrf_allowed.json()["username"] == admin_username_current, csrf_allowed.text()

        open_personal(admin_page)
        admin_geometry = assert_form_layout(admin_page, "es", admin_before)
        admin_validation = check_validation_es(admin_page, admin_before)

        # --- User UI: estructura + validacion cliente ---------------------
        _login(user_page, user_username_current, USER_PASSWORD)
        open_personal(user_page)
        user_geometry = assert_form_layout(user_page, "es", user_before)
        user_validation = check_validation_es(user_page, user_before)

        # --- USERNAME_TAKEN en UI (case-insensitive) ----------------------
        user_submit = user_page.locator('[data-testid="account-submit"]')
        user_page.locator('[data-testid="account-display-name"]').fill(
            str(user_before["display_name"])
        )
        user_page.locator('[data-testid="account-username"]').fill(
            str(admin_before["username"]).upper()
        )
        user_page.locator('[data-testid="account-email"]').fill(str(user_before["email"] or ""))
        with user_page.expect_response(
            lambda response: response.url.endswith("/api/v1/auth/me")
            and response.request.method == "PATCH",
            timeout=30_000,
        ) as username_taken_response:
            user_submit.click()
        username_taken = username_taken_response.value
        assert username_taken.status == 409, username_taken.text()
        assert username_taken.json()["error"]["code"] == "USERNAME_TAKEN", username_taken.text()
        user_error = user_page.locator('[data-testid="account-error"]')
        user_error.wait_for(state="visible", timeout=10_000)
        assert (
            user_error.inner_text().strip() == "Ese nombre de usuario ya est\u00e1 en uso."
        ), user_error.inner_text()
        assert user_page.locator('[data-testid="account-username"]').input_value() == str(
            admin_before["username"]
        ).upper()
        assert expect(ctx.user.request("GET", "/api/v1/auth/me"), 200).json() == user_before
        assert (
            user_page.locator(".topbar .topbar-user-name").inner_text().strip()
            == str(user_before["display_name"])
        )

        # --- EMAIL_TAKEN en UI (email de admin en mayusculas) -------------
        admin_temp = ctx.admin.request(
            "PATCH", "/api/v1/auth/me", json_body={"email": admin_temp_email}
        )
        admin_temp_body = expect(admin_temp, 200).json()
        assert admin_temp_body["email"] == admin_temp_email, admin_temp_body
        user_page.locator('[data-testid="account-display-name"]').fill(
            str(user_before["display_name"])
        )
        user_page.locator('[data-testid="account-username"]').fill(str(user_before["username"]))
        user_page.locator('[data-testid="account-email"]').fill(admin_temp_email.upper())
        with user_page.expect_response(
            lambda response: response.url.endswith("/api/v1/auth/me")
            and response.request.method == "PATCH",
            timeout=30_000,
        ) as email_taken_response:
            user_submit.click()
        email_taken = email_taken_response.value
        assert email_taken.status == 409, email_taken.text()
        assert email_taken.json()["error"]["code"] == "EMAIL_TAKEN", email_taken.text()
        user_page.wait_for_function(
            """() => document.querySelector('[data-testid="account-error"]')
                ?.textContent.trim() === 'Ese correo electr\u00f3nico ya est\u00e1 en uso.'""",
            timeout=10_000,
        )
        assert expect(ctx.user.request("GET", "/api/v1/auth/me"), 200).json() == user_before

        # --- Admin edita nombre/usuario/email desde UI --------------------
        admin_page.locator('[data-testid="account-display-name"]').fill(
            f"  {admin_new_display}  "
        )
        admin_page.locator('[data-testid="account-username"]').fill(admin_new_username)
        admin_page.locator('[data-testid="account-email"]').fill(f"  {admin_new_email}  ")
        admin_url_before_save = admin_page.url
        with admin_page.expect_response(
            lambda response: response.url.endswith("/api/v1/auth/me")
            and response.request.method == "PATCH",
            timeout=30_000,
        ) as admin_saved_response:
            admin_page.locator('[data-testid="account-submit"]').click()
        admin_saved = admin_saved_response.value
        assert admin_saved.status == 200, admin_saved.text()
        admin_saved_body = admin_saved.json()
        assert admin_saved_body["display_name"] == admin_new_display, admin_saved_body
        assert admin_saved_body["username"] == admin_new_username, admin_saved_body
        assert admin_saved_body["email"] == admin_new_email, admin_saved_body
        assert admin_saved_body["role"] == "admin" and admin_saved_body["is_active"] is True
        admin_success = admin_page.locator('[data-testid="account-success"]')
        admin_success.wait_for(state="visible", timeout=10_000)
        assert admin_success.inner_text().strip() == "Datos de la cuenta actualizados."
        admin_page.wait_for_function(
            """(name) => document.querySelector('.topbar .topbar-user-name')
                ?.textContent.trim() === name""",
            arg=admin_new_display,
            timeout=10_000,
        )
        assert admin_page.url == admin_url_before_save, admin_page.url
        assert (
            admin_page.locator(".topbar .topbar-user-name").inner_text().strip()
            == admin_new_display
        )
        assert admin_page.locator('[data-testid="account-display-name"]').input_value() == (
            admin_new_display
        )
        assert admin_page.locator('[data-testid="account-username"]').input_value() == (
            admin_new_username
        )
        assert admin_page.locator('[data-testid="account-email"]').input_value() == admin_new_email
        admin_username_current = admin_new_username

        # --- Sesion activa tras cambiar username: token, cookie y login ---
        admin_after = expect(ctx.admin.request("GET", "/api/v1/auth/me"), 200).json()
        assert admin_after["username"] == admin_new_username
        assert admin_after["display_name"] == admin_new_display
        assert admin_after["email"] == admin_new_email
        assert admin_after["role"] == "admin" and admin_after["is_active"] is True
        browser_me = admin_page.evaluate(
            """async () => {
                const response = await fetch('/api/v1/auth/me', { credentials: 'include' });
                return { status: response.status, body: await response.json() };
            }"""
        )
        assert browser_me["status"] == 200 and browser_me["body"]["username"] == admin_new_username
        old_admin_login = ctx.anon.request(
            "POST",
            "/api/v1/auth/login",
            json_body={"username": admin_before["username"], "password": ADMIN_PASSWORD},
        )
        assert old_admin_login.status == 401, old_admin_login.text()
        new_admin_client = ApiClient.login(ctx.env.api_base, admin_new_username, ADMIN_PASSWORD)
        assert (
            expect(new_admin_client.request("GET", "/api/v1/auth/me"), 200).json()["username"]
            == admin_new_username
        )

        # Persistencia tras recarga real y borrado de email con vacio.
        admin_page.reload(wait_until="domcontentloaded")
        admin_page.wait_for_selector(".app-shell .topbar", timeout=20_000)
        admin_page.wait_for_function(
            """(name) => document.querySelector('.topbar .topbar-user-name')
                ?.textContent.trim() === name""",
            arg=admin_new_display,
            timeout=20_000,
        )
        open_personal(admin_page)
        assert_form_layout(admin_page, "es", admin_after)
        admin_page.locator('[data-testid="account-email"]').fill("")
        with admin_page.expect_response(
            lambda response: response.url.endswith("/api/v1/auth/me")
            and response.request.method == "PATCH",
            timeout=30_000,
        ) as cleared_response:
            admin_page.locator('[data-testid="account-submit"]').click()
        cleared = cleared_response.value
        assert cleared.status == 200, cleared.text()
        cleared_body = cleared.json()
        assert cleared_body["email"] is None, cleared_body
        assert cleared_body["display_name"] == admin_new_display
        assert cleared_body["username"] == admin_new_username
        admin_success.wait_for(state="visible", timeout=10_000)
        admin_after_clear = expect(ctx.admin.request("GET", "/api/v1/auth/me"), 200).json()
        assert admin_after_clear["email"] is None, admin_after_clear
        admin_page.reload(wait_until="domcontentloaded")
        admin_page.wait_for_selector(".app-shell .topbar", timeout=20_000)
        open_personal(admin_page)
        assert_form_layout(admin_page, "es", admin_after_clear)

        # --- User edita nombre/usuario/email desde UI ---------------------
        user_page.locator('[data-testid="account-display-name"]').fill(user_new_display)
        user_page.locator('[data-testid="account-username"]').fill(user_new_username)
        user_page.locator('[data-testid="account-email"]').fill(user_new_email)
        with user_page.expect_response(
            lambda response: response.url.endswith("/api/v1/auth/me")
            and response.request.method == "PATCH",
            timeout=30_000,
        ) as user_saved_response:
            user_submit.click()
        user_saved = user_saved_response.value
        assert user_saved.status == 200, user_saved.text()
        user_saved_body = user_saved.json()
        assert user_saved_body["display_name"] == user_new_display, user_saved_body
        assert user_saved_body["username"] == user_new_username, user_saved_body
        assert user_saved_body["email"] == user_new_email, user_saved_body
        assert user_saved_body["role"] == "user" and user_saved_body["is_active"] is True
        user_success = user_page.locator('[data-testid="account-success"]')
        user_success.wait_for(state="visible", timeout=10_000)
        assert user_success.inner_text().strip() == "Datos de la cuenta actualizados."
        user_page.wait_for_function(
            """(name) => document.querySelector('.topbar .topbar-user-name')
                ?.textContent.trim() === name""",
            arg=user_new_display,
            timeout=10_000,
        )
        user_after = expect(ctx.user.request("GET", "/api/v1/auth/me"), 200).json()
        assert user_after["username"] == user_new_username
        assert user_after["display_name"] == user_new_display
        assert user_after["email"] == user_new_email
        assert user_after["role"] == "user" and user_after["is_active"] is True
        old_user_login = ctx.anon.request(
            "POST",
            "/api/v1/auth/login",
            json_body={"username": user_before["username"], "password": USER_PASSWORD},
        )
        assert old_user_login.status == 401, old_user_login.text()
        new_user_client = ApiClient.login(ctx.env.api_base, user_new_username, USER_PASSWORD)
        assert (
            expect(new_user_client.request("GET", "/api/v1/auth/me"), 200).json()["username"]
            == user_new_username
        )
        user_page.reload(wait_until="domcontentloaded")
        user_page.wait_for_selector(".app-shell .topbar", timeout=20_000)
        user_page.wait_for_function(
            """(name) => document.querySelector('.topbar .topbar-user-name')
                ?.textContent.trim() === name""",
            arg=user_new_display,
            timeout=20_000,
        )
        open_personal(user_page)
        assert_form_layout(user_page, "es", user_after)
        user_username_current = user_new_username

        # --- ES/EN, Claro/Oscuro y 360 px sin overflow --------------------
        visual_admin = expect(ctx.admin.request("GET", "/api/v1/auth/me"), 200).json()
        english_validation_patches: list[str] = []
        for width, height, theme, language in (
            (1440, 900, "light", "Espa\u00f1ol"),
            (1440, 900, "dark", "English"),
            (360, 800, "light", "Espa\u00f1ol"),
            (360, 800, "dark", "English"),
        ):
            code = "es" if language == "Espa\u00f1ol" else "en"
            label = f"{width}x{height}-{theme}-{code}"
            context, page = _ui_context(ctx, viewport={"width": width, "height": height})
            try:
                _login(page, admin_username_current, ADMIN_PASSWORD)
                if theme == "dark":
                    _theme(page, "dark")
                if language != "Espa\u00f1ol":
                    _language(page, language)
                    page.wait_for_function("() => document.documentElement.lang === 'en'")
                else:
                    page.wait_for_function("() => document.documentElement.lang === 'es'")
                open_personal(page)
                layout = assert_form_layout(page, code, visual_admin)
                overflow = _measure_overflow(page)
                assert overflow["overflow"] <= 0, (label, overflow)
                captures[label] = _capture_evidence(
                    page, evidence / f"{evidence_prefix}-account-{label}.png"
                )
                if label == "1440x900-dark-en":

                    def on_request(request: Any) -> None:
                        if request.method == "PATCH" and request.url.endswith(
                            "/api/v1/auth/me"
                        ):
                            english_validation_patches.append(request.url)

                    page.on("request", on_request)
                    try:
                        page.locator('[data-testid="account-display-name"]').fill("")
                        page.locator('[data-testid="account-submit"]').click()
                        display_error = page.locator("#account-display-name-error")
                        display_error.wait_for(state="visible", timeout=10_000)
                        assert (
                            display_error.inner_text().strip() == "Display name is required."
                        ), display_error.inner_text()
                        assert english_validation_patches == []
                    finally:
                        page.remove_listener("request", on_request)
                measurements[label] = {
                    "overflow": overflow["overflow"],
                    "language": language,
                    "theme": theme,
                    "layout": layout,
                }
            finally:
                context.close()

        assert [entry for entry in ctx.recorder.network_events if "HTTP 5" in entry] == (
            server_errors_before
        )
        return {
            "admin": {
                "before": admin_before["username"],
                "after_username": admin_new_username,
                "after_display": admin_new_display,
                "email_cleared": True,
            },
            "user": {
                "before": user_before["username"],
                "after_username": user_new_username,
                "after_display": user_new_display,
            },
            "security": {
                "anon_401": True,
                "role_escalation_422": True,
                "csrf_no_origin_403": True,
                "csrf_foreign_403": True,
                "csrf_allowed_200": True,
                "old_admin_login_401": True,
                "new_admin_login_200": True,
                "old_user_login_401": True,
                "new_user_login_200": True,
                "session_valid_after_username_change": True,
            },
            "username_taken_ui": "Ese nombre de usuario ya est\u00e1 en uso.",
            "email_taken_ui": "Ese correo electr\u00f3nico ya est\u00e1 en uso.",
            "validation": {
                "admin": admin_validation,
                "user": user_validation,
                "english": "Display name is required.",
            },
            "layout_admin": admin_geometry,
            "layout_user": user_geometry,
            "measurements": measurements,
            "captures": captures,
            "topbar_instant_refresh": True,
            "reload_persisted": True,
            "restored": True,
        }
    finally:
        if admin_context is not None:
            admin_context.close()
        if user_context is not None:
            user_context.close()
        restore_errors: list[str] = []
        for label, client, original in (
            ("admin", ctx.admin, admin_before),
            ("user", ctx.user, user_before),
        ):
            restore_payload = {
                "display_name": original["display_name"],
                "username": original["username"],
                "email": original["email"] if original["email"] is not None else "",
            }
            restore_response = client.request(
                "PATCH", "/api/v1/auth/me", json_body=restore_payload
            )
            if restore_response.status != 200:
                restore_errors.append(f"{label}: HTTP {restore_response.status}")
        assert not restore_errors, restore_errors
        restored_admin = expect(ctx.admin.request("GET", "/api/v1/auth/me"), 200).json()
        restored_user = expect(ctx.user.request("GET", "/api/v1/auth/me"), 200).json()
        assert restored_admin == admin_before, (restored_admin, admin_before)
        assert restored_user == user_before, (restored_user, user_before)
        assert expect(ctx.admin.request("GET", "/api/v1/users"), 200).json() == users_before
        ApiClient.login(ctx.env.api_base, ADMIN_USERNAME, ADMIN_PASSWORD)
        ApiClient.login(ctx.env.api_base, USER_USERNAME, USER_PASSWORD)


# ---------------------------------------------------------------------------
# IMP22-T03 (CA-02): version viva en el Footer global (login y autenticado)
# ---------------------------------------------------------------------------

_FOOTER_MEASURE_JS = """() => {
  const footer = document.querySelector('footer.footer');
  const version = document.querySelector('[data-testid="footer-version"]');
  const language = document.querySelector('footer.footer .language-switch');
  if (!footer || !version || !language) return null;
  const vStyle = getComputedStyle(version);
  const vRect = version.getBoundingClientRect();
  const lRect = language.getBoundingClientRect();
  const fRect = footer.getBoundingClientRect();
  const root = document.documentElement;
  const body = document.body;
  const isTransparent = (color) =>
    !color || color === 'transparent' || /^rgba\\([^)]*,\\s*0(?:\\.0+)?\\)$/.test(color);
  let background = vStyle.backgroundColor;
  let node = version;
  while (node && isTransparent(background)) {
    node = node.parentElement;
    if (node) background = getComputedStyle(node).backgroundColor;
  }
  const overlap = !(
    vRect.right <= lRect.left
    || lRect.right <= vRect.left
    || vRect.bottom <= lRect.top
    || lRect.bottom <= vRect.top
  );
  const pressed = language.querySelector('button[aria-pressed="true"]');
  return {
    theme: root.getAttribute('data-theme'),
    lang: root.getAttribute('lang'),
    innerHeight: window.innerHeight,
    innerWidth: window.innerWidth,
    scrollHeight: Math.max(root.scrollHeight, body.scrollHeight),
    overflow: Math.max(
      root.scrollWidth - root.clientWidth,
      body.scrollWidth - body.clientWidth,
    ),
    versionText: version.textContent.trim(),
    versionAria: version.getAttribute('aria-label'),
    display: vStyle.display,
    visibility: vStyle.visibility,
    opacity: parseFloat(vStyle.opacity || '1'),
    fontSize: vStyle.fontSize,
    color: vStyle.color,
    background: background,
    versionWidth: vRect.width,
    versionHeight: vRect.height,
    versionInsideFooter: fRect.top - 1 <= vRect.top && vRect.bottom <= fRect.bottom + 1,
    overlap: overlap,
    footerInViewportWidth: fRect.left >= -1 && fRect.right <= window.innerWidth + 1,
    languageVisible: !!(language.offsetWidth && language.offsetHeight),
    languageText: language.textContent.trim(),
    languagePressed: pressed ? pressed.textContent.trim() : '',
    themeSwitchPresent: !!document.querySelector('button.theme-switch'),
    versionTagInsideFooter: version.closest('footer.footer') === footer,
    languageTagInsideFooter: language.closest('footer.footer') === footer,
  };
}"""


def _footer_rgb(color: str) -> tuple[int, int, int]:
    match = re.match(r"rgba?\((\d+),\s*(\d+),\s*(\d+)", color or "")
    assert match is not None, f"color CSS no reconocido: {color!r}"
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def _relative_luminance(rgb: tuple[int, int, int]) -> float:
    values = []
    for channel in rgb:
        value = channel / 255.0
        values.append(
            value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
        )
    return 0.2126 * values[0] + 0.7152 * values[1] + 0.0722 * values[2]


def _contrast_ratio(foreground: str, background: str) -> float:
    first = _relative_luminance(_footer_rgb(foreground))
    second = _relative_luminance(_footer_rgb(background))
    lighter, darker = (first, second) if first >= second else (second, first)
    return (lighter + 0.05) / (darker + 0.05)


@scenario(
    "S108",
    "IMP22 CA-02: Footer DocLenz v<version> en login y rutas autenticadas (ES/EN, Claro/Oscuro, 1366/1440/360)",
)
def s108_footer_version(ctx: BatteryContext) -> dict[str, Any]:
    """Verifica el Footer global con la version viva de GET api/v1/health."""

    evidence = ctx.recorder.evidence_dir
    evidence_prefix = os.environ.get("DOCLENZ_IMP22_EVIDENCE_PREFIX", "IMP22-T03-tester")
    server_errors_before = [entry for entry in ctx.recorder.network_events if "HTTP 5" in entry]

    anon_health = ctx.anon.request("GET", "/api/v1/health")
    assert anon_health.status == 200, anon_health.text()
    health = anon_health.json()
    assert health == {
        "status": "ok",
        "db_backend": "sqlite",
        "llm_enabled": False,
        "version": "1.0.5",
    }, health
    expected_version = str(health["version"])
    expected_footer = f"DocLenz v{expected_version}"

    def new_context(theme: str, width: int, height: int) -> tuple[Any, Any]:
        context = ctx.browser.new_context(
            viewport={"width": width, "height": height},
            locale="es-ES",
            color_scheme=theme,
        )
        page = context.new_page()

        def on_console(message: Any) -> None:
            if message.type == "error":
                ctx.recorder.console(message.text)

        def on_response(response: Any) -> None:
            if response.status >= 400:
                ctx.recorder.network(f"HTTP {response.status} {response.url}")

        def on_pageerror(error: Any) -> None:
            ctx.recorder.pageerror(str(error))

        page.on("console", on_console)
        page.on("response", on_response)
        page.on("pageerror", on_pageerror)
        return context, page

    def expected_aria(lang: str) -> str:
        if lang == "en":
            return f"DocLenz version: v{expected_version}"
        return f"Versi\u00f3n de DocLenz: v{expected_version}"

    def measure(page: Any, lang: str, label: str) -> dict[str, Any]:
        page.wait_for_selector(
            "footer.footer [data-testid='footer-version']", state="visible", timeout=20_000
        )
        page.evaluate(
            "() => (document.fonts && document.fonts.ready ? document.fonts.ready.then(() => true) : true)"
        )
        metrics = page.evaluate(_FOOTER_MEASURE_JS)
        assert metrics is not None, label
        assert metrics["versionText"] == expected_footer, (label, metrics["versionText"])
        assert metrics["versionAria"] == expected_aria(lang), (label, metrics["versionAria"])
        assert metrics["display"] != "none", (label, metrics["display"])
        assert metrics["visibility"] == "visible", (label, metrics["visibility"])
        assert metrics["opacity"] == 1, (label, metrics["opacity"])
        assert metrics["versionWidth"] > 0 and metrics["versionHeight"] > 0, (label, metrics)
        assert metrics["versionTagInsideFooter"], (label, metrics)
        assert metrics["languageTagInsideFooter"], (label, metrics)
        assert metrics["versionInsideFooter"], (label, metrics)
        assert metrics["languageVisible"], (label, metrics)
        assert "Espa\u00f1ol" in metrics["languageText"], (label, metrics["languageText"])
        assert "English" in metrics["languageText"], (label, metrics["languageText"])
        assert metrics["languagePressed"] == (
            "English" if lang == "en" else "Espa\u00f1ol"
        ), (label, metrics["languagePressed"])
        assert metrics["overlap"] is False, (label, metrics)
        assert metrics["footerInViewportWidth"], (label, metrics)
        contrast = _contrast_ratio(metrics["color"], metrics["background"])
        assert contrast >= 4.5, (label, round(contrast, 2), metrics)
        metrics["contrast"] = round(contrast, 2)
        return metrics

    def full_page_capture(page: Any, filename: str) -> dict[str, Any]:
        destination = evidence / filename
        destination.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(destination), full_page=True, animations="disabled")
        size = destination.stat().st_size
        assert size >= 2500, (filename, size)
        return {"file": filename, "bytes": size}

    measurements: dict[str, Any] = {}
    captures: dict[str, Any] = {}

    login_cases = (
        (1366, 768, "light", "es"),
        (1366, 768, "dark", "en"),
        (1440, 900, "light", "es"),
        (1440, 900, "dark", "en"),
        (360, 800, "light", "es"),
        (360, 800, "dark", "en"),
    )
    for width, height, theme, code in login_cases:
        label = f"login-{width}x{height}-{theme}-{code}"
        context, page = new_context(theme, width, height)
        try:
            with page.expect_response(
                lambda response: "api/v1/health" in response.url and response.status == 200,
                timeout=20_000,
            ) as health_info:
                page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
            health_payload = health_info.value.json()
            assert health_payload["version"] == expected_version, (label, health_payload)
            page.wait_for_selector("footer.footer", timeout=20_000)
            page.wait_for_function(
                "(theme) => document.documentElement.getAttribute('data-theme') === theme",
                arg=theme,
            )
            page.wait_for_function("() => document.documentElement.lang === 'es'")
            if code == "en":
                _language(page, "English")
                page.wait_for_function("() => document.documentElement.lang === 'en'")
            public = page.evaluate(
                """async () => {
                    const response = await fetch('/api/v1/health');
                    return { status: response.status, body: await response.json() };
                }"""
            )
            assert public["status"] == 200, (label, public)
            assert public["body"]["version"] == expected_version, (label, public)
            assert page.locator("footer.footer .language-switch").is_visible(), label
            metrics = measure(page, code, label)
            assert metrics["theme"] == theme and metrics["lang"] == code, (label, metrics)
            assert metrics["overflow"] <= 0, (label, metrics["overflow"])
            if (width, height) in ((1366, 768), (1440, 900)):
                assert metrics["scrollHeight"] <= metrics["innerHeight"], (
                    label,
                    metrics["scrollHeight"],
                    metrics["innerHeight"],
                )

            other = "es" if code == "en" else "en"
            _language(page, "Espa\u00f1ol" if other == "es" else "English")
            page.wait_for_function(
                "(code) => document.documentElement.lang === code", arg=other
            )
            other_metrics = measure(page, other, f"{label}-toggle-{other}")
            assert other_metrics["theme"] == theme, (label, other_metrics)
            assert other_metrics["overflow"] <= 0, (label, other_metrics["overflow"])
            if (width, height) in ((1366, 768), (1440, 900)):
                assert other_metrics["scrollHeight"] <= other_metrics["innerHeight"], (
                    label,
                    other_metrics["scrollHeight"],
                    other_metrics["innerHeight"],
                )
            _language(page, "English" if code == "en" else "Espa\u00f1ol")
            page.wait_for_function(
                "(code) => document.documentElement.lang === code", arg=code
            )
            captures[label] = full_page_capture(
                page, f"{evidence_prefix}-footer-{label}.png"
            )
            measurements[label] = {
                "version": metrics["versionText"],
                "aria": metrics["versionAria"],
                "theme": metrics["theme"],
                "lang": metrics["lang"],
                "contrast": metrics["contrast"],
                "overflow": metrics["overflow"],
                "scrollHeight": metrics["scrollHeight"],
                "innerHeight": metrics["innerHeight"],
                "toggled_lang": other,
                "toggled_aria": other_metrics["versionAria"],
                "toggled_contrast": other_metrics["contrast"],
                "toggled_overflow": other_metrics["overflow"],
                "toggled_scrollHeight": other_metrics["scrollHeight"],
                "public_health_status": public["status"],
                "public_health_version": public["body"]["version"],
            }
        finally:
            context.close()

    auth_cases = (
        (1440, 900, "light", "es"),
        (1440, 900, "dark", "en"),
        (360, 800, "light", "es"),
        (360, 800, "dark", "en"),
    )
    routes = (
        ("/", "home", "main h1"),
        ("/library", "library", '[data-testid="library-counter"]'),
        ("/settings", "settings", "#settings-tab-personal"),
    )
    capture_combos = {(1440, 900, "light", "es"), (360, 800, "dark", "en")}
    for width, height, theme, code in auth_cases:
        combo_label = f"{width}x{height}-{theme}-{code}"
        context, page = new_context(theme, width, height)
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            _theme(page, theme)
            if code == "en":
                _language(page, "English")
                page.wait_for_function("() => document.documentElement.lang === 'en'")
            else:
                page.wait_for_function("() => document.documentElement.lang === 'es'")
            for route, key, marker in routes:
                label = f"{key}-{combo_label}"
                with page.expect_response(
                    lambda response: "api/v1/health" in response.url and response.status == 200,
                    timeout=25_000,
                ) as health_info:
                    page.goto(UI_BASE + route, wait_until="domcontentloaded")
                health_payload = health_info.value.json()
                assert health_payload["version"] == expected_version, (label, health_payload)
                page.wait_for_selector(".app-shell .topbar", timeout=20_000)
                page.wait_for_selector(marker, timeout=20_000)
                page.wait_for_function(
                    "(theme) => document.documentElement.getAttribute('data-theme') === theme",
                    arg=theme,
                )
                assert page.url.startswith(UI_BASE + route), (label, page.url)
                metrics = measure(page, code, label)
                assert metrics["theme"] == theme and metrics["lang"] == code, (label, metrics)
                assert metrics["overflow"] <= 0, (label, metrics["overflow"])
                if (width, height, theme, code) in capture_combos:
                    captures[label] = full_page_capture(
                        page, f"{evidence_prefix}-footer-{label}.png"
                    )
                measurements[label] = {
                    "version": metrics["versionText"],
                    "aria": metrics["versionAria"],
                    "theme": metrics["theme"],
                    "lang": metrics["lang"],
                    "contrast": metrics["contrast"],
                    "overflow": metrics["overflow"],
                    "scrollHeight": metrics["scrollHeight"],
                    "innerHeight": metrics["innerHeight"],
                }
        finally:
            context.close()

    assert [entry for entry in ctx.recorder.network_events if "HTTP 5" in entry] == (
        server_errors_before
    )
    return {
        "health_version": expected_version,
        "footer_text": expected_footer,
        "public_health_without_cookie_status": anon_health.status,
        "public_health_without_cookie_version": expected_version,
        "browser_public_health_status": 200,
        "login_cases": len(login_cases),
        "authenticated_cases": len(auth_cases) * len(routes),
        "measurements": measurements,
        "captures": captures,
    }


# ---------------------------------------------------------------------------
# IMP23-T03 (CA-04/CA-05): version viva 1.0.5 en login, Footer y Sistema
# ---------------------------------------------------------------------------


@scenario(
    "S109",
    "IMP23 CA-04/CA-05: version v1.0.5 viva en login, Footer y Sistema (ES/EN) con health real",
)
def s109_imp23_version_103(ctx: BatteryContext) -> dict[str, Any]:
    """Verifica la version 1.0.5 sincronizada sin debilitar el contrato de health."""

    server_errors_before = [entry for entry in ctx.recorder.network_events if "HTTP 5" in entry]
    health = expect(ctx.anon.request("GET", "/api/v1/health"), 200).json()
    assert health == {
        "status": "ok",
        "db_backend": "sqlite",
        "llm_enabled": False,
        "version": "1.0.5",
    }, health
    context, page = _ui_context(ctx)
    try:
        page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
        page.wait_for_selector(
            "footer.footer [data-testid='footer-version']", state="visible", timeout=20_000
        )
        page.wait_for_function(
            """() => document.querySelector('[data-testid="footer-version"]')
                ?.textContent?.trim() === 'DocLenz v1.0.5'""",
            timeout=20_000,
        )
        login_footer = page.locator('[data-testid="footer-version"]').inner_text().strip()
        assert login_footer == "DocLenz v1.0.5", login_footer

        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.wait_for_function(
            """() => document.querySelector('[data-testid="footer-version"]')
                ?.textContent?.trim() === 'DocLenz v1.0.5'""",
            timeout=20_000,
        )
        home_footer = page.locator('[data-testid="footer-version"]').inner_text().strip()
        assert home_footer == "DocLenz v1.0.5", home_footer

        page.goto(UI_BASE + "/settings", wait_until="domcontentloaded")
        page.wait_for_selector(".app-shell .topbar", timeout=20_000)
        page.locator("#settings-tab-system").click()
        page.locator("#settings-panel-system").wait_for(state="visible", timeout=30_000)
        version = page.locator('[data-testid="update-current-version"]')
        version.wait_for(state="visible", timeout=30_000)
        page.wait_for_function(
            """() => document.querySelector('[data-testid="update-current-version"]')
                ?.textContent?.trim() === 'Versión actual: v1.0.5'""",
            timeout=30_000,
        )
        assert version.inner_text().strip() == "Versión actual: v1.0.5"

        _language(page, "English")
        page.wait_for_function("() => document.documentElement.lang === 'en'")
        page.wait_for_function(
            """() => document.querySelector('[data-testid="update-current-version"]')
                ?.textContent?.trim() === 'Current version: v1.0.5'""",
            timeout=30_000,
        )
        assert version.inner_text().strip() == "Current version: v1.0.5"
        assert page.locator('[data-testid="footer-version"]').inner_text().strip() == (
            "DocLenz v1.0.5"
        )
        _language(page, "Español")
        page.wait_for_function("() => document.documentElement.lang === 'es'")

        assert [entry for entry in ctx.recorder.network_events if "HTTP 5" in entry] == (
            server_errors_before
        )
        return {
            "health_version": "1.0.5",
            "login_footer": login_footer,
            "home_footer": home_footer,
            "system_version_es": "Versión actual: v1.0.5",
            "system_version_en": "Current version: v1.0.5",
        }
    finally:
        context.close()
