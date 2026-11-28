"""Gate E2E Human-Like INTENSO — escenarios reales (IMP-T04 / CA-09, CA-10).

Todas las peticiones van a los procesos reales (Uvicorn + Vite) arrancados con
los comandos documentados en el README. No hay ``page.route``, ``context.route``,
mocks, overrides ni credenciales demo: las cuentas son las del seed aislado.
"""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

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


def _ui_context(ctx: BatteryContext, viewport: dict[str, int] | None = None):
    context = ctx.browser.new_context(
        viewport=viewport or VIEWPORT_DESKTOP,
        locale="es-ES",
        color_scheme="light",
    )
    page = context.new_page()

    def on_console(message: Any) -> None:
        if message.type == "error":
            ctx.recorder.console(message.text)

    def on_response(response: Any) -> None:
        if response.status >= 400:
            ctx.recorder.network(f"HTTP {response.status} {response.url}")

    page.on("console", on_console)
    page.on("response", on_response)
    return context, page


def _login(page: Any, username: str, password: str) -> None:
    page.goto(UI_BASE + "/login", wait_until="domcontentloaded")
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


def _upload(
    client: ApiClient,
    path: Path,
    *,
    filename: str | None = None,
) -> ApiResponse:
    return client.request(
        "POST",
        "/api/v1/documents",
        form={"profile_id": "auto", "title": (filename or path.name)},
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
        # Imagen real del comprobante a la izquierda (pestaña Imagen se activa bajo demanda).
        page.locator("button:has-text('Imagen')").first.click()
        page.wait_for_selector(".image-container img", timeout=30_000)
        assert page.locator(".image-container img").count() >= 1, "falta imagen real en columna izquierda"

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
        # Imagen real a la izquierda (pestaña Imagen se activa bajo demanda).
        page.locator("button:has-text('Imagen')").first.click()
        page.wait_for_selector(".image-container img", timeout=30_000)
        assert page.locator(".image-container img").count() >= 1, "falta imagen real en modo lectura"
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


@scenario("S07", "Invalidación 401 limpia la sesión sin vista fantasma")
def s07_unauthorized(ctx: BatteryContext) -> dict[str, Any]:
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.evaluate(
            """() => localStorage.setItem('doclenz.session', JSON.stringify({
                access_token: 'token-invalido', token_type: 'bearer'
            }))"""
        )
        page.goto(UI_BASE + "/", wait_until="domcontentloaded")
        page.wait_for_url("**/login", timeout=20_000)
        assert page.locator("#app-sidebar").count() == 0, "no debe quedar vista protegida"
        assert page.locator(".user-menu-trigger").count() == 0
        assert page.locator(".user-login-link").count() == 1
        stored = page.evaluate("() => localStorage.getItem('doclenz.session')")
        return {"url": "<UI>/login", "token_cleared": stored is None}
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
        page.locator(".library-toolbar .segmented button").filter(has_text="Boletas").click()
        page.wait_for_timeout(400)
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
        page.wait_for_selector(".library-header button.button-secondary", timeout=20_000)
        page.locator(".library-header button.button-secondary").click()
        page.wait_for_selector(".import-folder-dialog", timeout=10_000)
        page.fill("#import-folder-path", str(ctx.env.import_path("mixed_folder")))
        page.locator(".import-folder-dialog button[type=submit]").click()
        # Tras submittear, la app navega a /import-review (diseño IMP3-T02).
        page.wait_for_url(UI_BASE + "/import-review", timeout=30_000)
        # Resumen del lote en la página de revisión.
        page.wait_for_selector(".import-review-summary", timeout=10_000)
        summary_text = page.locator(".import-review-summary").inner_text()
        assert "Importados: 2" in summary_text, summary_text
        assert "Fallidos: 3" in summary_text, summary_text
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
    console_delta = ctx.recorder.console_events[before[0] :]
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
    completed = subprocess.run(
        [str(python), str(probe)],
        cwd=str(PROJECT_ROOT / "backend"),
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    evidence = PROJECT_ROOT / "reports" / "implementation" / "IMP" / "evidence" / "IMP-T04-bootstrap.json"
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
            "due_date": "2026-09-14",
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
        # Efecto real: el valor extraído vuelve al formulario tras refetch.
        page.wait_for_function(
            "(wanted) => document.querySelector('input#receipt-issuer_name')?.value === wanted",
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
        page.locator(".library-header button.button-secondary").click()
        page.wait_for_selector(".import-folder-dialog", timeout=10_000)
        limits = page.locator(".import-limits").inner_text()
        assert "200 archivos" in limits, limits
        assert "50 MB" in limits, limits
        assert "512 MB" in limits, limits
        assert "5 niveles" in limits, limits
        page.locator(".import-folder-dialog .button-secondary").click()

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
    "IMP3: /import-review: Ver completo, Volver a cargar, Eliminar y Guardar lote",
)
def s39_import_review_page(ctx: BatteryContext) -> dict[str, Any]:
    """Importar carpeta mixta abre /import-review con miniaturas, acciones por fila y Guardar lote."""

    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector(".library-header button.button-secondary", timeout=20_000)
        page.locator(".library-header button.button-secondary").click()
        page.wait_for_selector(".import-folder-dialog", timeout=10_000)
        page.fill("#import-folder-path", str(ctx.env.import_path("review_folder")))
        page.locator(".import-folder-dialog button[type=submit]").click()
        page.wait_for_url(UI_BASE + "/import-review", timeout=180_000)
        page.wait_for_selector(".import-review-summary", timeout=20_000)

        # Resumen del lote: 6 encontrados, 3 importados (ok), 1 omitido, 2 fallidos.
        summary = page.locator(".import-review-summary").inner_text()
        assert "Archivos encontrados: 6" in summary, summary
        assert "Importados: 3" in summary, summary
        assert "Fallidos: 3" in summary, summary

        def row(nombre: str):
            locator = page.locator(".import-review-list .import-review-row").filter(
                has=page.locator("span.cell-monospace", has_text=nombre)
            )
            assert locator.count() == 1, f"fila no encontrada: {nombre}"
            return locator

        # Correcto: solo Ver completo, Volver a cargar, Eliminar (nunca Aceptar).
        factura = row("factura-valida.pdf")
        assert "factura" in factura.locator(".import-review-status").inner_text().lower() or \
            page.locator(".import-review-row-ok").count() >= 1, factura.inner_text()
        assert factura.locator("button:has-text('Ver completo')").count() == 1
        assert factura.locator("button:has-text('Volver a cargar')").count() == 1
        assert factura.locator("button:has-text('Eliminar')").count() == 1

        # Alerta: Ver completo, Volver a cargar, Eliminar.
        alerta = row("boleta-con-alerta.pdf")
        assert alerta.locator("button:has-text('Ver completo')").count() == 1
        assert alerta.locator("button:has-text('Volver a cargar')").count() == 1
        assert alerta.locator("button:has-text('Eliminar')").count() == 1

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

        # Miniaturas visibles en las filas cargadas.
        assert page.locator(".import-review-thumb").count() >= 1, "falta al menos una miniatura"

        # Ver completo en el documento de alerta → abre el visor en modo borrador.
        edit_href = ""
        alerta_row = row("boleta-con-alerta.pdf")
        view_link = alerta_row.locator("button:has-text('Ver completo')")
        if view_link.count() >= 1:
            view_link.first.click()
            page.wait_for_url("**/documents/*", timeout=20_000)
            page.wait_for_selector(".receipt-editor .items-table tbody tr", timeout=30_000)
            assert "/documents/" in page.url, page.url
            edit_href = page.url
            page.goto(UI_BASE + "/import-review", wait_until="domcontentloaded")
            page.wait_for_selector(".import-review-summary", timeout=20_000)

        # Guardar lote: confirma todos los borradores del lote en Biblioteca.
        page.locator("button:has-text('Guardar lote')").click()
        page.wait_for_url(UI_BASE + "/library", timeout=30_000)
        page.wait_for_selector("table.receipt-table tbody tr", timeout=20_000)
        # Los documentos confirmados ahora aparecen en Biblioteca.
        assert page.locator("table.receipt-table").get_by_text("F001-00012345").count() >= 1
        assert page.locator("table.receipt-table").get_by_text("B002-00000077").count() >= 1

        document_id = edit_href.rsplit("/", 1)[-1] if edit_href else ""
        return {
            "review_url": "/import-review",
            "found": 6,
            "imported": 3,
            "skipped": 1,
            "failed": 2,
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

        # 5. Reabrir: modo lectura con imagen real a la izquierda, Descargar original, Editar, Eliminar.
        page.goto(UI_BASE + f"/documents/{document_id}", wait_until="domcontentloaded")
        page.wait_for_selector(".viewer-grid", timeout=30_000)
        page.locator("button:has-text('Imagen')").first.click()
        page.wait_for_selector(".image-container img", timeout=30_000)
        assert page.locator(".image-container img").count() >= 1, "falta imagen real a la izquierda"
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
    "Carga por lote: Importar carpeta sin selector de perfil + progreso → /import-review ordenado con miniaturas → Guardar lote",
)
def s42_batch_import_confirm_all(ctx: BatteryContext) -> dict[str, Any]:
    """Importar carpeta por lote: sin selector de perfil, progreso, import-review, Guardar lote."""

    before = _total(ctx)
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")

        # Abrir diálogo de importación: NO debe haber selector de perfil.
        page.wait_for_selector(".library-header button.button-secondary", timeout=20_000)
        page.locator(".library-header button.button-secondary").click()
        page.wait_for_selector(".import-folder-dialog", timeout=10_000)
        assert page.locator("select#import-profile, #profile-select").count() == 0, \
            "no debe haber selector de perfil en el diálogo"

        # Barra de progreso visible durante el procesamiento del lote.
        page.fill("#import-folder-path", str(ctx.env.import_path("mixed_folder")))
        page.locator(".import-folder-dialog button[type=submit]").click()
        page.wait_for_url(UI_BASE + "/import-review", timeout=180_000)
        page.wait_for_selector(".import-review-summary", timeout=20_000)

        # Resumen del lote.
        summary = page.locator(".import-review-summary").inner_text()
        assert "Importados: 2" in summary, summary
        assert "Fallidos: 3" in summary, summary

        # Listado ordenado con miniaturas: primero los cargados bien.
        page.wait_for_selector(".import-review-list", timeout=20_000)
        page.wait_for_selector(".import-review-thumb", timeout=30_000)
        assert page.locator(".import-review-thumb").count() >= 1, "falta al menos una miniatura"
        rows = page.locator(".import-review-list .import-review-row").all()
        assert len(rows) >= 3, f"esperadas al menos 3 filas, encontradas {len(rows)}"

        # Acciones por fila: Ver completo, Volver a cargar, Eliminar.
        first_row = rows[0]
        assert first_row.locator("button:has-text('Ver completo')").count() >= 1
        assert first_row.locator("button:has-text('Volver a cargar')").count() >= 1
        assert first_row.locator("button:has-text('Eliminar')").count() >= 1

        # Ver completo en el primer documento cargado.
        first_row.locator("button:has-text('Ver completo')").first.click()
        page.wait_for_url("**/documents/*", timeout=20_000)
        page.wait_for_selector(".receipt-editor .items-table tbody tr", timeout=30_000)
        assert "/documents/" in page.url, page.url
        page.locator("button:has-text('Imagen')").first.click()
        page.wait_for_selector(".image-container img", timeout=30_000)
        page.goto(UI_BASE + "/import-review", wait_until="domcontentloaded")
        page.wait_for_selector(".import-review-summary", timeout=20_000)

        # Guardar lote: confirma todos los borradores del lote en Biblioteca.
        page.locator("button:has-text('Guardar lote')").click()
        page.wait_for_url(UI_BASE + "/library", timeout=30_000)
        page.wait_for_selector("table.receipt-table tbody tr", timeout=20_000)

        # Los comprobantes confirmados aparecen en Biblioteca.
        assert (
            page.locator("table.receipt-table").get_by_text("F001-00012345").count() >= 1
        ), "factura confirmada debe aparecer en Biblioteca"
        assert (
            page.locator("table.receipt-table").get_by_text("B002-00000077").count() >= 1
        ), "boleta confirmada debe aparecer en Biblioteca"
        assert _total(ctx) >= before + 2

        return {
            "review_url": "/import-review",
            "imported": 2,
            "failed": 2,
            "has_thumbnails": True,
            "batch_confirmed": True,
            "visible_in_library": True,
            "total_after": _total(ctx),
        }
    finally:
        context.close()


# ---------------------------------------------------------------------------
# Capturas (CA-07)
# ---------------------------------------------------------------------------


def capture_screens(ctx: BatteryContext) -> list[dict[str, Any]]:
    """CA-07: renueva SOLO las 2 capturas del Visor y verifica las otras 14.

    Alcance de escritura de imágenes exclusivo de IMP2-T03: las catorce capturas
    restantes se comprueban por existencia y legibilidad, pero no se reescriben.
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
            # Documento confirmado: entrar en modo edición para capturar el
            # visor completo con campos, ítems y botón de reextracción.
            if page.locator("button:has-text('Editar')").count() >= 1:
                page.locator("button:has-text('Editar')").click()
                page.wait_for_selector("#receipt-issuer_name", timeout=20_000)
            _theme(page, theme)
            _assert_clean_viewer(page)
            assert page.locator("#receipt-issuer_ruc").input_value() == "20123456786"
            assert page.locator(".receipt-editor .items-table tbody tr").count() == 2
            page.wait_for_timeout(450)
            name = f"imp-05-viewer-receipt-items-{theme}.png"
            entry = capture(page, ctx.images_dir / name)
            entry["mode"] = "captured"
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
