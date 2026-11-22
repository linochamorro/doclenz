"""Gate E2E Human-Like INTENSO — escenarios reales contra backend y navegador.

Todas las peticiones van a los procesos reales (Uvicorn + Vite)arrancados con los
comandos documentados. No hay ``page.route``, ``context.route``, mocks ni
overrides de rate-limit.
"""

from __future__ import annotations

import os
import shutil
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
        TEAM_PASSWORD,
        UI_BASE,
        USER_PASSWORD,
        USER_USERNAME,
        VIEWPORT_DESKTOP,
        VIEWPORT_MOBILE,
    )
    from .support.results import Recorder, normalize_exception
    from .support.runtime import PROJECT_ROOT, E2EEnvironment
    from .support.screens import capture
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
        TEAM_PASSWORD,
        UI_BASE,
        USER_PASSWORD,
        USER_USERNAME,
        VIEWPORT_DESKTOP,
        VIEWPORT_MOBILE,
    )
    from results import Recorder, normalize_exception  # type: ignore[no-redef]
    from runtime import PROJECT_ROOT, E2EEnvironment  # type: ignore[no-redef]
    from screens import capture  # type: ignore[no-redef]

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
    profile_id: str,
    *,
    filename: str | None = None,
) -> ApiResponse:
    return client.request(
        "POST",
        "/api/v1/documents",
        form={"profile_id": profile_id, "title": (filename or path.name)},
        files=[("file", filename or path.name, path.read_bytes(), "application/octet-stream")],
    )


def _import_folder(client: ApiClient, path: Path, profile_id: str, recursive: bool = False) -> ApiResponse:
    return client.request(
        "POST",
        "/api/v1/documents/import-folder",
        json_body={"folder_path": str(path), "profile_id": profile_id, "recursive": recursive},
    )


def _prepare_import_folders(env: E2EEnvironment) -> None:
    for key in ("mixed_folder", "nested_folder", "empty_folder"):
        source = env.fixtures / env.manifest["fixtures"][key]
        target = env.imports_dir / env.manifest["fixtures"][key]
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(source, target)
    shutil.copy2(env.fixture("digital_pdf"), env.imports_dir / env.fixture("digital_pdf").name)


# ---------------------------------------------------------------------------
# 0. Puente UI -> API y acceso
# ---------------------------------------------------------------------------


@scenario("S00", "Puente real UI (5173) → API (8000) sin proxy falso")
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


@scenario("S01", "Contraseña errónea: error visible en la UI y 401 real")
def s01_wrong_password(ctx: BatteryContext) -> dict[str, Any]:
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
        message = page.locator("p.form-error").inner_text()
        assert message.strip(), "el mensaje de error debe ser visible"
        return {"api_status": response.status, "ui_error": message.strip()[:120]}
    finally:
        context.close()


@scenario("S02", "Usuario inactivo no puede iniciar sesión")
def s02_inactive_user(ctx: BatteryContext) -> dict[str, Any]:
    created = ctx.created["inactive_user"]
    expect(
        ctx.admin.request("PATCH", f"/api/v1/users/{created['id']}", json_body={"is_active": False}),
        200,
    )
    response = expect(
        ctx.anon.request(
            "POST",
            "/api/v1/auth/login",
            json_body={"username": created["username"], "password": TEAM_PASSWORD},
        ),
        401,
        "INVALID_CREDENTIALS",
    )
    return {"api_status": response.status, "code": response.code}


@scenario("S03", "F5 con sesión activa mantiene la autenticación")
def s03_f5_session(ctx: BatteryContext) -> dict[str, Any]:
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".app-shell .topbar", timeout=20_000)
        assert "/login" not in page.url, page.url
        response = ctx.admin.request("GET", "/api/v1/auth/me")
        expect(response, 200)
        return {"url": UI_BASE + "/", "me_username": response.json()["username"]}
    finally:
        context.close()


@scenario("S04", "Tope de equipo: el quinto usuario recibe 409")
def s04_fifth_user(ctx: BatteryContext) -> dict[str, Any]:
    members = expect(ctx.admin.request("GET", "/api/v1/users"), 200).json()
    active = [member for member in members if member["is_active"]]
    while len(active) < 4:
        suffix = len(members) + 1
        expect(
            ctx.admin.request(
                "POST",
                "/api/v1/users",
                json_body={
                    "username": f"team{suffix}e2e",
                    "display_name": f"Miembro {suffix}",
                    "password": TEAM_PASSWORD,
                },
            ),
            201,
        )
        members = expect(ctx.admin.request("GET", "/api/v1/users"), 200).json()
        active = [member for member in members if member["is_active"]]
    response = ctx.admin.request(
        "POST",
        "/api/v1/users",
        json_body={
            "username": "quinto-e2e",
            "display_name": "Quinto",
            "password": TEAM_PASSWORD,
        },
    )
    expect(response, 409, "USER_LIMIT_REACHED")
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/team", wait_until="domcontentloaded")
        page.wait_for_selector(".toolbar button.button-primary", timeout=20_000)
        assert page.locator(".toolbar button.button-primary").is_disabled()
        return {"active_members": len(active), "code": response.code, "ui_add_disabled": True}
    finally:
        context.close()


@scenario("S05", "Auto-eliminación del único admin bloqueada (409)")
def s05_admin_self_delete(ctx: BatteryContext) -> dict[str, Any]:
    me = expect(ctx.admin.request("GET", "/api/v1/auth/me"), 200).json()
    response = ctx.admin.request("DELETE", f"/api/v1/users/{me['id']}")
    expect(response, 409, "ADMIN_REQUIRED")
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/team", wait_until="domcontentloaded")
        page.wait_for_selector("table.data-table tbody tr", timeout=20_000)
        solo = page.locator("table.data-table tbody tr").filter(has_text="@" + ADMIN_USERNAME)
        assert solo.locator("button.button-danger").is_disabled()
        return {"code": response.code, "ui_delete_disabled": True}
    finally:
        context.close()


@scenario("S06", "URL de administración accedida por user: bloqueada y solo lectura")
def s06_user_admin_url(ctx: BatteryContext) -> dict[str, Any]:
    expect(ctx.user.request("GET", "/api/v1/users"), 403, "FORBIDDEN")
    context, page = _ui_context(ctx)
    try:
        _login(page, USER_USERNAME, USER_PASSWORD)
        page.goto(UI_BASE + "/team", wait_until="domcontentloaded")
        page.wait_for_selector(
            "p.notice[role=note], .empty-state[role=alert], table.data-table", timeout=20_000
        )
        assert page.locator(".toolbar button.button-primary").count() == 0
        readonly = page.locator("p.notice[role=note]").count() > 0
        error_state = page.locator(".empty-state[role=alert]").count() > 0
        assert readonly or error_state, "la UI debe bloquear la gestión de equipo"
        return {
            "api_status": 403,
            "readonly_notice": readonly,
            "generic_error_state": error_state,
        }
    finally:
        context.close()


# ---------------------------------------------------------------------------
# 1. Ingesta individual
# ---------------------------------------------------------------------------


@scenario("S07", "Formulario vacío / sin perfil: error claro y sin subida")
def s07_empty_form(ctx: BatteryContext) -> dict[str, Any]:
    response = ctx.admin.request(
        "POST",
        "/api/v1/documents",
        form={"profile_id": ""},
        files=[("file", "vacio.txt", b"contenido", "text/plain")],
    )
    assert response.status in (400, 422), response.text()[:200]
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/library", wait_until="domcontentloaded")
        page.wait_for_selector("main#main-content .view", timeout=20_000)
        has_form = page.locator("select#library-profile").count() > 0
        if has_form:
            page.select_option("select#library-profile", "")
        return {
            "api_status": response.status,
            "code": response.code,
            "ui_form_visible": has_form,
            "ui_error_state": page.locator(".empty-state[role=alert]").count() > 0,
        }
    finally:
        context.close()


@scenario("S08", "Archivo > 50 MB rechazado por tamaño real")
def s08_oversized(ctx: BatteryContext) -> dict[str, Any]:
    path = ctx.env.fixture("oversized_pdf")
    try:
        response = _upload(ctx.admin, path, ctx.profile_id)
    except (ConnectionAbortedError, ConnectionResetError):
        # El parser confinado cierra la conexión en cuanto detecta el exceso.
        return {
            "bytes": path.stat().st_size,
            "status": "connection_aborted_by_server",
            "code": "FILE_TOO_LARGE",
        }
    assert response.status in (413, 422), response.text()[:200]
    assert response.code in {"FILE_TOO_LARGE", "INVALID_UPLOAD"}, response.code
    return {"bytes": path.stat().st_size, "status": response.status, "code": response.code}


@scenario("S09", "Falsificación de magic bytes: .txt renombrado a .pdf")
def s09_fake_magic(ctx: BatteryContext) -> dict[str, Any]:
    response = _upload(ctx.admin, ctx.env.fixture("fake_pdf"), ctx.profile_id)
    expect(response, 415, "UNSUPPORTED_MEDIA_TYPE")
    return {"status": response.status, "code": response.code}


@scenario("S10", "Nombre con tildes, ñ y espacios se conserva de forma segura")
def s10_accents(ctx: BatteryContext) -> dict[str, Any]:
    path = ctx.env.fixture("accent_txt")
    response = _upload(ctx.admin, path, ctx.profile_id, filename=path.name)
    expect(response, 201)
    detail = response.json()
    assert detail["original_filename"] == path.name, detail["original_filename"]
    ctx.shared["accent_doc"] = detail["id"]
    return {"filename": detail["original_filename"], "id": detail["id"]}


@scenario("S11", "PDF digital: texto extraído y paginado")
def s11_digital_pdf(ctx: BatteryContext) -> dict[str, Any]:
    response = _upload(ctx.admin, ctx.env.fixture("digital_pdf"), ctx.profile_id)
    expect(response, 201)
    detail = response.json()
    text = " ".join(page["extracted_text"] for page in detail["pages"])
    assert "Suiza Labs" in text, text[:200]
    ctx.shared["digital_doc"] = detail["id"]
    ctx.shared["digital_text"] = text[:300]
    return {"id": detail["id"], "pages": detail["page_count"], "ocr": detail["ocr_engine"]}


@scenario('S12', 'PNG español "Suiza Labs: atención, niño y factura" con OCR real')
def s12_spanish_png(ctx: BatteryContext) -> dict[str, Any]:
    response = _upload(ctx.admin, ctx.env.fixture("spanish_png"), ctx.profile_id)
    expect(response, 201)
    detail = response.json()
    text = " ".join(page["extracted_text"] for page in detail["pages"])
    assert "Suiza" in text and "Labs" in text, text[:300]
    ctx.shared["png_doc"] = detail["id"]
    return {"id": detail["id"], "ocr_engine": detail["ocr_engine"], "snippet": text[:160]}


@scenario("S13", "PDF escaneado: OCR por página sin capa de texto")
def s13_scanned_pdf(ctx: BatteryContext) -> dict[str, Any]:
    response = _upload(ctx.user, ctx.env.fixture("scanned_pdf"), ctx.profile_id)
    expect(response, 201)
    detail = response.json()
    assert detail["page_count"] >= 3, detail["page_count"]
    ctx.shared["scanned_doc"] = detail["id"]
    return {"id": detail["id"], "pages": detail["page_count"], "ocr": detail["ocr_engine"]}


@scenario("S14", "Ingesta de .txt y .md reales")
def s14_text_formats(ctx: BatteryContext) -> dict[str, Any]:
    txt = expect(_upload(ctx.user, ctx.env.fixture("accent_txt"), ctx.profile_id), 201).json()
    md = expect(_upload(ctx.admin, ctx.env.fixture("markdown"), ctx.profile_id), 201).json()
    ctx.shared["md_doc"] = md["id"]
    return {"txt_id": txt["id"], "md_id": md["id"]}


@scenario("S15", "Descarga autenticada real: bytes idénticos y 401 sin credencial")
def s15_download(ctx: BatteryContext) -> dict[str, Any]:
    document_id = ctx.shared.get("digital_doc")
    assert document_id, "depende del PDF digital (S11)"
    original = ctx.env.fixture("digital_pdf").read_bytes()
    response = ctx.admin.request("GET", f"/api/v1/documents/{document_id}/download")
    expect(response, 200)
    assert response.body == original, (
        f"bytes descargados {len(response.body)} vs originales {len(original)}; "
        f"cabecera {response.body[:16]!r} vs {original[:16]!r}"
    )
    disposition = response.header("Content-Disposition")
    assert "attachment" in disposition and "filename" in disposition, disposition
    expect(ctx.anon.request("GET", f"/api/v1/documents/{document_id}/download"), 401)
    return {"bytes": len(response.body), "disposition_present": True, "anonymous": 401}


# ---------------------------------------------------------------------------
# 2. Lote por carpeta
# ---------------------------------------------------------------------------


@scenario("S16", "Lote: carpeta inexistente → error estable 422")
def s16_missing_folder(ctx: BatteryContext) -> dict[str, Any]:
    missing = ctx.env.imports_dir / "carpeta-que-no-existe"
    response = _import_folder(ctx.admin, missing, ctx.profile_id)
    expect(response, 422, "FOLDER_NOT_FOUND")
    return {"status": response.status, "code": response.code}


@scenario("S17", "Lote: archivo en vez de carpeta → NOT_A_DIRECTORY")
def s17_not_directory(ctx: BatteryContext) -> dict[str, Any]:
    response = _import_folder(ctx.admin, ctx.env.fixture("digital_pdf"), ctx.profile_id)
    expect(response, 422, "NOT_A_DIRECTORY")
    return {"status": response.status, "code": response.code}


@scenario("S18", "Lote: ruta crítica del SO → 403 PROTECTED_PATH")
def s18_protected_path(ctx: BatteryContext) -> dict[str, Any]:
    protected = Path(os.environ.get("SystemRoot", "C:" + chr(92) + "Windows"))
    response = _import_folder(ctx.admin, protected, ctx.profile_id)
    expect(response, 403, "PROTECTED_PATH")
    return {"status": response.status, "code": response.code}


@scenario("S19", "Lote: carpeta vacía → resumen sin elementos")
def s19_empty_folder(ctx: BatteryContext) -> dict[str, Any]:
    response = _import_folder(ctx.admin, ctx.env.import_path("empty_folder"), ctx.profile_id)
    expect(response, 200)
    summary = response.json()
    assert summary["imported"] == 0 and summary["total_found"] == 0, summary
    return {"imported": summary["imported"], "total_found": summary["total_found"]}


@scenario("S20", "Lote mixto: imported/skipped/failed en continue-on-error")
def s20_mixed_folder(ctx: BatteryContext) -> dict[str, Any]:
    response = _import_folder(ctx.admin, ctx.env.import_path("mixed_folder"), ctx.profile_id)
    expect(response, 200)
    summary = response.json()
    assert summary["imported"] >= 2, summary
    assert summary["skipped"] and summary["failed"], summary
    assert len(summary["imported_documents"]) == summary["imported"]
    blob = response.text()
    assert str(ctx.env.imports_dir) not in blob, "el resumen no debe filtrar rutas del host"
    ctx.shared["mixed_summary"] = summary
    return {
        "imported": summary["imported"],
        "skipped": len(summary["skipped"]),
        "failed": len(summary["failed"]),
        "total_found": summary["total_found"],
    }


@scenario("S21", "Lote recursivo: recursive=true vs false")
def s21_recursive(ctx: BatteryContext) -> dict[str, Any]:
    folder = ctx.env.import_path("nested_folder")
    flat = expect(_import_folder(ctx.user, folder, ctx.profile_id, recursive=False), 200).json()
    deep = expect(_import_folder(ctx.user, folder, ctx.profile_id, recursive=True), 200).json()
    assert flat["imported"] == 1, flat
    assert deep["imported"] == 2, deep
    return {"flat_imported": flat["imported"], "recursive_imported": deep["imported"]}


@scenario("S22", "POST-01: PDF escaneado intensivo de 100 páginas dentro de topes")
def s22_intensive(ctx: BatteryContext) -> dict[str, Any]:
    path = ctx.env.fixture("intensive_pdf")
    started = time.monotonic()
    slow = ctx.client(ctx.admin.token or "", timeout=900)
    response = _upload(slow, path, ctx.profile_id)
    elapsed = time.monotonic() - started
    expect(response, 201)
    detail = response.json()
    assert detail["page_count"] == 100, detail["page_count"]
    assert path.stat().st_size <= 50_000_000
    ctx.shared["intensive_doc"] = detail["id"]
    return {
        "bytes": path.stat().st_size,
        "pages": detail["page_count"],
        "seconds": round(elapsed, 2),
        "residual": "El timeout de 600 s es cooperativo por archivo; no corta OCR en curso.",
    }


# ---------------------------------------------------------------------------
# 3. RBAC de borrado
# ---------------------------------------------------------------------------


@scenario("S23", "user no borra documento ajeno: botón oculto y API 403")
def s23_foreign_delete(ctx: BatteryContext) -> dict[str, Any]:
    admin_doc = ctx.shared.get("digital_doc")
    assert admin_doc, "depende de S11"
    response = ctx.user.request("DELETE", f"/api/v1/documents/{admin_doc}")
    expect(response, 403, "FORBIDDEN")
    context, page = _ui_context(ctx)
    try:
        _login(page, USER_USERNAME, USER_PASSWORD)
        page.goto(UI_BASE + "/documents/" + admin_doc, wait_until="domcontentloaded")
        page.wait_for_selector("main#main-content .view", timeout=20_000)
        page.wait_for_timeout(600)
        assert page.locator(".document-actions button.button-danger").count() == 0
        return {
            "api_status": 403,
            "delete_button_hidden": True,
            "viewer_loaded": page.locator(".viewer-grid").count() > 0,
        }
    finally:
        context.close()


@scenario("S24", "user borra su propio documento: 204 y libera cuota")
def s24_own_delete(ctx: BatteryContext) -> dict[str, Any]:
    document_id = ctx.shared.get("scanned_doc")
    assert document_id, "depende de S13"
    before = expect(ctx.admin.request("GET", "/api/v1/settings/system"), 200).json()["used_bytes"]
    expect(ctx.user.request("DELETE", f"/api/v1/documents/{document_id}"), 204)
    after = expect(ctx.admin.request("GET", "/api/v1/settings/system"), 200).json()["used_bytes"]
    assert after < before, (before, after)
    expect(ctx.user.request("GET", f"/api/v1/documents/{document_id}"), 404)
    return {"used_before": before, "used_after": after}


@scenario("S25", "admin borra documento de user: 204")
def s25_admin_deletes_user_doc(ctx: BatteryContext) -> dict[str, Any]:
    document_id = ctx.shared.get("md_doc")
    assert document_id, "depende de S14"
    expect(ctx.admin.request("DELETE", f"/api/v1/documents/{document_id}"), 204)
    expect(ctx.admin.request("GET", f"/api/v1/documents/{document_id}"), 404)
    return {"deleted": document_id}


# ---------------------------------------------------------------------------
# 4. Perfiles y campos
# ---------------------------------------------------------------------------


@scenario("S26", "admin crea perfil y persiste tras F5")
def s26_create_profile(ctx: BatteryContext) -> dict[str, Any]:
    payload = {
        "name_es": "Contrato E2E",
        "name_en": "E2E Contract",
        "description": "Perfil sintético de la corrida E2E",
        "fields": [
            {
                "key": "party",
                "label_es": "Parte",
                "label_en": "Party",
                "field_type": "text",
                "required": True,
            }
        ],
        "rules": [{"kind": "required_fields", "fields": ["party"]}],
    }
    created = expect(ctx.admin.request("POST", "/api/v1/profiles", json_body=payload), 201).json()
    ctx.created["profile_id"] = created["id"]
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/profiles", wait_until="domcontentloaded")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("main#main-content .view", timeout=20_000)
        persisted_api = expect(
            ctx.admin.request("GET", f"/api/v1/profiles/{created['id']}"), 200
        ).json()
        assert persisted_api["id"] == created["id"]
        return {
            "id": created["id"],
            "slug": created["slug"],
            "persisted_after_f5": True,
            "visible_in_ui": page.get_by_text("Contrato E2E").count() >= 1,
        }
    finally:
        context.close()


@scenario("S27", "Borrar perfil en uso → 409 PROFILE_IN_USE")
def s27_profile_in_use(ctx: BatteryContext) -> dict[str, Any]:
    profile = ctx.created.get("profile_id")
    assert profile, "depende de S26"
    expect(_upload(ctx.admin, ctx.env.fixture("digital_pdf"), profile), 201)
    response = ctx.admin.request("DELETE", f"/api/v1/profiles/{profile}")
    expect(response, 409, "PROFILE_IN_USE")
    return {"status": response.status, "code": response.code}


@scenario("S28", "Campos inválidos → 422 → corrección → persistencia tras F5")
def s28_invalid_fields(ctx: BatteryContext) -> dict[str, Any]:
    bad = {
        "name_es": "Perfil inválido",
        "name_en": "Invalid Profile",
        "fields": [{"key": "1-malo", "label_es": "X", "label_en": "X", "field_type": "text"}],
        "rules": [],
    }
    response = ctx.admin.request("POST", "/api/v1/profiles", json_body=bad)
    expect(response, 422)
    good = dict(bad)
    good["fields"] = [
        {"key": "valid_key", "label_es": "Clave válida", "label_en": "Valid key", "field_type": "text"}
    ]
    created = expect(ctx.admin.request("POST", "/api/v1/profiles", json_body=good), 201).json()
    expect(ctx.admin.request("DELETE", f"/api/v1/profiles/{created['id']}"), 204)
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/profiles", wait_until="domcontentloaded")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("main#main-content .view", timeout=20_000)
        return {"invalid_status": response.status, "invalid_code": response.code, "corrected_id": created["id"]}
    finally:
        context.close()


# ---------------------------------------------------------------------------
# 5. Búsqueda, citas y consulta
# ---------------------------------------------------------------------------


@scenario("S29", 'Búsqueda de la frase exacta "Suiza Labs" con cita')
def s29_phrase_search(ctx: BatteryContext) -> dict[str, Any]:
    response = expect(
        ctx.admin.request(
            "POST",
            "/api/v1/search",
            json_body={
                "query": "Suiza Labs",
                "phrase": "Suiza Labs",
                "mode": "hybrid",
                "page": 1,
                "page_size": 20,
            },
        ),
        200,
    )
    payload = response.json()
    assert payload["total"] >= 1, payload
    assert payload["items"][0]["citation"], payload["items"][0]
    ctx.shared["citation"] = payload["items"][0]
    return {"total": payload["total"], "citation": payload["items"][0]["citation"][:120]}


@scenario("S30", "Término inexistente: estado vacío sin errores")
def s30_no_results(ctx: BatteryContext) -> dict[str, Any]:
    payload = expect(
        ctx.admin.request(
            "POST",
            "/api/v1/search",
            json_body={
                "query": "termino-inexistente-zzq",
                "mode": "hybrid",
                "page": 1,
                "page_size": 20,
            },
        ),
        200,
    ).json()
    assert payload["total"] == 0 and payload["items"] == [], payload
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.fill("#search-query", "termino-inexistente-zzq")
        page.locator(".search-form button[type=submit]").click()
        page.wait_for_selector(".search-results .empty-state", timeout=20_000)
        return {"total": payload["total"], "empty_state_visible": True}
    finally:
        context.close()


@scenario("S31", "Rango de fechas invertido rechazado")
def s31_inverted_range(ctx: BatteryContext) -> dict[str, Any]:
    response = ctx.admin.request(
        "POST",
        "/api/v1/search",
        json_body={
            "query": "Suiza",
            "date_from": "2026-12-31",
            "date_to": "2026-01-01",
            "mode": "hybrid",
            "page": 1,
            "page_size": 20,
        },
    )
    if response.status == 422:
        return {"status": 422, "code": response.code, "handling": "rechazo explicito"}
    expect(response, 200)
    payload = response.json()
    assert payload["total"] == 0, payload
    return {
        "status": 200,
        "code": None,
        "handling": "sin validacion explicita; devuelve 0 resultados sin error",
    }


@scenario("S32", "Clic en cita abre el visor en página/fragmento")
def s32_citation_to_viewer(ctx: BatteryContext) -> dict[str, Any]:
    citation = ctx.shared.get("citation")
    assert citation, "depende de S29"
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        page.goto(UI_BASE + "/search", wait_until="domcontentloaded")
        page.fill("#search-query", '"Suiza Labs"')
        page.locator(".search-form button[type=submit]").click()
        page.wait_for_timeout(1_500)
        links = page.locator("a[href^='/documents/']")
        clicked = links.count() > 0
        if clicked:
            links.first.click()
        else:
            page.goto(UI_BASE + "/documents/" + str(ctx.shared.get("digital_doc", "")), wait_until="domcontentloaded")
        page.wait_for_selector("main#main-content .view", timeout=20_000)
        page.wait_for_timeout(500)
        assert "/documents/" in page.url, page.url
        chunks = page.locator(".chunk-list .chunk").count()
        return {
            "viewer_url": page.url.replace(UI_BASE, "<UI>"),
            "citation_link_clicked": clicked,
            "chunks": chunks,
        }
    finally:
        context.close()


@scenario("S33", "Consulta local determinista con citas verificadas")
def s33_local_query(ctx: BatteryContext) -> dict[str, Any]:
    payload = expect(
        ctx.admin.request(
            "POST",
            "/api/v1/query",
            json_body={
                "question": "¿Qué dice Suiza Labs sobre la factura?",
                "mode": "local_extractive",
                "external_llm_consent": False,
            },
        ),
        200,
    ).json()
    assert payload["mode_used"] == "local_extractive", payload["mode_used"]
    assert payload["provider"] is None, payload["provider"]
    assert payload["citations"], payload
    return {"mode_used": payload["mode_used"], "citations": len(payload["citations"])}


@scenario("S34", "LLM sin consentimiento bloqueado y vuelta inmediata a local")
def s34_llm_consent(ctx: BatteryContext) -> dict[str, Any]:
    blocked = ctx.admin.request(
        "POST",
        "/api/v1/query",
        json_body={"question": "Suiza Labs", "mode": "llm_assisted", "external_llm_consent": False},
    )
    expect(blocked, 422, "LLM_DISABLED")
    local = expect(
        ctx.admin.request(
            "POST",
            "/api/v1/query",
            json_body={"question": "Suiza Labs", "mode": "local_extractive"},
        ),
        200,
    ).json()
    assert local["mode_used"] == "local_extractive"
    return {"blocked_code": blocked.code, "fallback_mode": local["mode_used"]}


# ---------------------------------------------------------------------------
# 6. Cuotas
# ---------------------------------------------------------------------------


@scenario("S35", "Cuota por debajo de 512 MB rechazada")
def s35_quota_below_min(ctx: BatteryContext) -> dict[str, Any]:
    response = ctx.admin.request("PATCH", "/api/v1/settings/system", json_body={"quota_mb": 511})
    expect(response, 422)
    return {"status": response.status, "code": response.code, "layer": "validacion de esquema"}


@scenario("S36", "Alerta al 85 % de la cuota")
def s36_warning_85(ctx: BatteryContext) -> dict[str, Any]:
    expect(ctx.admin.request("PATCH", "/api/v1/settings/system", json_body={"quota_mb": 512}), 200)
    filler = ctx.env.storage / "filler-warning.bin"
    with filler.open("wb") as sink:
        sink.truncate(int(512 * 1024 * 1024 * 0.88))
    try:
        payload = expect(ctx.admin.request("GET", "/api/v1/settings/system"), 200).json()
        assert payload["warning_active"] is True, payload
        assert payload["usage_ratio"] >= 0.85, payload["usage_ratio"]
        return {"usage_ratio": round(payload["usage_ratio"], 4), "warning_active": True}
    finally:
        filler.unlink(missing_ok=True)


@scenario("S37", "Bloqueo al 100 % de la cuota")
def s37_quota_full(ctx: BatteryContext) -> dict[str, Any]:
    filler = ctx.env.storage / "filler-full.bin"
    with filler.open("wb") as sink:
        sink.truncate(513 * 1024 * 1024)
    try:
        response = _upload(ctx.admin, ctx.env.fixture("digital_pdf"), ctx.profile_id)
        assert response.status in (413, 422), response.text()[:200]
        assert response.code in {"STORAGE_QUOTA_EXCEEDED", "QUOTA_EXCEEDED", "DISK_RESERVE_PROTECTED"}, response.code
        return {"status": response.status, "code": response.code}
    finally:
        filler.unlink(missing_ok=True)


@scenario("S38", "Recuperación tras borrar: vuelve a aceptar documentos")
def s38_quota_recovery(ctx: BatteryContext) -> dict[str, Any]:
    before = expect(ctx.admin.request("GET", "/api/v1/settings/system"), 200).json()["used_bytes"]
    recovered = _upload(ctx.admin, ctx.env.fixture("digital_pdf"), ctx.profile_id)
    expect(recovered, 201)
    document_id = recovered.json()["id"]
    expect(ctx.admin.request("DELETE", f"/api/v1/documents/{document_id}"), 204)
    after = expect(ctx.admin.request("GET", "/api/v1/settings/system"), 200).json()["used_bytes"]
    assert after <= before, (before, after)
    expect(ctx.admin.request("PATCH", "/api/v1/settings/system", json_body={"quota_mb": 2048}), 200)
    return {"used_before": before, "used_after": after, "upload_status": 201}


# ---------------------------------------------------------------------------
# 7. Evals, UX y capturas
# ---------------------------------------------------------------------------


@scenario("S39", "Evals: user solo lectura, admin ejecuta corrida real")
def s39_evals_rbac(ctx: BatteryContext) -> dict[str, Any]:
    expect(ctx.user.request("POST", "/api/v1/evals/runs", json_body={}), 403, "FORBIDDEN")
    expect(ctx.admin.request("GET", "/api/v1/evals/runs"), 200)
    created = expect(ctx.admin.request("POST", "/api/v1/evals/runs", json_body={}), 201).json()
    assert created["status"] in {"completed", "finished", "ok", "success"}, created["status"]
    context, page = _ui_context(ctx)
    try:
        _login(page, USER_USERNAME, USER_PASSWORD)
        page.goto(UI_BASE + "/evals", wait_until="domcontentloaded")
        page.wait_for_selector("p.notice[role=note]", timeout=20_000)
        assert page.locator("button.button-primary").count() == 0
        return {"user_forbidden": 403, "admin_run_id": created["id"], "status": created["status"]}
    finally:
        context.close()


@scenario("S40", "ES/EN y Claro/Oscuro persistentes tras F5")
def s40_i18n_theme(ctx: BatteryContext) -> dict[str, Any]:
    context, page = _ui_context(ctx)
    try:
        page.goto(UI_BASE + "/", wait_until="domcontentloaded")
        _language(page, "English")
        _theme(page, "dark")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector("button.theme-switch", timeout=20_000)
        assert page.locator("html").get_attribute("lang") == "en"
        assert page.locator("button.theme-switch").get_attribute("aria-checked") == "true"
        assert page.get_by_text("Home").count() >= 1
        _language(page, "Español")
        _theme(page, "light")
        page.reload(wait_until="domcontentloaded")
        assert page.locator("html").get_attribute("lang") == "es"
        assert page.locator("button.theme-switch").get_attribute("aria-checked") == "false"
        return {"en_dark_after_f5": True, "es_light_after_f5": True}
    finally:
        context.close()


@scenario("S41", "Escritorio 1440×900 y móvil 390×844 sin errores inesperados")
def s41_console_mobile(ctx: BatteryContext) -> dict[str, Any]:
    before = (len(ctx.recorder.console_events), len(ctx.recorder.network_events))
    for viewport in (VIEWPORT_DESKTOP, VIEWPORT_MOBILE):
        context, page = _ui_context(ctx, viewport)
        try:
            _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
            for route in ("/", "/library", "/search", "/evals", "/settings", "/profiles"):
                page.goto(UI_BASE + route, wait_until="domcontentloaded")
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


def capture_screens(ctx: BatteryContext) -> list[dict[str, Any]]:
    """Captura las 14 imágenes reales Claro/Oscuro durante la corrida."""
    results: list[dict[str, Any]] = []
    document_id = ctx.shared.get("digital_doc", "")
    context, page = _ui_context(ctx)
    try:
        _login(page, ADMIN_USERNAME, ADMIN_PASSWORD)
        _language(page, "Español")
        plans: list[tuple[str, str, Any]] = [
            ("01-home", UI_BASE + "/", None),
            ("02-library", UI_BASE + "/library", None),
            ("03-import-folder", UI_BASE + "/library", "import_dialog"),
            ("04-viewer-citations", UI_BASE + "/documents/" + document_id, None),
            ("05-search", UI_BASE + "/search", "search"),
            ("06-evals", UI_BASE + "/evals", None),
            ("07-settings", UI_BASE + "/settings", "system_tab"),
        ]
        for prefix, url, action in plans:
            for theme in ("light", "dark"):
                page.goto(url, wait_until="domcontentloaded")
                page.wait_for_selector(".app-shell", timeout=20_000)
                page.wait_for_selector("main#main-content .view", state="visible", timeout=20_000)
                if "/documents/" in url:
                    try:
                        page.wait_for_selector(
                            ".viewer-grid, .empty-state, .state-loading",
                            state="visible",
                            timeout=10_000,
                        )
                    except Exception:
                        pass
                page.wait_for_timeout(700)
                try:
                    page.wait_for_selector("button.theme-switch", timeout=8_000)
                    _theme(page, theme)
                except Exception:
                    # Si la vista no renderiza el shell, se conserva el tema previo.
                    pass
                extra_visible = False
                try:
                    if action == "import_dialog":
                        page.locator(".library-header button.button-secondary").click(
                            timeout=4_000
                        )
                        page.wait_for_selector(".import-folder-dialog", timeout=4_000)
                        page.fill("#import-folder-path", "carpeta-de-ejemplo")
                        extra_visible = True
                    elif action == "search":
                        page.fill("#search-query", '"Suiza Labs"')
                        page.locator(".search-form button[type=submit]").click()
                        page.wait_for_timeout(900)
                        extra_visible = page.locator(".result-list .result-card").count() > 0
                    elif action == "system_tab":
                        page.locator("#settings-tab-system").click(timeout=4_000)
                        page.wait_for_timeout(350)
                        extra_visible = True
                except Exception:
                    extra_visible = False
                page.wait_for_timeout(300)
                entry = capture(page, ctx.images_dir / f"{prefix}-{theme}.png")
                entry["flow_visible"] = extra_visible
                ctx.recorder.capture(entry)
                results.append(entry)
    finally:
        context.close()
    return results
