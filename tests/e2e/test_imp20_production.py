"""IMP20-T03 E2E dedicado: producción local en :8000, empaquetador y actualización ZIP.

Datos 100 % sintéticos. Cada prueba usa un workdir aislado bajo ``tests/.tmp``
(``temporary/`` nunca se toca) y arranca/detiene su propio Uvicorn real en
``127.0.0.1:8000`` con teardown garantizado. Sin mocks ni ``page.route``.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from playwright.sync_api import sync_playwright

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_HERE / "support"))

from api import ApiClient, expect
from constants import (
    ADMIN_PASSWORD,
    ADMIN_USERNAME,
    AUTH_SECRET,
    BROWSER_CHANNEL,
    USER_PASSWORD,
    USER_USERNAME,
)
from runtime import (
    PROJECT_ROOT,
    _http_ok,
    _port_is_free,
    _terminate,
    _wait_until,
)

PROD_PORT = int(os.environ.get("DOCLENZ_E2E_PROD_PORT", "8000"))
PROD_ORIGIN = f"http://127.0.0.1:{PROD_PORT}"
PROD_LOCALHOST = f"http://localhost:{PROD_PORT}"
API_BASE = PROD_ORIGIN + "/api/v1"
FOREIGN_ORIGIN = "http://origen-ajeno.invalid"
EVIDENCE_DIR = (
    Path(os.environ["DOCLENZ_IMP20_EVIDENCE_DIR"]).resolve()
    if os.environ.get("DOCLENZ_IMP20_EVIDENCE_DIR")
    else None
)
EVIDENCE_PREFIX = os.environ.get("DOCLENZ_IMP20_EVIDENCE_PREFIX", "IMP20-T03-tester")

_EXACT_WHITELIST = frozenset(
    {
        "VERSION",
        "backend/alembic.ini",
        "backend/pyproject.toml",
        "backend/uv.lock",
        ".env.example",
    }
)
_PREFIX_WHITELIST = (
    "backend/app/",
    "backend/alembic/",
    "frontend/dist/",
    "tools/dist/",
)
# Bajo `tools/dist/` estos archivos solo viven en el instalador exterior o en
# desarrollo local; nunca deben aparecer en el payload de actualizacion.
_EXCLUDED_UPDATE_DIST = frozenset(
    {
        "tools/dist/generar-release.bat",
        "tools/dist/instalar-doclenz.bat",
        "tools/dist/install-doclenz.ps1",
    }
)
_PROHIBITED_SEGMENTS = frozenset(
    {
        "data",
        ".backups",
        ".git",
        ".venv",
        "node_modules",
        "tests",
        "reports",
        "temporary",
        ".agents",
        ".pi",
        "imp",
        "imp2",
    }
)


def _make_workdir(label: str) -> Path:
    root = PROJECT_ROOT / "tests" / ".tmp" / f"imp20-{label}-{uuid4().hex[:12]}"
    root.mkdir(parents=True, exist_ok=False)
    return root


def _cleanup_workdir(root: Path) -> None:
    shutil.rmtree(root, ignore_errors=True)
    assert not root.exists(), f"workdir not removed: {root.name}"


def _write_evidence_json(name: str, payload: dict[str, Any]) -> None:
    if EVIDENCE_DIR is None:
        return
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    (EVIDENCE_DIR / name).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _screenshot(page: Any, filename: str, *, full_page: bool = False) -> dict[str, Any]:
    result: dict[str, Any] = {"file": filename, "captured": False}
    if EVIDENCE_DIR is None:
        return result
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    destination = EVIDENCE_DIR / filename
    page.screenshot(path=str(destination), full_page=full_page, animations="disabled")
    size = destination.stat().st_size
    assert size >= 2500, (filename, size)
    result = {"file": filename, "bytes": size, "captured": True}
    return result


def _raw_http(
    method: str,
    path: str,
    *,
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
) -> tuple[int, dict[str, str], bytes]:
    connection = http.client.HTTPConnection("127.0.0.1", PROD_PORT, timeout=30)
    try:
        connection.putrequest(method, path, skip_accept_encoding=True)
        for key, value in (headers or {}).items():
            connection.putheader(key, value)
        if body is not None:
            connection.putheader("Content-Length", str(len(body)))
        connection.endheaders(body)
        response = connection.getresponse()
        data = response.read()
        response_headers = {key.lower(): value for key, value in response.getheaders()}
        return response.status, response_headers, data
    finally:
        connection.close()


def _server_log_tail(log_path: Path | None) -> str:
    if log_path is None or not log_path.exists():
        return ""
    return log_path.read_text(encoding="utf-8", errors="replace")[-2500:]


def _start_production_server(
    workdir: Path,
    *,
    app_root: Path,
    db_file: Path,
    storage: Path,
    frontend_dist: Path,
) -> tuple[subprocess.Popen[Any], Path]:
    if not _port_is_free(PROD_PORT):
        raise RuntimeError(f"port {PROD_PORT} is already in use; refusing to start")
    env = os.environ.copy()
    env.update(
        {
            "DOCLENZ_ENV": "production",
            "DOCLENZ_DB_BACKEND": "sqlite",
            "DOCLENZ_DB_URL": "sqlite+pysqlite:///" + db_file.as_posix(),
            "DOCLENZ_AUTH_SECRET": AUTH_SECRET,
            "DOCLENZ_STORAGE_PATH": str(storage),
            "DOCLENZ_STORAGE_QUOTA_MB": "2048",
            "DOCLENZ_FRONTEND_DIST": str(frontend_dist),
            "DOCLENZ_APP_ROOT": str(app_root),
            "DOCLENZ_CORS_ALLOWED_ORIGINS": PROD_ORIGIN + "," + PROD_LOCALHOST,
            "DOCLENZ_MANAGED_RESTART": "0",
            "LLM_ENABLED": "false",
            "LLM_PROVIDER": "disabled",
        }
    )
    log_path = workdir / "backend.log"
    with log_path.open("wb") as sink:
        process = subprocess.Popen(
            [
                "uv",
                "run",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(PROD_PORT),
            ],
            cwd=PROJECT_ROOT / "backend",
            env=env,
            stdout=sink,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
        )

    def ready() -> bool:
        if process.poll() is not None:
            raise RuntimeError("uvicorn production exited early: " + _server_log_tail(log_path))
        return _http_ok(API_BASE + "/health", '"status":"ok"')

    _wait_until(ready, 120, "production backend /health")
    return process, log_path


def _stop_production_server(process: subprocess.Popen[Any] | None) -> str:
    if process is not None:
        _terminate(process)
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline and not _port_is_free(PROD_PORT):
        time.sleep(0.2)
    assert _port_is_free(PROD_PORT), f"port {PROD_PORT} still listening after teardown"
    return f"port {PROD_PORT}: 0 listeners"


def _provision(
    workdir: Path,
    *,
    storage: Path,
    db_file: Path,
) -> tuple[dict[str, Any], Path]:
    provision_workdir = workdir / "provision"
    env = os.environ.copy()
    env.update(
        {
            "DOCLENZ_E2E_ADMIN_PASSWORD": ADMIN_PASSWORD,
            "DOCLENZ_E2E_USER_PASSWORD": USER_PASSWORD,
        }
    )
    result = subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(PROJECT_ROOT / "backend"),
            "python",
            str(PROJECT_ROOT / "tests" / "e2e" / "support" / "provision.py"),
            "--project-root",
            str(PROJECT_ROOT),
            "--workdir",
            str(provision_workdir),
            "--storage",
            str(storage),
            "--db-file",
            str(db_file),
        ],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    marker = "E2E_MANIFEST="
    line = next((item for item in result.stdout.splitlines() if item.startswith(marker)), None)
    assert line is not None, "provisioning produced no manifest"
    manifest = json.loads(line[len(marker) :])
    return manifest, provision_workdir / "fixtures"


def _tracked_page(browser: Any, viewport: dict[str, int] | None = None) -> tuple[Any, Any, dict[str, list[str]]]:
    context = browser.new_context(
        viewport=viewport or {"width": 1440, "height": 900},
        locale="es-ES",
        color_scheme="light",
    )
    page = context.new_page()
    events: dict[str, list[str]] = {
        "page_errors": [],
        "console_errors": [],
        "server_errors": [],
        "requests": [],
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

    page.on("console", on_console)
    page.on("response", on_response)
    page.on("request", lambda request: events["requests"].append(
        f"{request.method} {request.url}"
    ))
    return context, page, events


def _login_ui(page: Any, username: str, password: str) -> None:
    page.goto(PROD_ORIGIN + "/login", wait_until="domcontentloaded")
    page.wait_for_selector("footer.footer", timeout=30_000)
    page.fill("#login-username", username)
    page.fill("#login-password", password)
    page.locator(".login-form button[type=submit]").click()
    page.wait_for_url(PROD_ORIGIN + "/", timeout=30_000)
    page.wait_for_selector(".app-shell .topbar", timeout=30_000)


def _open_settings_system(page: Any) -> None:
    page.goto(PROD_ORIGIN + "/settings", wait_until="domcontentloaded")
    page.wait_for_selector(".app-shell .topbar", timeout=30_000)
    page.locator("#settings-tab-system").click()
    page.locator("#settings-panel-system").wait_for(state="visible", timeout=30_000)


def _set_theme(page: Any, wanted: str) -> None:
    switch = page.locator("button.theme-switch")
    current = "dark" if switch.get_attribute("aria-checked") == "true" else "light"
    if current != wanted:
        switch.click()
    page.wait_for_function(
        "(theme) => document.documentElement.getAttribute('data-theme') === theme",
        arg=wanted,
    )


def _set_language(page: Any, label: str, code: str) -> None:
    page.get_by_role("button", name=label, exact=True).click()
    page.wait_for_function(
        "(code) => document.documentElement.lang === code",
        arg=code,
    )


def _measure_overflow(page: Any) -> int:
    result = page.evaluate(
        """() => {
            const root = document.documentElement;
            const body = document.body;
            return Math.max(
                root.scrollWidth - root.clientWidth,
                body.scrollWidth - body.clientWidth,
            );
        }"""
    )
    return int(result)


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _build_release(output_dir: Path, version: str | None = None) -> dict[str, Any]:
    command = [
        "uv",
        "run",
        "--project",
        str(PROJECT_ROOT / "backend"),
        "python",
        str(PROJECT_ROOT / "tools" / "scripts" / "build-release.py"),
        "--skip-build",
        "--output-dir",
        str(output_dir),
    ]
    if version is not None:
        command.extend(["--version", version])
    result = subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert result.returncode == 0, (result.stdout, result.stderr)
    resolved = version or (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8").strip()
    update_zip = output_dir / f"doclenz-update-v{resolved}.zip"
    installer_zip = output_dir / f"doclenz-installer-v{resolved}.zip"
    assert update_zip.is_file(), result.stdout
    assert installer_zip.is_file(), result.stdout
    return {
        "version": resolved,
        "update_zip": update_zip,
        "installer_zip": installer_zip,
        "stdout": result.stdout.strip(),
    }


def _is_prohibited_entry(name: str) -> bool:
    lower = name.replace("\\", "/").lower()
    if lower == "manifest.json":
        return False
    if lower == "tools/dist/generar-release.bat":
        return True
    parts = lower.split("/")
    if any(part in _PROHIBITED_SEGMENTS for part in parts):
        return True
    if any(parts[index] == "docs" and parts[index + 1] == "sdd" for index in range(len(parts) - 1)):
        return True
    if any(part == ".env" or (part.startswith(".env.") and part != ".env.example") for part in parts):
        return True
    name_part = parts[-1]
    if name_part.endswith(".db") or ".sqlite" in lower:
        return True
    return "__pycache__" in parts or name_part.endswith((".pyc", ".pyo"))


def _is_whitelisted_update_path(name: str) -> bool:
    if name.replace("\\", "/").lower() in _EXCLUDED_UPDATE_DIST:
        return False
    if name in _EXACT_WHITELIST:
        return True
    return any(name.startswith(prefix) for prefix in _PREFIX_WHITELIST)


def _assert_no_host_paths_or_secrets(texts: dict[str, str]) -> None:
    root_text = str(PROJECT_ROOT).lower()
    root_posix = str(PROJECT_ROOT).replace("\\", "/").lower()
    drive_pattern = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]")
    secret_pattern = re.compile(
        r"DOCLENZ_(?:AUTH|JWT)_SECRET[ \t]*=[ \t]*[A-Za-z0-9+/=_-]{8,}"
    )
    for name, text in texts.items():
        lower = text.lower()
        assert root_text not in lower, name
        assert root_posix not in lower, name
        assert "bluemind_lab" not in lower, name
        assert "linochamorro" not in lower, name
        assert not drive_pattern.search(text), name
        assert not secret_pattern.search(text), name


def _validate_update_zip(path: Path, version: str) -> dict[str, Any]:
    assert path.is_file(), path.name
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        assert len(names) == len(set(names)), "duplicate ZIP entries"
        assert all(not name.endswith("/") for name in names), "unexpected directory entry"
        assert "manifest.json" in names
        lower_names = {name.replace("\\", "/").lower() for name in names}
        for excluded in sorted(_EXCLUDED_UPDATE_DIST):
            assert excluded not in lower_names, excluded
        assert "tools/dist/README-INSTALACION.txt" in names, (
            "payload de actualizacion sin tools/dist/README-INSTALACION.txt"
        )
        for name in names:
            assert not _is_prohibited_entry(name), name
            if name != "manifest.json":
                assert _is_whitelisted_update_path(name), name
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
        assert set(manifest) == {"format_version", "app", "version", "built_at", "files"}
        assert manifest["format_version"] == 1 and not isinstance(manifest["format_version"], bool)
        assert manifest["app"] == "doclenz"
        assert manifest["version"] == version
        built_at = manifest["built_at"]
        assert isinstance(built_at, str)
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z", built_at), built_at
        datetime.fromisoformat(built_at)
        files = manifest["files"]
        assert isinstance(files, list)
        listed: dict[str, dict[str, Any]] = {}
        for item in files:
            assert isinstance(item, dict)
            assert set(item) == {"path", "sha256", "size"}
            entry_path = item["path"]
            assert isinstance(entry_path, str)
            assert entry_path not in listed, entry_path
            assert entry_path != "manifest.json"
            assert re.fullmatch(r"[0-9a-f]{64}", str(item["sha256"])), item
            assert isinstance(item["size"], int) and not isinstance(item["size"], bool)
            assert item["size"] >= 0
            listed[entry_path] = item
        actual_names = set(names) - {"manifest.json"}
        assert set(listed) == actual_names
        total_bytes = 0
        for entry_path, item in sorted(listed.items()):
            content = archive.read(entry_path)
            assert len(content) == item["size"], entry_path
            assert _sha256_bytes(content) == item["sha256"], entry_path
            total_bytes += len(content)
        assert archive.read("VERSION") == f"{version}\n".encode()
        text_entries: dict[str, str] = {}
        for name in names:
            if name.endswith((".png", ".jpg", ".jpeg", ".woff2", ".ico")):
                continue
            text_entries[name] = archive.read(name).decode("utf-8", errors="ignore")
        _assert_no_host_paths_or_secrets(text_entries)
        return {
            "version": version,
            "entries": len(names),
            "file_count": len(files),
            "total_bytes": total_bytes,
            "zip_bytes": path.stat().st_size,
            "zip_sha256": _sha256_bytes(path.read_bytes()),
            "manifest_keys": sorted(manifest),
            "version_content": f"{version}\\n",
        }


def _validate_installer_zip(installer: Path, update_zip: Path, version: str) -> dict[str, Any]:
    assert installer.is_file(), installer.name
    with zipfile.ZipFile(installer) as archive:
        names = archive.namelist()
        expected = {
            "Instalar-DocLenz.bat",
            "scripts/install-doclenz.ps1",
            "README-INSTALACION.txt",
            f"doclenz-update-v{version}.zip",
        }
        assert set(names) == expected, names
        for name in names:
            assert not _is_prohibited_entry(name), name
            assert len(archive.read(name)) > 0, name
        payload = archive.read(f"doclenz-update-v{version}.zip")
        assert payload == update_zip.read_bytes(), "embedded update payload differs"
        bat = archive.read("Instalar-DocLenz.bat").decode("utf-8")
        assert "install-doclenz.ps1" in bat
        assert "-ExecutionPolicy Bypass" in bat and "-STA" in bat
        readme = archive.read("README-INSTALACION.txt").decode("utf-8")
        assert "DocLenz" in readme and "Actualizaciones" in readme
        for marker in (
            "PP-OCRv6",
            "data/models/ocr",
            "data/models/embeddings",
            "data/logs/doclenz.log",
            "Detener DocLenz",
            "v1.0.2 a v1.0.3",
            "v1.0.4, v1.0.5, v1.0.6 y v1.0.7",
            "DocLenz v1.0.0",
        ):
            assert marker in readme, marker
        text_entries = {
            name: archive.read(name).decode("utf-8", errors="ignore")
            for name in names
            if not name.endswith(".zip")
        }
        _assert_no_host_paths_or_secrets(text_entries)
        return {
            "version": version,
            "entries": len(names),
            "payload_sha256": _sha256_bytes(payload),
            "installer_bytes": installer.stat().st_size,
        }


def _parse_powershell_scripts(scripts: list[Path]) -> list[str]:
    executable = shutil.which("powershell.exe") or shutil.which("pwsh")
    if executable is None:
        return ["powershell parser unavailable"]
    command = (
        "$files = @($env:DL_PS_ONE, $env:DL_PS_TWO); "
        "foreach ($file in $files) { "
        "$tokens = $null; $errors = $null; "
        "[System.Management.Automation.Language.Parser]::ParseFile($file, [ref]$tokens, [ref]$errors) "
        "| Out-Null; "
        "if ($errors -and $errors.Count -gt 0) { "
        "Write-Output ('PARSE_ERROR ' + (Split-Path -Leaf $file) + ' ' + $errors.Count); exit 1 }; "
        "Write-Output ('PARSE_OK ' + (Split-Path -Leaf $file)) };"
    )
    env = os.environ.copy()
    env["DL_PS_ONE"] = str(scripts[0])
    env["DL_PS_TWO"] = str(scripts[1])
    result = subprocess.run(
        [executable, "-NoProfile", "-Command", command],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, (result.stdout, result.stderr)
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    assert sum(1 for line in lines if line.startswith("PARSE_OK ")) == len(scripts), lines
    return lines


def _rewrite_zip(
    source: Path,
    target: Path,
    *,
    replace: dict[str, bytes] | None = None,
    add: dict[str, bytes] | None = None,
) -> Path:
    with zipfile.ZipFile(source) as reader, zipfile.ZipFile(
        target, "w", compression=zipfile.ZIP_DEFLATED
    ) as writer:
        for info in reader.infolist():
            data = reader.read(info.filename)
            if replace and info.filename in replace:
                data = replace[info.filename]
            writer.writestr(info.filename, data)
        for name, data in (add or {}).items():
            writer.writestr(name, data)
    return target


def _assert_expect_error(response: Any, status: int, code: str) -> dict[str, Any]:
    assert response.status == status, (response.status, response.text()[:300])
    body = response.json()
    assert body["error"]["code"] == code, body
    return body


def _run_migrations(workdir: Path, backend_dir: Path, db_url: str) -> None:
    env = os.environ.copy()
    env["DOCLENZ_DB_URL"] = db_url
    result = subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(PROJECT_ROOT / "backend"),
            "python",
            "-m",
            "alembic",
            "upgrade",
            "head",
        ],
        cwd=backend_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert result.returncode == 0, (result.stdout[-1000:], result.stderr[-1500:])


def _seed_app_root_db(backend_dir: Path, db_url: str, storage: Path) -> None:
    script = (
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
    env = os.environ.copy()
    env.update(
        {
            "APP_DB_URL": db_url,
            "APP_STORAGE": str(storage),
            "DOCLENZ_E2E_ADMIN_PASSWORD": ADMIN_PASSWORD,
            "DOCLENZ_E2E_USER_PASSWORD": USER_PASSWORD,
        }
    )
    result = subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(PROJECT_ROOT / "backend"),
            "python",
            "-c",
            script,
        ],
        cwd=backend_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert result.returncode == 0, (result.stdout[-1000:], result.stderr[-1500:])


def _prepare_isolated_app_root(
    workdir: Path, *, initial_version: str = "0.9.9"
) -> dict[str, Any]:
    app_root = workdir / "app-root"
    app_root.mkdir(parents=True)
    backend_dir = app_root / "backend"
    shutil.copytree(
        PROJECT_ROOT / "backend",
        backend_dir,
        ignore=shutil.ignore_patterns(
            "__pycache__", "*.pyc", "*.pyo", ".venv", ".pytest_cache", ".mypy_cache", ".ruff_cache"
        ),
    )
    shutil.copytree(PROJECT_ROOT / "frontend" / "dist", app_root / "frontend" / "dist")
    tools_dist = app_root / "tools" / "dist"
    tools_dist.mkdir(parents=True)
    shutil.copy2(PROJECT_ROOT / "tools" / "dist" / "apply-update.ps1", tools_dist / "apply-update.ps1")
    shutil.copy2(
        PROJECT_ROOT / "tools" / "dist" / "Iniciar-DocLenz.bat",
        tools_dist / "Iniciar-DocLenz.bat",
    )
    (app_root / "VERSION").write_bytes(f"{initial_version}\n".encode())
    env_file = app_root / ".env"
    env_text = (
        "# synthetic isolated root for IMP20 update verification\n"
        f"DOCLENZ_TEST_MARKER=imp20-synthetic-marker-{uuid4().hex[:8]}\n"
    )
    env_file.write_text(env_text, encoding="utf-8")
    data_dir = app_root / "data"
    data_dir.mkdir()
    sentinel = data_dir / "centinela-sintetico.txt"
    sentinel.write_text("centinela-sintetico-imp20\n", encoding="utf-8")
    storage = data_dir / "documents"
    backups_dir = storage / ".backups"
    backups_dir.mkdir(parents=True)
    db_file = data_dir / "doclenz.db"
    db_url = "sqlite+pysqlite:///" + db_file.as_posix()
    _run_migrations(workdir, backend_dir, db_url)
    _seed_app_root_db(backend_dir, db_url, storage)
    return {
        "app_root": app_root,
        "backend_dir": backend_dir,
        "db_file": db_file,
        "db_url": db_url,
        "storage": storage,
        "backups_dir": backups_dir,
        "env_file": env_file,
        "sentinel": sentinel,
        "initial_version": initial_version,
    }


def _upload_synthetic_document(
    client: ApiClient,
    fixtures_dir: Path,
    manifest: dict[str, Any],
) -> str:
    profile_response = expect(client.request("GET", "/api/v1/profiles"), 200).json()
    profile_id = str(profile_response[0]["id"])
    fixture_name = str(manifest["fixtures"]["factura_pdf"])
    payload = (fixtures_dir / fixture_name).read_bytes()
    form = {"profile_id": profile_id, "title": "imp20-update-synthetic.pdf"}
    response = client.request(
        "POST",
        "/api/v1/documents",
        form=form,
        files=[("file", "imp20-update-synthetic.pdf", payload, "application/pdf")],
    )
    created = expect(response, 201).json()
    return str(created["id"])


def _wait_receipt_ready(client: ApiClient, document_id: str) -> dict[str, Any]:
    deadline = time.monotonic() + 60
    last: dict[str, Any] = {}
    while time.monotonic() < deadline:
        response = client.request("GET", f"/api/v1/documents/{document_id}")
        if response.status == 200:
            last = response.json()
            receipt = last.get("receipt")
            if isinstance(receipt, dict):
                return last
        time.sleep(0.5)
    raise AssertionError(f"receipt was not ready: {last}")


def test_imp20_ca03_release_builder_and_installer() -> None:
    workdir = _make_workdir("release")
    try:
        out = workdir / "out"
        built_current = _build_release(out)
        built_next = _build_release(out, version="1.0.1")
        assert built_current["version"] == "1.0.0", built_current
        assert built_next["version"] == "1.0.1", built_next
        update_current = built_current["update_zip"]
        update_next = built_next["update_zip"]
        info_current = _validate_update_zip(update_current, "1.0.0")
        info_next = _validate_update_zip(update_next, "1.0.1")
        assert info_current["entries"] == 118, info_current
        assert info_current["file_count"] == 117, info_current
        assert info_next["entries"] == 118, info_next
        assert info_next["file_count"] == 117, info_next
        for built_update, built_version in ((update_current, "1.0.0"), (update_next, "1.0.1")):
            with zipfile.ZipFile(built_update) as archive:
                names = set(archive.namelist())
                assert "tools/dist/README-INSTALACION.txt" in names, built_version
                for excluded in _EXCLUDED_UPDATE_DIST:
                    assert not any(n.lower() == excluded for n in names), (built_version, excluded)
        installer_current = _validate_installer_zip(
            built_current["installer_zip"], update_current, "1.0.0"
        )
        installer_next = _validate_installer_zip(
            built_next["installer_zip"], update_next, "1.0.1"
        )
        install_content = (PROJECT_ROOT / "tools" / "dist" / "install-doclenz.ps1").read_text(
            encoding="utf-8"
        )
        apply_content = (PROJECT_ROOT / "tools" / "dist" / "apply-update.ps1").read_text(
            encoding="utf-8"
        )
        for name, content in (
            ("install-doclenz.ps1", install_content),
            ("apply-update.ps1", apply_content),
        ):
            assert "invoke-expression" not in content.lower(), name
            assert not re.search(r"\biex\b", content, flags=re.IGNORECASE), name
            assert "app.adapters.ocr.model_assets" in content, name
            assert "app.adapters.embeddings.model_assets" in content, name
            assert "FASTEMBED_CACHE_PATH" in content, name
            assert "Iniciar-DocLenz.vbs" in content, name
            assert "Detener-DocLenz.bat" in content, name
        assert "DOCLENZ_JWT_SECRET" not in install_content
        assert "jwtSecret" not in install_content
        assert "Get-Sha256Hex" in install_content
        assert "Test-DevelopmentFolderOrAncestor" in install_content
        assert "tools/dist/" in install_content
        assert "tools/dist/generar-release.bat" in install_content.lower()
        assert "Assert-PayloadMatchesArchive" in apply_content
        assert "Get-Sha256Hex" in apply_content
        assert "tools/dist/" in apply_content
        assert "tools/dist/generar-release.bat" in apply_content.lower()
        bats = {
            path.name: path.read_text(encoding="utf-8")
            for path in (
                PROJECT_ROOT / "tools" / "dist" / "Instalar-DocLenz.bat",
                PROJECT_ROOT / "tools" / "dist" / "Iniciar-DocLenz.bat",
                PROJECT_ROOT / "tools" / "dist" / "Detener-DocLenz.bat",
            )
        }
        for name, content in bats.items():
            assert "invoke-expression" not in content.lower(), name
            assert not re.search(r"\biex\b", content, flags=re.IGNORECASE), name
        vbs = (PROJECT_ROOT / "tools" / "dist" / "Iniciar-DocLenz.vbs").read_text(
            encoding="utf-8"
        )
        assert "WshShell.Run" in vbs and ", 0, False" in vbs
        _assert_no_host_paths_or_secrets(
            {
                "install-doclenz.ps1": (
                    PROJECT_ROOT / "tools" / "dist" / "install-doclenz.ps1"
                ).read_text(encoding="utf-8"),
                "apply-update.ps1": (
                    PROJECT_ROOT / "tools" / "dist" / "apply-update.ps1"
                ).read_text(encoding="utf-8"),
                "Iniciar-DocLenz.vbs": vbs,
                **bats,
            }
        )
        parse_lines = _parse_powershell_scripts(
            [
                PROJECT_ROOT / "tools" / "dist" / "install-doclenz.ps1",
                PROJECT_ROOT / "tools" / "dist" / "apply-update.ps1",
            ]
        )
        details = {
            "workdir": workdir.relative_to(PROJECT_ROOT).as_posix(),
            "version": "1.0.0",
            "version_next": "1.0.1",
            "update_entries": 118,
            "update_files": 117,
            "tools_dist_readme_included": True,
            "excluded_tools_dist_absent": True,
            "generar_release_prohibited": True,
            "update_106": info_current,
            "installer_106": installer_current,
            "update_107": info_next,
            "installer_107": installer_next,
            "powershell_parser": parse_lines,
            "invoke_expression": 0,
            "prohibited_entries": 0,
            "pycache_entries": 0,
            "jwt_secret_removed": True,
            "installer_dev_ancestor_check": True,
            "apply_payload_reverify": True,
            "provisioning_and_silent_scripts_present": True,
        }
        _write_evidence_json(f"{EVIDENCE_PREFIX}-ca03-release.json", details)
    finally:
        _cleanup_workdir(workdir)


def test_imp20_ca02_production_mode_8000() -> None:
    workdir = _make_workdir("prod-ca02")
    process: subprocess.Popen[Any] | None = None
    try:
        app_root = workdir / "app-root"
        app_root.mkdir()
        (app_root / "VERSION").write_bytes(b"1.0.0\n")
        data_dir = app_root / "data"
        storage = data_dir / "documents"
        storage.mkdir(parents=True)
        db_file = data_dir / "doclenz.db"
        _provision(workdir, storage=storage, db_file=db_file)
        frontend_dist = PROJECT_ROOT / "frontend" / "dist"
        index_bytes = (frontend_dist / "index.html").read_bytes()
        asset_paths = re.findall(
            r'(?:src|href)="(/assets/[^"]+)"', index_bytes.decode("utf-8")
        )
        assert len(asset_paths) >= 2, asset_paths
        process, _log = _start_production_server(
            workdir,
            app_root=app_root,
            db_file=db_file,
            storage=storage,
            frontend_dist=frontend_dist,
        )

        status, headers, body = _raw_http("GET", "/")
        assert status == 200 and "text/html" in headers.get("content-type", "")
        assert body == index_bytes, "served index.html differs from real frontend/dist"
        for spa_path in ("/library", "/login"):
            status, headers, body = _raw_http("GET", spa_path)
            assert status == 200, spa_path
            assert "text/html" in headers.get("content-type", ""), spa_path
            assert body == index_bytes, spa_path
        asset_checks = []
        for asset_path in asset_paths:
            status, headers, body = _raw_http("GET", asset_path)
            assert status == 200, asset_path
            expected = (frontend_dist / asset_path.lstrip("/")).read_bytes()
            assert body == expected, asset_path
            content_type = headers.get("content-type", "")
            if asset_path.endswith(".js"):
                assert "javascript" in content_type, (asset_path, content_type)
            elif asset_path.endswith(".css"):
                assert "text/css" in content_type, (asset_path, content_type)
            asset_checks.append({"path": asset_path.lstrip("/"), "content_type": content_type, "bytes": len(body)})
        status, headers, body = _raw_http("GET", "/favicon.svg")
        assert status == 200 and "svg" in headers.get("content-type", "")
        assert body == (frontend_dist / "favicon.svg").read_bytes()

        status, headers, body = _raw_http("GET", "/api/v1/health")
        assert status == 200 and "application/json" in headers.get("content-type", "")
        health = json.loads(body)
        assert health == {
            "status": "ok",
            "db_backend": "sqlite",
            "llm_enabled": False,
            "version": "1.0.0",
        }, health

        status, headers, body = _raw_http("GET", "/api/v1/inexistente")
        assert status == 404 and "application/json" in headers.get("content-type", "")
        assert b"<html" not in body.lower() and b"<!doctype" not in body.lower()
        json.loads(body)

        status, headers, body = _raw_http("GET", "/openapi.json")
        assert status == 200 and "application/json" in headers.get("content-type", "")
        schema = json.loads(body)
        assert "paths" in schema
        assert "/api/v1/settings/update/status" in schema["paths"]
        assert b"<div id=\"root\">" not in body
        status, headers, body = _raw_http("GET", "/docs")
        assert status == 200 and "text/html" in headers.get("content-type", "")
        assert b"swagger" in body.lower() and b"assets/index-" not in body
        assert body != index_bytes
        status, headers, body = _raw_http("GET", "/redoc")
        assert status == 200 and b"assets/index-" not in body

        package_content = (PROJECT_ROOT / "frontend" / "package.json").read_bytes()
        version_content = (PROJECT_ROOT / "VERSION").read_bytes()
        pyproject_content = (PROJECT_ROOT / "backend" / "pyproject.toml").read_bytes()
        traversal_results = []
        encoded_paths = (
            "/../package.json",
            "/%2e%2e/package.json",
            "/assets/%2e%2e/%2e%2e/package.json",
            "/%2e%2e/%2e%2e/VERSION",
            "/..%2fpackage.json",
            "/%5c..%5cpackage.json",
            "/assets/%2e%2e/%2e%2e/%2e%2e/backend/pyproject.toml",
        )
        for path in encoded_paths:
            status, headers, body = _raw_http("GET", path)
            assert status == 404, (path, status)
            assert "application/json" in headers.get("content-type", ""), (path, headers)
            assert package_content not in body and version_content not in body
            assert pyproject_content not in body
            json.loads(body)
            traversal_results.append({"path": path, "status": status})
        status, headers, body = _raw_http("GET", "/%252e%252e/package.json")
        assert status in (200, 404), status
        if status == 200:
            assert body == index_bytes
        else:
            assert "application/json" in headers.get("content-type", "")
            json.loads(body)
        assert package_content not in body
        status, headers, body = _raw_http("HEAD", "/")
        assert status == 200 and body == b""
        assert int(headers.get("content-length", "0")) == len(index_bytes)

        for origin in (PROD_ORIGIN, PROD_LOCALHOST):
            status, headers, body = _raw_http(
                "GET", "/api/v1/health", headers={"Origin": origin}
            )
            assert status == 200, origin
            assert headers.get("access-control-allow-origin") == origin, headers
            assert headers.get("access-control-allow-credentials") == "true", headers

        browser_events: dict[str, list[str]] = {}
        captures: dict[str, Any] = {}
        csrf_results: dict[str, Any] = {}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)
            context, page, events = _tracked_page(browser)
            browser_events = events
            try:
                page.goto(PROD_ORIGIN + "/login", wait_until="domcontentloaded")
                page.wait_for_selector("footer.footer", timeout=30_000)
                assert _measure_footer_text(page) == "DocLenz v1.0.0"
                assert page.locator("footer.footer .language-switch").is_visible()
                _login_ui(page, ADMIN_USERNAME, ADMIN_PASSWORD)
                assert page.url == PROD_ORIGIN + "/"
                page.wait_for_selector(".app-shell .topbar")
                _wait_footer_text(page, "DocLenz v1.0.0")
                assert page.locator("footer.footer .language-switch").is_visible()
                page.goto(PROD_ORIGIN + "/library", wait_until="domcontentloaded")
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                assert page.url.endswith("/library")
                _open_settings_system(page)
                update_section = page.locator('[data-testid="settings-update-section"]')
                update_section.wait_for(state="visible", timeout=30_000)
                version = page.locator('[data-testid="update-current-version"]')
                version.wait_for(state="visible", timeout=30_000)
                assert version.inner_text().strip() == "Versión actual: v1.0.0"
                page.locator("#settings-backup-heading").wait_for(state="visible", timeout=30_000)
                captures["system"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-prod-system-1440-light.png"
                )

                patch_ok = context.request.patch(
                    PROD_ORIGIN + "/api/v1/auth/me/preferences",
                    headers={"Origin": PROD_ORIGIN},
                    data={"preferred_language": "es"},
                )
                assert patch_ok.status == 200, patch_ok.text()
                assert patch_ok.headers.get("access-control-allow-origin") == PROD_ORIGIN
                patch_localhost = context.request.patch(
                    PROD_ORIGIN + "/api/v1/auth/me/preferences",
                    headers={"Origin": PROD_LOCALHOST},
                    data={"preferred_language": "es"},
                )
                assert patch_localhost.status == 200, patch_localhost.text()
                patch_foreign = context.request.patch(
                    PROD_ORIGIN + "/api/v1/auth/me/preferences",
                    headers={"Origin": FOREIGN_ORIGIN},
                    data={"preferred_language": "es"},
                )
                _assert_expect_error(patch_foreign, 403, "ORIGIN_NOT_ALLOWED")

                created = context.request.post(
                    PROD_ORIGIN + "/api/v1/settings/backup",
                    headers={"Origin": PROD_ORIGIN},
                )
                assert created.status == 200, created.text()
                assert created.headers.get("access-control-allow-origin") == PROD_ORIGIN
                artifact = str(created.json()["artifact_name"])
                backups_dir = storage / ".backups"
                assert (backups_dir / artifact).is_file()
                foreign_delete = context.request.delete(
                    PROD_ORIGIN + "/api/v1/settings/backups/" + artifact,
                    headers={"Origin": FOREIGN_ORIGIN},
                )
                _assert_expect_error(foreign_delete, 403, "ORIGIN_NOT_ALLOWED")
                assert (backups_dir / artifact).is_file(), "foreign origin deleted backup"
                delete_ok = context.request.delete(
                    PROD_ORIGIN + "/api/v1/settings/backups/" + artifact,
                    headers={"Origin": PROD_ORIGIN},
                )
                assert delete_ok.status == 204, delete_ok.text()
                assert not (backups_dir / artifact).exists()
                csrf_results = {
                    "patch_8000": patch_ok.status,
                    "patch_localhost": patch_localhost.status,
                    "patch_foreign": patch_foreign.status,
                    "delete_foreign": foreign_delete.status,
                    "delete_8000": delete_ok.status,
                }
                assert events["page_errors"] == [], events["page_errors"]
                assert events["server_errors"] == [], events["server_errors"]
            finally:
                context.close()
                browser.close()

        details = {
            "workdir": workdir.relative_to(PROJECT_ROOT).as_posix(),
            "served_index_sha256": _sha256_bytes(index_bytes),
            "index_matches_real_dist": True,
            "assets": asset_checks,
            "api_health": health,
            "api_missing_404_json": True,
            "openapi_json": True,
            "docs_not_intercepted": True,
            "traversal": traversal_results,
            "double_encoded_no_leak": True,
            "csrf": csrf_results,
            "browser_page_errors": browser_events.get("page_errors", []),
            "browser_5xx": browser_events.get("server_errors", []),
            "captures": captures,
        }
        _write_evidence_json(f"{EVIDENCE_PREFIX}-ca02-production.json", details)
    finally:
        teardown_note = _stop_production_server(process)
        assert teardown_note == f"port {PROD_PORT}: 0 listeners"
        _cleanup_workdir(workdir)


def test_imp20_ca04_update_isolated_root_8000() -> None:
    workdir = _make_workdir("prod-ca04")
    process: subprocess.Popen[Any] | None = None
    try:
        releases_dir = workdir / "releases"
        zip_v105 = _build_release(releases_dir, version="0.9.9")["update_zip"]
        zip_v106 = _build_release(releases_dir, version="1.0.0")["update_zip"]
        with zipfile.ZipFile(zip_v106) as archive:
            manifest_106 = json.loads(archive.read("manifest.json").decode("utf-8"))
            assert manifest_106["version"] == "1.0.0", manifest_106["version"]
            expected_file_count = len(manifest_106["files"])
            expected_total_bytes = sum(int(item["size"]) for item in manifest_106["files"])
            original_main = archive.read("backend/app/main.py")
        tampered = _rewrite_zip(
            zip_v106,
            workdir / "doclenz-update-v1.0.0-manipulado.zip",
            replace={"backend/app/main.py": original_main + b"\n# tampered synthetic\n"},
        )
        with_data = _rewrite_zip(
            zip_v106,
            workdir / "doclenz-update-v1.0.0-con-data.zip",
            add={"data/archivo-prohibido.txt": b"synthetic forbidden data\n"},
        )
        with_env = _rewrite_zip(
            zip_v106,
            workdir / "doclenz-update-v1.0.0-con-env.zip",
            add={".env": b"DOCLENZ_SYNTHETIC_EVIL=1\n"},
        )
        with zipfile.ZipFile(zip_v106) as archive:
            manifest_106_original = json.loads(archive.read("manifest.json").decode("utf-8"))
        mismatch_payload = dict(manifest_106_original)
        mismatch_payload["version"] = "1.0.1"
        manifest_version_mismatch = _rewrite_zip(
            zip_v106,
            workdir / "doclenz-update-v1.0.1-manifiesto-incoherente.zip",
            replace={
                "manifest.json": (
                    json.dumps(mismatch_payload, ensure_ascii=False, indent=2, sort_keys=True)
                    + "\n"
                ).encode("utf-8")
            },
        )
        manifest_empty_files = workdir / "doclenz-update-v1.0.0-files-vacio.zip"
        empty_manifest = {
            "format_version": 1,
            "app": "doclenz",
            "version": "1.0.0",
            "built_at": manifest_106_original["built_at"],
            "files": [],
        }
        with zipfile.ZipFile(
            manifest_empty_files, "w", compression=zipfile.ZIP_DEFLATED
        ) as archive:
            archive.writestr(
                "manifest.json",
                json.dumps(empty_manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            )

        root = _prepare_isolated_app_root(workdir, initial_version="0.9.9")
        app_root: Path = root["app_root"]
        storage: Path = root["storage"]
        backups_dir: Path = root["backups_dir"]
        env_file: Path = root["env_file"]
        sentinel: Path = root["sentinel"]
        env_before = env_file.read_bytes()
        sentinel_before = sentinel.read_bytes()
        backups_before = sorted(path.name for path in backups_dir.iterdir())
        staging_dir = app_root / ".update-staging"

        manifest, fixtures_dir = _provision(
            workdir / "fixtures-only",
            storage=workdir / "fixture-storage",
            db_file=workdir / "fixture-db.sqlite3",
        )
        process, _log = _start_production_server(
            workdir,
            app_root=app_root,
            db_file=root["db_file"],
            storage=storage,
            frontend_dist=PROJECT_ROOT / "frontend" / "dist",
        )
        admin = ApiClient.login(PROD_ORIGIN, ADMIN_USERNAME, ADMIN_PASSWORD)
        user = ApiClient.login(PROD_ORIGIN, USER_USERNAME, USER_PASSWORD)
        document_id = _upload_synthetic_document(admin, fixtures_dir, manifest)
        document_before = _wait_receipt_ready(admin, document_id)
        users_before = expect(admin.request("GET", "/api/v1/users"), 200).json()
        documents_before = expect(admin.request("GET", "/api/v1/documents"), 200).json()

        browser_events: dict[str, list[str]] = {}
        user_events: dict[str, list[str]] = {}
        captures: dict[str, Any] = {}
        observations: dict[str, Any] = {}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)
            context, page, events = _tracked_page(browser)
            browser_events = events
            try:
                _login_ui(page, ADMIN_USERNAME, ADMIN_PASSWORD)
                _open_settings_system(page)
                section = page.locator('[data-testid="settings-update-section"]')
                section.wait_for(state="visible", timeout=30_000)
                version = page.locator('[data-testid="update-current-version"]')
                version.wait_for(state="visible", timeout=30_000)
                assert version.inner_text().strip() == "Versión actual: v0.9.9"
                captures["before"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-update-before-1440-light.png"
                )
                file_input = page.locator('[data-testid="settings-update-file"]')
                apply_button = page.locator('[data-testid="update-apply"]')

                with page.expect_response(
                    lambda response: "/api/v1/settings/update/inspect" in response.url
                    and response.request.method == "POST",
                    timeout=120_000,
                ) as inspect_102:
                    file_input.set_input_files(str(zip_v106))
                response_102 = inspect_102.value
                assert response_102.status == 200, response_102.text()
                body_102 = response_102.json()
                assert body_102 == {
                    "valid": True,
                    "current_version": "0.9.9",
                    "target_version": "1.0.0",
                    "file_count": expected_file_count,
                    "total_bytes": expected_total_bytes,
                    "sha256_verified": True,
                    "is_same_version": False,
                    "is_downgrade": False,
                }, body_102
                card = page.locator('[data-testid="update-inspect-card"]')
                card.wait_for(state="visible", timeout=30_000)
                card_text = card.inner_text()
                assert "doclenz-update-v1.0.0.zip" in card_text, card_text
                assert "v0.9.9 → v1.0.0" in card_text, card_text
                assert f"{expected_file_count} archivos" in card_text, card_text
                assert "Integridad SHA-256 verificada" in card_text, card_text
                assert page.locator('[data-testid="update-same-version-warning"]').count() == 0
                assert page.locator('[data-testid="update-downgrade-warning"]').count() == 0
                assert apply_button.is_enabled()
                captures["inspect_card"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-update-inspect-card-1440-light.png"
                )
                observations["inspect_102"] = body_102

                with page.expect_response(
                    lambda response: "/api/v1/settings/update/inspect" in response.url
                    and response.request.method == "POST",
                    timeout=120_000,
                ) as inspect_same:
                    file_input.set_input_files(str(zip_v105))
                response_same = inspect_same.value
                assert response_same.status == 200, response_same.text()
                body_same = response_same.json()
                assert body_same["is_same_version"] is True
                assert body_same["target_version"] == "0.9.9"
                same_warning = page.locator('[data-testid="update-same-version-warning"]')
                same_warning.wait_for(state="visible", timeout=30_000)
                assert "misma versión" in same_warning.inner_text().lower()
                assert page.locator('[data-testid="update-downgrade-warning"]').count() == 0
                observations["inspect_same_100"] = body_same

                with page.expect_response(
                    lambda response: "/api/v1/settings/update/inspect" in response.url
                    and response.request.method == "POST",
                    timeout=120_000,
                ) as inspect_tampered:
                    file_input.set_input_files(str(tampered))
                response_tampered = inspect_tampered.value
                body_tampered = _assert_expect_error(
                    response_tampered, 422, "UPDATE_HASH_MISMATCH"
                )
                error_box = page.locator('[data-testid="update-inspect-error"]')
                error_box.wait_for(state="visible", timeout=30_000)
                assert "SHA-256" in error_box.inner_text()
                assert page.locator('[data-testid="update-inspect-card"]').count() == 0
                assert apply_button.is_disabled()
                assert str(PROJECT_ROOT) not in response_tampered.text()
                observations["inspect_tampered"] = body_tampered

                for label, zip_path in (("data", with_data), ("env", with_env)):
                    with page.expect_response(
                        lambda response: "/api/v1/settings/update/inspect" in response.url
                        and response.request.method == "POST",
                        timeout=120_000,
                    ) as inspect_protected:
                        file_input.set_input_files(str(zip_path))
                    response_protected = inspect_protected.value
                    body_protected = _assert_expect_error(
                        response_protected, 422, "UPDATE_PROTECTED_PATH"
                    )
                    error_box.wait_for(state="visible", timeout=30_000)
                    assert "rutas protegidas" in error_box.inner_text().lower()
                    assert page.locator('[data-testid="update-inspect-card"]').count() == 0
                    assert apply_button.is_disabled()
                    assert (app_root / "VERSION").read_bytes() == b"0.9.9\n"
                    assert env_file.read_bytes() == env_before
                    assert sentinel.read_bytes() == sentinel_before
                    assert not staging_dir.exists() or list(staging_dir.iterdir()) == []
                    observations[f"inspect_protected_{label}"] = body_protected

                for label, zip_path in (
                    ("manifest_version_mismatch", manifest_version_mismatch),
                    ("manifest_empty_files", manifest_empty_files),
                ):
                    with page.expect_response(
                        lambda response: "/api/v1/settings/update/inspect" in response.url
                        and response.request.method == "POST",
                        timeout=120_000,
                    ) as inspect_manifest:
                        file_input.set_input_files(str(zip_path))
                    body_manifest = _assert_expect_error(
                        inspect_manifest.value, 422, "UPDATE_MANIFEST_INVALID"
                    )
                    error_box.wait_for(state="visible", timeout=30_000)
                    assert "manifiesto" in error_box.inner_text().lower()
                    assert page.locator('[data-testid="update-inspect-card"]').count() == 0
                    assert apply_button.is_disabled()
                    assert (app_root / "VERSION").read_bytes() == b"0.9.9\n"
                    assert env_file.read_bytes() == env_before
                    assert sentinel.read_bytes() == sentinel_before
                    assert not staging_dir.exists() or list(staging_dir.iterdir()) == []
                    observations[f"inspect_{label}"] = body_manifest

                no_confirm = context.request.post(
                    PROD_ORIGIN + "/api/v1/settings/update/apply",
                    headers={"Origin": PROD_ORIGIN},
                    multipart={
                        "file": {
                            "name": zip_v106.name,
                            "mimeType": "application/zip",
                            "buffer": zip_v106.read_bytes(),
                        },
                        "confirm": "false",
                    },
                )
                _assert_expect_error(no_confirm, 422, "UPDATE_CONFIRMATION_REQUIRED")
                foreign_apply = context.request.post(
                    PROD_ORIGIN + "/api/v1/settings/update/apply",
                    headers={"Origin": FOREIGN_ORIGIN},
                    multipart={
                        "file": {
                            "name": zip_v106.name,
                            "mimeType": "application/zip",
                            "buffer": zip_v106.read_bytes(),
                        },
                        "confirm": "true",
                    },
                )
                _assert_expect_error(foreign_apply, 403, "ORIGIN_NOT_ALLOWED")
                assert (app_root / "VERSION").read_bytes() == b"0.9.9\n"
                assert env_file.read_bytes() == env_before
                assert sentinel.read_bytes() == sentinel_before
                assert sorted(path.name for path in backups_dir.iterdir()) == backups_before
                assert not staging_dir.exists() or list(staging_dir.iterdir()) == []
                observations["apply_without_confirm"] = "UPDATE_CONFIRMATION_REQUIRED"
                observations["apply_foreign_origin"] = "ORIGIN_NOT_ALLOWED"

                with page.expect_response(
                    lambda response: "/api/v1/settings/update/inspect" in response.url
                    and response.request.method == "POST",
                    timeout=120_000,
                ):
                    file_input.set_input_files(str(zip_v106))
                card.wait_for(state="visible", timeout=30_000)
                assert apply_button.is_enabled()
                apply_button.click()
                dialog = page.locator('[data-testid="settings-update-confirm-dialog"]')
                dialog.wait_for(state="visible", timeout=30_000)
                assert dialog.get_attribute("role") == "dialog"
                assert dialog.get_attribute("aria-modal") == "true"
                assert (
                    page.get_by_role(
                        "dialog", name="Confirmar actualización del sistema", exact=True
                    ).count()
                    == 1
                )
                dialog_text = dialog.inner_text()
                assert "respaldo preventivo" in dialog_text.lower(), dialog_text
                assert "comprobantes, usuarios y configuraciones locales se conservan intactos" in (
                    dialog_text.lower()
                ), dialog_text
                assert dialog.evaluate("(el) => el.contains(document.activeElement)") is True
                dialog.get_by_role("button", name="Cancelar", exact=True).click()
                dialog.wait_for(state="detached", timeout=10_000)
                assert (app_root / "VERSION").read_bytes() == b"0.9.9\n"
                assert sorted(path.name for path in backups_dir.iterdir()) == backups_before

                apply_button.click()
                dialog.wait_for(state="visible", timeout=30_000)
                page.add_init_script(
                    "sessionStorage.setItem('doclenz.e2eReloadCount', "
                    "String(Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0') + 1));"
                )
                with page.expect_response(
                    lambda response: "/api/v1/settings/update/apply" in response.url
                    and response.request.method == "POST",
                    timeout=180_000,
                ) as apply_response:
                    dialog.locator('[data-testid="update-confirm-apply"]').click()
                applied_response = apply_response.value
                assert applied_response.status == 200, applied_response.text()
                applied_body = applied_response.json()
                assert applied_body == {
                    "status": "applied",
                    "previous_version": "0.9.9",
                    "target_version": "1.0.0",
                    "backup_created": True,
                    "restart_required": False,
                }, applied_body
                page.wait_for_function(
                    "() => Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0') >= 1",
                    timeout=60_000,
                )
                assert int(
                    page.evaluate(
                        "() => Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0')"
                    )
                ) >= 1
                page.wait_for_load_state("domcontentloaded", timeout=30_000)
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                assert page.url == PROD_ORIGIN + "/settings", page.url
                page.locator("#settings-tab-system").click()
                page.locator("#settings-panel-system").wait_for(state="visible", timeout=30_000)
                applied_banner = page.locator('[data-testid="update-applied"]')
                applied_banner.wait_for(state="visible", timeout=30_000)
                assert applied_banner.inner_text().strip() == (
                    "Actualización aplicada. Nueva versión: v1.0.0."
                )
                assert apply_button.is_disabled() is True
                page.wait_for_function(
                    """() => document.querySelector('[data-testid="update-current-version"]')
                        ?.textContent.trim() === 'Versión actual: v1.0.0'""",
                    timeout=30_000,
                )
                assert version.inner_text().strip() == "Versión actual: v1.0.0"
                captures["applied"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-update-applied-1440-light.png"
                )
                observations["apply"] = applied_body
                observations["auto_reload_observed"] = True
                _wait_footer_text(page, "DocLenz v1.0.0")
                assert _measure_footer_text(page) == "DocLenz v1.0.0"
                observations["footer_version_after_auto_reload"] = "DocLenz v1.0.0"
                assert _raw_health_version() == "1.0.0"

                assert (app_root / "VERSION").read_bytes() == b"1.0.0\n"
                assert env_file.read_bytes() == env_before
                assert sentinel.read_bytes() == sentinel_before
                backups_after = sorted(path.name for path in backups_dir.iterdir())
                new_backups = sorted(set(backups_after) - set(backups_before))
                assert len(new_backups) == 1, new_backups
                preventive = backups_dir / new_backups[0]
                assert re.fullmatch(r"doclenz-backup-\d{8}-\d{2,}\.zip", new_backups[0])
                assert preventive.is_file() and preventive.stat().st_size > 512
                with zipfile.ZipFile(preventive) as backup_archive:
                    assert backup_archive.testzip() is None
                    assert "metadata.json" in backup_archive.namelist()
                assert not staging_dir.exists() or list(staging_dir.iterdir()) == []
                status_file = app_root / ".update-status.json"
                assert json.loads(status_file.read_text(encoding="utf-8"))["status"] == "applied"

                status_after = expect(
                    admin.request("GET", "/api/v1/settings/update/status"), 200
                ).json()
                assert status_after == {
                    "current_version": "1.0.0",
                    "update_supported": True,
                    "last_update_status": "applied",
                }, status_after
                assert expect(admin.request("GET", "/api/v1/users"), 200).json() == users_before
                assert (
                    expect(admin.request("GET", "/api/v1/documents"), 200).json()
                    == documents_before
                )
                assert (
                    expect(admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
                    == document_before
                )

                page.reload(wait_until="domcontentloaded")
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                _wait_footer_text(page, "DocLenz v1.0.0")
                _open_settings_system(page)
                version.wait_for(state="visible", timeout=30_000)
                page.wait_for_function(
                    """() => document.querySelector('[data-testid="update-current-version"]')
                        ?.textContent.trim() === 'Versión actual: v1.0.0'""",
                    timeout=30_000,
                )
                page.set_viewport_size({"width": 360, "height": 800})
                _set_theme(page, "dark")
                _set_language(page, "English", "en")
                assert version.inner_text().strip() == "Current version: v1.0.0"
                assert _measure_footer_text(page) == "DocLenz v1.0.0"
                overflow_360 = _measure_overflow(page)
                assert overflow_360 == 0, overflow_360
                captures["applied_360_en_dark"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-update-applied-360x800-dark-en.png"
                )
                assert events["page_errors"] == [], events["page_errors"]
                assert events["server_errors"] == [], events["server_errors"]
            finally:
                context.close()

            user_context, user_page, user_tracked = _tracked_page(browser)
            user_events = user_tracked
            try:
                _login_ui(user_page, USER_USERNAME, USER_PASSWORD)
                user_page.goto(PROD_ORIGIN + "/settings", wait_until="domcontentloaded")
                user_page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                assert user_page.locator("#settings-tab-system").count() == 0
                assert user_page.locator('[data-testid="settings-update-section"]').count() == 0
                assert user_page.locator('[data-testid="settings-backups"]').count() == 0
                assert user_page.locator('[data-testid="settings-delete-backup"]').count() == 0
                assert "Actualización del sistema" not in user_page.locator("body").inner_text()
                assert not any(
                    "/api/v1/settings/update/status" in entry
                    for entry in user_tracked["requests"]
                ), user_tracked["requests"]
                captures["user_no_section"] = _screenshot(
                    user_page, f"{EVIDENCE_PREFIX}-update-user-no-section-1440-light.png"
                )
                expect(user.request("GET", "/api/v1/settings/update/status"), 403)
                inspect_user = user.request(
                    "POST",
                    "/api/v1/settings/update/inspect",
                    files=[
                        ("file", zip_v106.name, zip_v106.read_bytes(), "application/zip")
                    ],
                )
                expect(inspect_user, 403)
                apply_user = user.request(
                    "POST",
                    "/api/v1/settings/update/apply",
                    form={"confirm": "true"},
                    files=[
                        ("file", zip_v106.name, zip_v106.read_bytes(), "application/zip")
                    ],
                )
                expect(apply_user, 403)
                assert user_tracked["page_errors"] == [], user_tracked["page_errors"]
                assert user_tracked["server_errors"] == [], user_tracked["server_errors"]
                observations["user_rbac"] = {
                    "status_api": 403,
                    "inspect_api": 403,
                    "apply_api": 403,
                    "ui_section_visible": False,
                }
            finally:
                user_context.close()
                browser.close()

        details = {
            "workdir": workdir.relative_to(PROJECT_ROOT).as_posix(),
            "app_root": "app-root",
            "zip_v105_same": zip_v105.name,
            "zip_v106": zip_v106.name,
            "expected_file_count": expected_file_count,
            "expected_total_bytes": expected_total_bytes,
            "observations": observations,
            "env_sha256_before": _sha256_bytes(env_before),
            "env_marker_preserved": env_file.read_bytes() == env_before,
            "sentinel_preserved": sentinel.read_bytes() == sentinel_before,
            "version_after": (app_root / "VERSION").read_text(encoding="utf-8").strip(),
            "l01_valid_v102_accepted": True,
            "l01_version_mismatch_rejected": True,
            "l01_empty_files_rejected": True,
            "preventive_backup": new_backups[0],
            "backups_count_after": len(backups_after),
            "update_staging_clean": not staging_dir.exists() or list(staging_dir.iterdir()) == [],
            "users_preserved": True,
            "documents_preserved": True,
            "document_id": document_id,
            "admin_page_errors": browser_events.get("page_errors", []),
            "admin_5xx": browser_events.get("server_errors", []),
            "admin_console_errors_expected_4xx": len(browser_events.get("console_errors", [])),
            "user_page_errors": user_events.get("page_errors", []),
            "user_5xx": user_events.get("server_errors", []),
            "captures": captures,
        }
        _write_evidence_json(f"{EVIDENCE_PREFIX}-ca04-update.json", details)
    finally:
        teardown_note = _stop_production_server(process)
        assert teardown_note == f"port {PROD_PORT}: 0 listeners"
        _cleanup_workdir(workdir)

# ---------------------------------------------------------------------------
# IMP24-T03: paquetes finales en dist-releases/ para Lino:
#   - doclenz-installer-v1.0.0.zip (instalacion limpia; payload v1.0.0 embebido)
#   - doclenz-update-v1.0.0.zip   (actualizacion 1 paso v0.9.9 -> v1.0.0)
# El payload embebido del instalador es identico byte a byte al update.
# Los ZIP reales solo se copian/extraen en workdir aislado; los originales no
# se modifican.
# ---------------------------------------------------------------------------

_IMP23_UPDATE_NAME = "doclenz-update-v1.0.0.zip"
_IMP23_UPDATE_SHA256 = "0f5900c3aa2830f13f7dcae84df9a7a354897ead28f3ad0a9198dcc6355731b2"
_IMP23_UPDATE_BYTES = 1_052_936
_IMP23_INSTALLER_NAME = "doclenz-installer-v1.0.0.zip"
_IMP23_INSTALLER_SHA256 = "967257bc74a6f4bcafd360118954de172946c28b51e1bb73a7a76e8aa1773b31"
_IMP23_INSTALLER_BYTES = 1_051_451
_IMP23_EMBEDDED_PAYLOAD_NAME = "doclenz-update-v1.0.0.zip"
_IMP23_EMBEDDED_PAYLOAD_SHA256 = (
    "0f5900c3aa2830f13f7dcae84df9a7a354897ead28f3ad0a9198dcc6355731b2"
)
_IMP23_EMBEDDED_PAYLOAD_BYTES = 1_052_936
_IMP21_FORCE_NO_DIST_ENV = "DOCLENZ_IMP21_FORCE_NO_DIST_RELEASES"
_IMP23_FORCE_NO_DIST_ENV = "DOCLENZ_IMP23_FORCE_NO_DIST_RELEASES"


def _extract_embedded_installer_payload(
    installer: Path, destination: Path, version: str
) -> Path:
    """Extrae el update embebido del instalador sin alterar el ZIP original."""

    member = f"doclenz-update-v{version}.zip"
    with zipfile.ZipFile(installer) as archive:
        names = archive.namelist()
        assert member in names, (member, names)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(archive.read(member))
    return destination


def _measure_footer_text(page: Any) -> str:
    locator = page.locator('[data-testid="footer-version"]')
    locator.wait_for(state="visible", timeout=30_000)
    return locator.inner_text().strip()


def _wait_footer_text(page: Any, expected: str, timeout: int = 30_000) -> None:
    page.wait_for_function(
        """(wanted) => document.querySelector('[data-testid="footer-version"]')
            ?.textContent?.trim() === wanted""",
        arg=expected,
        timeout=timeout,
    )


def _raw_health_version() -> str:
    status, headers, body = _raw_http("GET", "/api/v1/health")
    assert status == 200, status
    assert "application/json" in headers.get("content-type", "")
    payload = json.loads(body)
    return str(payload["version"])


def _resolve_imp23_release_packages(workdir: Path) -> dict[str, Any]:
    """Usa los paquetes finales reales si existen; si no, empaqueta 1.0.0.

    En modo ``dist-releases`` el update v1.0.0 se extrae del payload embebido
    del instalador final ``doclenz-installer-v1.0.0.zip`` hacia el workdir
    aislado (bytes identicos al miembro del ZIP y al update final, original sin
    modificar).
    ``DOCLENZ_IMP21_FORCE_NO_DIST_RELEASES=1`` o
    ``DOCLENZ_IMP23_FORCE_NO_DIST_RELEASES=1`` simula un clon limpio/CI sin
    tocar ni mover los ZIP reales de ``dist-releases/``.
    """

    releases_dir = workdir / "releases"
    releases_dir.mkdir(parents=True, exist_ok=True)
    dist_dir = PROJECT_ROOT / "dist-releases"
    source_update = dist_dir / _IMP23_UPDATE_NAME
    source_installer = dist_dir / _IMP23_INSTALLER_NAME
    existing_before: dict[str, tuple[int, str]] = {}
    if source_update.is_file():
        existing_before["update"] = (
            source_update.stat().st_size,
            _sha256_bytes(source_update.read_bytes()),
        )
    if source_installer.is_file():
        existing_before["installer"] = (
            source_installer.stat().st_size,
            _sha256_bytes(source_installer.read_bytes()),
        )
    forced_absence = any(
        os.environ.get(name, "").strip().lower() in {"1", "true", "yes"}
        for name in (_IMP21_FORCE_NO_DIST_ENV, _IMP23_FORCE_NO_DIST_ENV)
    )
    dist_present = source_update.is_file() and source_installer.is_file()
    if not forced_absence and dist_present:
        assert source_update.stat().st_size == _IMP23_UPDATE_BYTES
        assert _sha256_bytes(source_update.read_bytes()) == _IMP23_UPDATE_SHA256
        assert source_installer.stat().st_size == _IMP23_INSTALLER_BYTES
        assert _sha256_bytes(source_installer.read_bytes()) == _IMP23_INSTALLER_SHA256
        installer_copy = releases_dir / source_installer.name
        shutil.copy2(source_installer, installer_copy)
        assert _sha256_bytes(installer_copy.read_bytes()) == _IMP23_INSTALLER_SHA256
        update_copy = _extract_embedded_installer_payload(
            installer_copy,
            releases_dir / _IMP23_EMBEDDED_PAYLOAD_NAME,
            "1.0.0",
        )
        assert update_copy.stat().st_size == _IMP23_EMBEDDED_PAYLOAD_BYTES
        assert _sha256_bytes(update_copy.read_bytes()) == _IMP23_EMBEDDED_PAYLOAD_SHA256
        assert update_copy.read_bytes() == source_update.read_bytes()
        return {
            "source": "dist-releases",
            "forced_absence": False,
            "dist_releases_present": True,
            "embedded_payload_extracted": True,
            "existing_before": existing_before,
            "source_update": source_update,
            "source_installer": source_installer,
            "update_copy": update_copy,
            "installer_copy": installer_copy,
            "expected_update_sha256": _IMP23_EMBEDDED_PAYLOAD_SHA256,
            "expected_update_bytes": _IMP23_EMBEDDED_PAYLOAD_BYTES,
            "expected_installer_sha256": _IMP23_INSTALLER_SHA256,
            "expected_installer_bytes": _IMP23_INSTALLER_BYTES,
        }

    generated_dir = workdir / "generated-releases"
    built = _build_release(generated_dir, version="1.0.0")
    update_copy = built["update_zip"]
    installer_copy = built["installer_zip"]
    assert update_copy.resolve().is_relative_to(workdir.resolve()), update_copy
    assert installer_copy.resolve().is_relative_to(workdir.resolve()), installer_copy
    assert update_copy.resolve().parent != dist_dir.resolve()
    assert installer_copy.resolve().parent != dist_dir.resolve()
    return {
        "source": (
            "generated-forced-absence"
            if forced_absence
            else "generated-missing-dist-releases"
        ),
        "forced_absence": forced_absence,
        "dist_releases_present": dist_present,
        "embedded_payload_extracted": False,
        "existing_before": existing_before,
        "source_update": source_update,
        "source_installer": source_installer,
        "update_copy": update_copy,
        "installer_copy": installer_copy,
        "expected_update_sha256": None,
        "expected_update_bytes": None,
        "expected_installer_sha256": None,
        "expected_installer_bytes": None,
    }


def test_imp24_ca03_real_release_update_106_to_107_8000() -> None:
    workdir = _make_workdir("prod-imp23-real")
    process: subprocess.Popen[Any] | None = None
    try:
        package = _resolve_imp23_release_packages(workdir)
        update_copy = package["update_copy"]
        installer_copy = package["installer_copy"]

        update_info = _validate_update_zip(update_copy, "1.0.0")
        if package["expected_update_sha256"] is not None:
            assert update_info["zip_sha256"] == package["expected_update_sha256"]
            assert update_info["zip_bytes"] == package["expected_update_bytes"]
        with zipfile.ZipFile(update_copy) as archive:
            update_names = archive.namelist()
            manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
            assert manifest["version"] == "1.0.0", manifest["version"]
            assert archive.read("VERSION") == b"1.0.0\n"
            prohibited = [name for name in update_names if _is_prohibited_entry(name)]
            assert prohibited == [], prohibited
            assert "Generar-Release.bat" not in update_names
            assert "backend/app/modules/auth/routes.py" in update_names
            assert "backend/app/modules/settings/updater.py" in update_names
            assert "backend/app/adapters/embeddings/model_assets.py" in update_names
            assert "tools/dist/Iniciar-DocLenz.vbs" in update_names
            assert "tools/dist/Detener-DocLenz.bat" in update_names
            assert "tools/dist/README-INSTALACION.txt" in update_names
            lowered_names = {name.lower() for name in update_names}
            for excluded in _EXCLUDED_UPDATE_DIST:
                assert excluded not in lowered_names, excluded
            expected_file_count = len(manifest["files"])
            expected_total_bytes = sum(int(item["size"]) for item in manifest["files"])

        installer_info = _validate_installer_zip(installer_copy, update_copy, "1.0.0")
        assert installer_info["entries"] == 4, installer_info
        assert installer_info["payload_sha256"] == update_info["zip_sha256"]
        if package["expected_installer_bytes"] is not None:
            assert installer_info["installer_bytes"] == package["expected_installer_bytes"]
        with zipfile.ZipFile(installer_copy) as archive:
            installer_names = archive.namelist()
            assert set(installer_names) == {
                "Instalar-DocLenz.bat",
                "scripts/install-doclenz.ps1",
                "README-INSTALACION.txt",
                "doclenz-update-v1.0.0.zip",
            }, installer_names
            installer_script_text = archive.read("scripts/install-doclenz.ps1").decode("utf-8")
            assert "0.13.15" in installer_script_text
            assert (
                "acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c"
                in installer_script_text
            )
            assert "app.modules.auth.bootstrap" in installer_script_text
            for marker in (
                "app.adapters.ocr.model_assets",
                "app.adapters.embeddings.model_assets",
                "FASTEMBED_CACHE_PATH",
                "Iniciar-DocLenz.vbs",
                "Detener-DocLenz.bat",
                "tools/dist/",
            ):
                assert marker in installer_script_text, marker
            assert "tools/dist/generar-release.bat" in installer_script_text.lower()
            audit_dir = workdir / "audit"
            audit_dir.mkdir()
            (audit_dir / "install-doclenz.ps1").write_bytes(
                archive.read("scripts/install-doclenz.ps1")
            )
        with zipfile.ZipFile(update_copy) as archive:
            (audit_dir / "apply-update.ps1").write_bytes(
                archive.read("tools/dist/apply-update.ps1")
            )
        parse_lines = _parse_powershell_scripts(
            [audit_dir / "install-doclenz.ps1", audit_dir / "apply-update.ps1"]
        )

        root = _prepare_isolated_app_root(workdir, initial_version="0.9.9")
        app_root: Path = root["app_root"]
        storage: Path = root["storage"]
        backups_dir: Path = root["backups_dir"]
        env_file: Path = root["env_file"]
        sentinel: Path = root["sentinel"]
        env_before = env_file.read_bytes()
        sentinel_before = sentinel.read_bytes()
        backups_before = sorted(path.name for path in backups_dir.iterdir())
        staging_dir = app_root / ".update-staging"

        manifest_fixtures, fixtures_dir = _provision(
            workdir / "fixtures-only",
            storage=workdir / "fixture-storage",
            db_file=workdir / "fixture-db.sqlite3",
        )
        process, _log = _start_production_server(
            workdir,
            app_root=app_root,
            db_file=root["db_file"],
            storage=storage,
            frontend_dist=PROJECT_ROOT / "frontend" / "dist",
        )
        admin = ApiClient.login(PROD_ORIGIN, ADMIN_USERNAME, ADMIN_PASSWORD)
        user = ApiClient.login(PROD_ORIGIN, USER_USERNAME, USER_PASSWORD)
        document_id = _upload_synthetic_document(admin, fixtures_dir, manifest_fixtures)
        document_before = _wait_receipt_ready(admin, document_id)
        users_before = expect(admin.request("GET", "/api/v1/users"), 200).json()
        documents_before = expect(admin.request("GET", "/api/v1/documents"), 200).json()

        browser_events: dict[str, list[str]] = {}
        captures: dict[str, Any] = {}
        observations: dict[str, Any] = {}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)
            context, page, events = _tracked_page(browser)
            browser_events = events
            try:
                _login_ui(page, ADMIN_USERNAME, ADMIN_PASSWORD)
                _open_settings_system(page)
                section = page.locator('[data-testid="settings-update-section"]')
                section.wait_for(state="visible", timeout=30_000)
                version = page.locator('[data-testid="update-current-version"]')
                version.wait_for(state="visible", timeout=30_000)
                assert version.inner_text().strip() == "Versión actual: v0.9.9"
                _wait_footer_text(page, "DocLenz v0.9.9")
                assert _raw_health_version() == "0.9.9"
                captures["before"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-imp23-update-before-1440-light.png"
                )
                file_input = page.locator('[data-testid="settings-update-file"]')
                apply_button = page.locator('[data-testid="update-apply"]')

                with page.expect_response(
                    lambda response: "/api/v1/settings/update/inspect" in response.url
                    and response.request.method == "POST",
                    timeout=120_000,
                ) as inspect_response:
                    file_input.set_input_files(str(update_copy))
                inspected = inspect_response.value
                assert inspected.status == 200, inspected.text()
                body_inspect = inspected.json()
                assert body_inspect == {
                    "valid": True,
                    "current_version": "0.9.9",
                    "target_version": "1.0.0",
                    "file_count": expected_file_count,
                    "total_bytes": expected_total_bytes,
                    "sha256_verified": True,
                    "is_same_version": False,
                    "is_downgrade": False,
                }, body_inspect
                card = page.locator('[data-testid="update-inspect-card"]')
                card.wait_for(state="visible", timeout=30_000)
                card_text = card.inner_text()
                assert "doclenz-update-v1.0.0.zip" in card_text, card_text
                assert "v0.9.9 → v1.0.0" in card_text, card_text
                assert f"{expected_file_count} archivos" in card_text, card_text
                assert "Integridad SHA-256 verificada" in card_text, card_text
                assert page.locator('[data-testid="update-same-version-warning"]').count() == 0
                assert page.locator('[data-testid="update-downgrade-warning"]').count() == 0
                assert apply_button.is_enabled()
                captures["inspect_card"] = _screenshot(
                    page,
                    f"{EVIDENCE_PREFIX}-imp23-update-inspect-card-1440-light.png",
                )
                observations["inspect"] = body_inspect

                apply_button.click()
                dialog = page.locator('[data-testid="settings-update-confirm-dialog"]')
                dialog.wait_for(state="visible", timeout=30_000)
                assert dialog.get_attribute("role") == "dialog"
                assert dialog.get_attribute("aria-modal") == "true"
                dialog_text = dialog.inner_text()
                assert "respaldo preventivo" in dialog_text.lower(), dialog_text
                page.add_init_script(
                    "sessionStorage.setItem('doclenz.e2eReloadCount', "
                    "String(Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0') + 1));"
                )
                with page.expect_response(
                    lambda response: "/api/v1/settings/update/apply" in response.url
                    and response.request.method == "POST",
                    timeout=180_000,
                ) as apply_response:
                    dialog.locator('[data-testid="update-confirm-apply"]').click()
                applied_response = apply_response.value
                assert applied_response.status == 200, applied_response.text()
                applied_body = applied_response.json()
                assert applied_body == {
                    "status": "applied",
                    "previous_version": "0.9.9",
                    "target_version": "1.0.0",
                    "backup_created": True,
                    "restart_required": False,
                }, applied_body
                page.wait_for_function(
                    "() => Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0') >= 1",
                    timeout=60_000,
                )
                assert int(
                    page.evaluate(
                        "() => Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0')"
                    )
                ) >= 1
                page.wait_for_load_state("domcontentloaded", timeout=30_000)
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                assert page.url == PROD_ORIGIN + "/settings", page.url
                page.locator("#settings-tab-system").click()
                page.locator("#settings-panel-system").wait_for(state="visible", timeout=30_000)
                applied_banner = page.locator('[data-testid="update-applied"]')
                applied_banner.wait_for(state="visible", timeout=30_000)
                assert applied_banner.inner_text().strip() == (
                    "Actualización aplicada. Nueva versión: v1.0.0."
                )
                assert apply_button.is_disabled() is True
                page.wait_for_function(
                    """() => document.querySelector('[data-testid="update-current-version"]')
                        ?.textContent.trim() === 'Versión actual: v1.0.0'""",
                    timeout=30_000,
                )
                assert version.inner_text().strip() == "Versión actual: v1.0.0"
                captures["applied"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-imp23-update-applied-1440-light.png"
                )
                observations["apply"] = applied_body
                observations["auto_reload_observed"] = True
                _wait_footer_text(page, "DocLenz v1.0.0")
                observations["footer_version_after_auto_reload"] = "DocLenz v1.0.0"
                assert _raw_health_version() == "1.0.0"

                assert (app_root / "VERSION").read_bytes() == b"1.0.0\n"
                assert env_file.read_bytes() == env_before
                assert sentinel.read_bytes() == sentinel_before
                backups_after = sorted(path.name for path in backups_dir.iterdir())
                new_backups = sorted(set(backups_after) - set(backups_before))
                assert len(new_backups) == 1, new_backups
                preventive = backups_dir / new_backups[0]
                assert re.fullmatch(r"doclenz-backup-\d{8}-\d{2,}\.zip", new_backups[0])
                assert preventive.is_file() and preventive.stat().st_size > 512
                with zipfile.ZipFile(preventive) as backup_archive:
                    assert backup_archive.testzip() is None
                    assert "metadata.json" in backup_archive.namelist()
                assert not staging_dir.exists() or list(staging_dir.iterdir()) == []
                status_file = app_root / ".update-status.json"
                assert json.loads(status_file.read_text(encoding="utf-8"))["status"] == "applied"

                status_after = expect(
                    admin.request("GET", "/api/v1/settings/update/status"), 200
                ).json()
                assert status_after == {
                    "current_version": "1.0.0",
                    "update_supported": True,
                    "last_update_status": "applied",
                }, status_after
                assert expect(admin.request("GET", "/api/v1/users"), 200).json() == users_before
                assert (
                    expect(admin.request("GET", "/api/v1/documents"), 200).json()
                    == documents_before
                )
                assert (
                    expect(admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
                    == document_before
                )

                page.reload(wait_until="domcontentloaded")
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                _wait_footer_text(page, "DocLenz v1.0.0")
                _open_settings_system(page)
                version.wait_for(state="visible", timeout=30_000)
                page.wait_for_function(
                    """() => document.querySelector('[data-testid="update-current-version"]')
                        ?.textContent.trim() === 'Versión actual: v1.0.0'""",
                    timeout=30_000,
                )
                captures["reloaded"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-imp23-update-reloaded-1440-light.png"
                )
                page.set_viewport_size({"width": 360, "height": 800})
                _set_theme(page, "dark")
                _set_language(page, "English", "en")
                assert version.inner_text().strip() == "Current version: v1.0.0"
                overflow_360 = _measure_overflow(page)
                assert overflow_360 == 0, overflow_360
                captures["applied_360_en_dark"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-imp23-update-applied-360x800-dark-en.png"
                )
                assert events["page_errors"] == [], events["page_errors"]
                assert events["server_errors"] == [], events["server_errors"]
                expect(user.request("GET", "/api/v1/settings/update/status"), 403)
            finally:
                context.close()
                browser.close()

        for label, path in (
            ("update", package["source_update"]),
            ("installer", package["source_installer"]),
        ):
            if label in package["existing_before"]:
                size_before, sha_before = package["existing_before"][label]
                assert path.stat().st_size == size_before, label
                assert _sha256_bytes(path.read_bytes()) == sha_before, label
        details = {
            "workdir": workdir.relative_to(PROJECT_ROOT).as_posix(),
            "package_source": package["source"],
            "forced_absence": package["forced_absence"],
            "dist_releases_present": package["dist_releases_present"],
            "embedded_payload_extracted": package.get("embedded_payload_extracted", False),
            "generated_in_workdir": package["source"] != "dist-releases",
            "repo_dist_releases_untouched": True,
            "source_zip_unmodified": True,
            "update_zip": {
                **update_info,
                "expected_sha256": package["expected_update_sha256"],
                "expected_bytes": package["expected_update_bytes"],
                "manifest_version": manifest["version"],
                "prohibited_entries": len(prohibited),
                "auth_and_updater_included": True,
                "provisioning_and_silent_scripts_included": True,
            },
            "installer_zip": {
                **installer_info,
                "expected_sha256": package["expected_installer_sha256"],
                "expected_bytes": package["expected_installer_bytes"],
                "entries_list": sorted(installer_names),
                "payload_identical": True,
                "bootstrap_admin_and_uv_pinned": True,
                "provisioning_scripts_present": True,
            },
            "powershell_parser": parse_lines,
            "expected_file_count": expected_file_count,
            "expected_total_bytes": expected_total_bytes,
            "observations": observations,
            "env_sha256_before": _sha256_bytes(env_before),
            "env_marker_preserved": env_file.read_bytes() == env_before,
            "sentinel_preserved": sentinel.read_bytes() == sentinel_before,
            "version_after": (app_root / "VERSION").read_text(encoding="utf-8").strip(),
            "preventive_backup": new_backups[0],
            "backups_count_after": len(backups_after),
            "update_staging_clean": not staging_dir.exists() or list(staging_dir.iterdir()) == [],
            "users_preserved": True,
            "documents_preserved": True,
            "document_id": document_id,
            "admin_page_errors": browser_events.get("page_errors", []),
            "admin_5xx": browser_events.get("server_errors", []),
            "captures": captures,
        }
        _write_evidence_json(f"{EVIDENCE_PREFIX}-imp24-ca03-real-update.json", details)
    finally:
        teardown_note = _stop_production_server(process)
        assert teardown_note == f"port {PROD_PORT}: 0 listeners"
        _cleanup_workdir(workdir)

# ---------------------------------------------------------------------------
# IMP24-T03: paquetes finales reales de dist-releases/ (instalador limpio
# v1.0.0 con payload embebido + update v1.0.0) y actualizacion real 1 paso.
# Los ZIP solo se copian a workdir aislado; los originales no se modifican.
# ---------------------------------------------------------------------------

_IMP23_REAL_PACKAGES = {
    _IMP23_INSTALLER_NAME: (_IMP23_INSTALLER_BYTES, _IMP23_INSTALLER_SHA256),
    _IMP23_UPDATE_NAME: (_IMP23_UPDATE_BYTES, _IMP23_UPDATE_SHA256),
}


def _copy_real_imp23_packages(workdir: Path) -> dict[str, Any]:
    releases_dir = workdir / "releases"
    releases_dir.mkdir(parents=True, exist_ok=True)
    dist_dir = PROJECT_ROOT / "dist-releases"
    sources: dict[str, Path] = {}
    copies: dict[str, Path] = {}
    existing_before: dict[str, tuple[int, str]] = {}
    for name, (expected_size, expected_sha) in _IMP23_REAL_PACKAGES.items():
        source = dist_dir / name
        assert source.is_file(), f"falta el paquete real {name} en dist-releases"
        assert source.stat().st_size == expected_size, (name, source.stat().st_size)
        assert _sha256_bytes(source.read_bytes()) == expected_sha, name
        destination = releases_dir / name
        shutil.copy2(source, destination)
        assert destination.stat().st_size == expected_size, (name, destination.stat().st_size)
        assert _sha256_bytes(destination.read_bytes()) == expected_sha, name
        sources[name] = source
        copies[name] = destination
        existing_before[name] = (
            source.stat().st_size,
            _sha256_bytes(source.read_bytes()),
        )
    return {
        "sources": sources,
        "copies": copies,
        "existing_before": existing_before,
    }


def _assert_imp23_sources_unmodified(packages: dict[str, Any]) -> None:
    for name, path in packages["sources"].items():
        size_before, sha_before = packages["existing_before"][name]
        assert path.stat().st_size == size_before, name
        assert _sha256_bytes(path.read_bytes()) == sha_before, name


def test_imp24_ca03_release_packages_dist_releases() -> None:
    workdir = _make_workdir("imp24-packages")
    try:
        packages = _copy_real_imp23_packages(workdir)
        copies = packages["copies"]
        update_106 = copies[_IMP23_UPDATE_NAME]
        installer_106 = copies[_IMP23_INSTALLER_NAME]

        info_update = _validate_update_zip(update_106, "1.0.0")
        assert info_update["entries"] == 118, info_update
        assert info_update["file_count"] == 117, info_update
        assert info_update["zip_bytes"] == _IMP23_UPDATE_BYTES
        assert info_update["zip_sha256"] == _IMP23_UPDATE_SHA256
        embedded_payload = _extract_embedded_installer_payload(
            installer_106,
            workdir / "embedded" / _IMP23_EMBEDDED_PAYLOAD_NAME,
            "1.0.0",
        )
        assert embedded_payload.stat().st_size == _IMP23_EMBEDDED_PAYLOAD_BYTES
        assert _sha256_bytes(embedded_payload.read_bytes()) == _IMP23_EMBEDDED_PAYLOAD_SHA256
        assert embedded_payload.read_bytes() == update_106.read_bytes(), (
            "embedded payload must be byte-identical to the update"
        )
        info_embedded = _validate_update_zip(embedded_payload, "1.0.0")
        assert info_embedded["entries"] == 118, info_embedded
        assert info_embedded["file_count"] == 117, info_embedded
        info_installer = _validate_installer_zip(installer_106, embedded_payload, "1.0.0")
        assert info_installer["entries"] == 4, info_installer
        assert info_installer["payload_sha256"] == _IMP23_EMBEDDED_PAYLOAD_SHA256
        assert info_installer["installer_bytes"] == _IMP23_INSTALLER_BYTES

        with zipfile.ZipFile(update_106) as archive:
            names = archive.namelist()
            manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
            updater = archive.read("backend/app/modules/settings/updater.py").decode("utf-8")
            main_py = archive.read("backend/app/main.py").decode("utf-8")
            search_service = archive.read("backend/app/modules/search/service.py").decode("utf-8")
            apply_ps1 = archive.read("tools/dist/apply-update.ps1").decode("utf-8")
            bat = archive.read("tools/dist/Iniciar-DocLenz.bat").decode("utf-8")
            vbs = archive.read("tools/dist/Iniciar-DocLenz.vbs").decode("utf-8")
            detener = archive.read("tools/dist/Detener-DocLenz.bat").decode("utf-8")
            readme_payload = archive.read("tools/dist/README-INSTALACION.txt")
            frontend_files = [name for name in names if name.startswith("frontend/dist/")]
            frontend_assets = [
                name for name in names if name.startswith("frontend/dist/assets/")
            ]
            asset_text = "\n".join(
                archive.read(name).decode("utf-8", errors="ignore")
                for name in frontend_assets
            )
            prohibited = [name for name in names if _is_prohibited_entry(name)]
            assert prohibited == [], prohibited
            assert len(frontend_files) >= 4 and len(frontend_assets) >= 2, frontend_files
            assert "footer-version" in asset_text
            assert "search-exact" in asset_text
            assert "search-field" in asset_text
            assert "update-progress-bar" in asset_text
            lowered_names = {name.lower() for name in names}
            assert not any(
                name in lowered_names for name in _EXCLUDED_UPDATE_DIST
            ), sorted(_EXCLUDED_UPDATE_DIST)
            assert "Generar-Release.bat" not in names
            assert "tools/dist/README-INSTALACION.txt" in names
            assert manifest["version"] == "1.0.0"
            assert archive.read("VERSION") == b"1.0.0\n"
            for required in (
                "backend/app/adapters/embeddings/model_assets.py",
                "backend/app/adapters/ocr/model_assets.py",
                "backend/app/modules/search/service.py",
                "backend/app/modules/search/routes.py",
                "tools/dist/Iniciar-DocLenz.vbs",
                "tools/dist/Detener-DocLenz.bat",
                "tools/dist/apply-update.ps1",
                "tools/dist/README-INSTALACION.txt",
            ):
                assert required in names, required
            assert "run_exact_search" in search_service and "exact_match_needle" in search_service
            assert "receipt_field_values" in search_service
            assert "run_structured_search" in search_service
            assert "receipt_display_title" in archive.read(
                "backend/app/modules/search/structured.py"
            ).decode("utf-8")
            assert '"tools/dist/"' in updater
            assert "tools/dist/generar-release.bat" in updater
            assert "UPDATE_WHITELIST_PREFIXES" in updater
            assert "UPDATE_WHITELIST_EXACT" in updater
            assert '"tools/dist/Iniciar-DocLenz.vbs"' not in updater
            assert '"tools/dist/Detener-DocLenz.bat"' not in updater
            assert "_resolve_managed_update_script" in updater
            assert "version: str" in main_py and "read_app_version" in main_py
            for marker in (
                "app.adapters.ocr.model_assets",
                "app.adapters.embeddings.model_assets",
                "FASTEMBED_CACHE_PATH",
                "Iniciar-DocLenz.vbs",
                "Detener-DocLenz.bat",
                "tools/dist/",
            ):
                assert marker in apply_ps1, marker
            assert "tools/dist/generar-release.bat" in apply_ps1.lower()
            assert "invoke-expression" not in apply_ps1.lower()
            assert "--no-browser" in bat and "DOCLENZ_PORT" in bat
            assert "WindowStyle Hidden" in bat and "data\\logs" in bat
            assert "WshShell.Run" in vbs and ", 0, False" in vbs
            assert ".venv" in detener and "python.exe" in detener
            audit_dir = workdir / "audit"
            audit_dir.mkdir()
            (audit_dir / "apply-update.ps1").write_bytes(
                archive.read("tools/dist/apply-update.ps1")
            )
        with zipfile.ZipFile(installer_106) as archive:
            install_ps1 = archive.read("scripts/install-doclenz.ps1").decode("utf-8")
            readme = archive.read("README-INSTALACION.txt").decode("utf-8")
            installer_names = sorted(archive.namelist())
            assert set(installer_names) == {
                "Instalar-DocLenz.bat",
                "scripts/install-doclenz.ps1",
                "README-INSTALACION.txt",
                "doclenz-update-v1.0.0.zip",
            }, installer_names
            assert "invoke-expression" not in install_ps1.lower()
            for marker in (
                "0.13.15",
                "acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c",
                "app.modules.auth.bootstrap",
                "app.adapters.ocr.model_assets",
                "app.adapters.embeddings.model_assets",
                "FASTEMBED_CACHE_PATH",
                "Iniciar-DocLenz.vbs",
                "Detener-DocLenz.bat",
                "tools/dist/",
            ):
                assert marker in install_ps1, marker
            assert "tools/dist/generar-release.bat" in install_ps1.lower()
            for marker in (
                "PP-OCRv6",
                "data/models/ocr",
                "data/models/embeddings",
                "data/logs/doclenz.log",
                "Detener DocLenz",
                "v1.0.2 a v1.0.3",
                "v1.0.4, v1.0.5, v1.0.6 y v1.0.7",
                "DocLenz v1.0.0",
            ):
                assert marker in readme, marker
            (audit_dir / "install-doclenz.ps1").write_bytes(
                archive.read("scripts/install-doclenz.ps1")
            )
        parse_lines = _parse_powershell_scripts(
            [audit_dir / "install-doclenz.ps1", audit_dir / "apply-update.ps1"]
        )

        with zipfile.ZipFile(update_106) as archive_106, zipfile.ZipFile(
            embedded_payload
        ) as archive_embedded:
            names_106 = set(archive_106.namelist()) - {"manifest.json"}
            names_embedded = set(archive_embedded.namelist()) - {"manifest.json"}
            assert names_106 == names_embedded
            differing_files = [
                name
                for name in sorted(names_106)
                if archive_106.read(name) != archive_embedded.read(name)
            ]
            assert differing_files == [], differing_files
            manifest_106 = json.loads(archive_106.read("manifest.json").decode("utf-8"))
            manifest_embedded = json.loads(
                archive_embedded.read("manifest.json").decode("utf-8")
            )
            assert manifest_106["version"] == "1.0.0"
            assert manifest_embedded["version"] == "1.0.0"
            assert manifest_106["built_at"] == manifest_embedded["built_at"]
            files_106 = {item["path"]: item for item in manifest_106["files"]}
            files_embedded = {item["path"]: item for item in manifest_embedded["files"]}
            assert set(files_106) == set(files_embedded)
            differing_records = [
                path for path in sorted(files_106) if files_106[path] != files_embedded[path]
            ]
            assert differing_records == [], differing_records
            assert archive_106.read("tools/dist/apply-update.ps1") == archive_embedded.read(
                "tools/dist/apply-update.ps1"
            )
            assert archive_106.read("tools/dist/README-INSTALACION.txt") == readme_payload

        _assert_imp23_sources_unmodified(packages)
        details = {
            "workdir": workdir.relative_to(PROJECT_ROOT).as_posix(),
            "package_source": "dist-releases",
            "update_106": info_update,
            "installer_106": info_installer,
            "installer_106_embedded_payload": info_embedded,
            "installer_106_entries": installer_names,
            "update_106_entries": len(names),
            "update_106_files": len(manifest["files"]),
            "update_106_manifest_version": manifest["version"],
            "update_106_version_file": "1.0.0",
            "update_106_prohibited": 0,
            "update_106_generar_release": False,
            "update_106_excluded_tools_dist_absent": True,
            "update_106_tools_dist_readme": True,
            "embedded_payload_v106_entries": info_embedded["entries"],
            "embedded_payload_v106_files": info_embedded["file_count"],
            "embedded_payload_identical_to_update": True,
            "embedded_payload_differs_from_update_in": differing_files,
            "embedded_payload_manifest_differs_in": differing_records,
            "embedded_payload_whitelist_and_worker_synced": True,
            "update_106_new_markers": {
                "updater_force_exit": "_watchdog_force_exit" in updater and "os._exit(0)" in updater,
                "health_version": True,
                "apply_update_provision_and_silent": True,
                "launcher_silent_vbs": True,
                "detener_confined_venv": True,
                "model_assets_included": True,
                "tools_dist_prefix_whitelist": True,
                "payload_worker_resolution": True,
                "exact_search_backend": "run_exact_search" in search_service,
                "field_search_backend": "receipt_field_values" in search_service,
                "field_search_ui_bundle": "search-field" in asset_text,
                "exact_search_ui_bundle": "search-exact" in asset_text,
                "update_progress_ui_bundle": "update-progress-bar" in asset_text,
                "frontend_dist_files": len(frontend_files),
                "frontend_dist_assets": len(frontend_assets),
                "footer_version_in_bundle": True,
            },
            "powershell_parser": parse_lines,
            "sources_unmodified": True,
        }
        _write_evidence_json(f"{EVIDENCE_PREFIX}-imp24-ca03-packages.json", details)
    finally:
        _cleanup_workdir(workdir)


def test_imp24_ca03_real_update_106_to_107_dist_releases_8000() -> None:
    workdir = _make_workdir("prod-imp23b-dist")
    process: subprocess.Popen[Any] | None = None
    try:
        packages = _copy_real_imp23_packages(workdir)
        update_copy = packages["copies"][_IMP23_UPDATE_NAME]
        installer_copy = packages["copies"][_IMP23_INSTALLER_NAME]

        update_info = _validate_update_zip(update_copy, "1.0.0")
        assert update_info["zip_sha256"] == _IMP23_UPDATE_SHA256
        assert update_info["zip_bytes"] == _IMP23_UPDATE_BYTES
        assert update_info["entries"] == 118, update_info
        assert update_info["file_count"] == 117, update_info
        with zipfile.ZipFile(update_copy) as archive:
            manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
            assert manifest["version"] == "1.0.0"
            assert archive.read("VERSION") == b"1.0.0\n"
            update_names = set(archive.namelist())
            assert "Generar-Release.bat" not in update_names
            assert "tools/dist/README-INSTALACION.txt" in update_names
            for excluded in _EXCLUDED_UPDATE_DIST:
                assert not any(name.lower() == excluded for name in update_names), excluded
            expected_file_count = len(manifest["files"])
            expected_total_bytes = sum(int(item["size"]) for item in manifest["files"])
            readme_payload = archive.read("tools/dist/README-INSTALACION.txt")
            apply_payload = archive.read("tools/dist/apply-update.ps1")
            audit_dir = workdir / "audit"
            audit_dir.mkdir()
            (audit_dir / "apply-update.ps1").write_bytes(apply_payload)
        embedded_payload = _extract_embedded_installer_payload(
            installer_copy,
            workdir / "embedded" / _IMP23_EMBEDDED_PAYLOAD_NAME,
            "1.0.0",
        )
        assert embedded_payload.stat().st_size == _IMP23_EMBEDDED_PAYLOAD_BYTES
        assert _sha256_bytes(embedded_payload.read_bytes()) == _IMP23_EMBEDDED_PAYLOAD_SHA256
        assert embedded_payload.read_bytes() == update_copy.read_bytes()
        embedded_info = _validate_update_zip(embedded_payload, "1.0.0")
        installer_info = _validate_installer_zip(installer_copy, embedded_payload, "1.0.0")
        assert installer_info["entries"] == 4, installer_info
        assert installer_info["payload_sha256"] == embedded_info["zip_sha256"]
        assert installer_info["installer_bytes"] == _IMP23_INSTALLER_BYTES
        with zipfile.ZipFile(installer_copy) as archive:
            (audit_dir / "install-doclenz.ps1").write_bytes(
                archive.read("scripts/install-doclenz.ps1")
            )
        parse_lines = _parse_powershell_scripts(
            [audit_dir / "install-doclenz.ps1", audit_dir / "apply-update.ps1"]
        )

        root = _prepare_isolated_app_root(workdir, initial_version="0.9.9")
        app_root: Path = root["app_root"]
        storage: Path = root["storage"]
        backups_dir: Path = root["backups_dir"]
        env_file: Path = root["env_file"]
        sentinel: Path = root["sentinel"]
        env_before = env_file.read_bytes()
        sentinel_before = sentinel.read_bytes()
        backups_before = sorted(path.name for path in backups_dir.iterdir())
        staging_dir = app_root / ".update-staging"

        manifest_fixtures, fixtures_dir = _provision(
            workdir / "fixtures-only",
            storage=workdir / "fixture-storage",
            db_file=workdir / "fixture-db.sqlite3",
        )
        process, _log = _start_production_server(
            workdir,
            app_root=app_root,
            db_file=root["db_file"],
            storage=storage,
            frontend_dist=PROJECT_ROOT / "frontend" / "dist",
        )
        admin = ApiClient.login(PROD_ORIGIN, ADMIN_USERNAME, ADMIN_PASSWORD)
        user = ApiClient.login(PROD_ORIGIN, USER_USERNAME, USER_PASSWORD)
        document_id = _upload_synthetic_document(admin, fixtures_dir, manifest_fixtures)
        document_before = _wait_receipt_ready(admin, document_id)
        users_before = expect(admin.request("GET", "/api/v1/users"), 200).json()
        documents_before = expect(admin.request("GET", "/api/v1/documents"), 200).json()

        assert _raw_health_version() == "0.9.9"
        public_status, _public_headers, public_body = _raw_http("GET", "/api/v1/health")
        assert public_status == 200
        assert json.loads(public_body)["version"] == "0.9.9"

        browser_events: dict[str, list[str]] = {}
        user_events: dict[str, list[str]] = {}
        captures: dict[str, Any] = {}
        observations: dict[str, Any] = {}
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)
            context, page, events = _tracked_page(browser)
            browser_events = events
            try:
                page.goto(PROD_ORIGIN + "/login", wait_until="domcontentloaded")
                page.wait_for_selector("footer.footer", timeout=30_000)
                assert _measure_footer_text(page) == "DocLenz v0.9.9"
                _login_ui(page, ADMIN_USERNAME, ADMIN_PASSWORD)
                _wait_footer_text(page, "DocLenz v0.9.9")
                _open_settings_system(page)
                section = page.locator('[data-testid="settings-update-section"]')
                section.wait_for(state="visible", timeout=30_000)
                version = page.locator('[data-testid="update-current-version"]')
                version.wait_for(state="visible", timeout=30_000)
                assert version.inner_text().strip() == "Versión actual: v0.9.9"
                captures["before"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-imp23-update-before-1440-light.png"
                )
                file_input = page.locator('[data-testid="settings-update-file"]')
                apply_button = page.locator('[data-testid="update-apply"]')

                with page.expect_response(
                    lambda response: "/api/v1/settings/update/inspect" in response.url
                    and response.request.method == "POST",
                    timeout=120_000,
                ) as inspect_response:
                    file_input.set_input_files(str(update_copy))
                inspected = inspect_response.value
                assert inspected.status == 200, inspected.text()
                body_inspect = inspected.json()
                assert body_inspect == {
                    "valid": True,
                    "current_version": "0.9.9",
                    "target_version": "1.0.0",
                    "file_count": expected_file_count,
                    "total_bytes": expected_total_bytes,
                    "sha256_verified": True,
                    "is_same_version": False,
                    "is_downgrade": False,
                }, body_inspect
                card = page.locator('[data-testid="update-inspect-card"]')
                card.wait_for(state="visible", timeout=30_000)
                card_text = card.inner_text()
                assert "doclenz-update-v1.0.0.zip" in card_text, card_text
                assert "v0.9.9 → v1.0.0" in card_text, card_text
                assert f"{expected_file_count} archivos" in card_text, card_text
                assert "Integridad SHA-256 verificada" in card_text, card_text
                assert page.locator('[data-testid="update-same-version-warning"]').count() == 0
                assert page.locator('[data-testid="update-downgrade-warning"]').count() == 0
                assert apply_button.is_enabled()
                captures["inspect_card"] = _screenshot(
                    page,
                    f"{EVIDENCE_PREFIX}-imp23-update-inspect-card-1440-light.png",
                )
                observations["inspect"] = body_inspect

                apply_button.click()
                dialog = page.locator('[data-testid="settings-update-confirm-dialog"]')
                dialog.wait_for(state="visible", timeout=30_000)
                assert dialog.get_attribute("role") == "dialog"
                assert dialog.get_attribute("aria-modal") == "true"
                dialog_text = dialog.inner_text()
                assert "respaldo preventivo" in dialog_text.lower(), dialog_text
                page.add_init_script(
                    "sessionStorage.setItem('doclenz.e2eReloadCount', "
                    "String(Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0') + 1));"
                )
                with page.expect_response(
                    lambda response: "/api/v1/settings/update/apply" in response.url
                    and response.request.method == "POST",
                    timeout=180_000,
                ) as apply_response:
                    dialog.locator('[data-testid="update-confirm-apply"]').click()
                applied_response = apply_response.value
                assert applied_response.status == 200, applied_response.text()
                applied_body = applied_response.json()
                assert applied_body == {
                    "status": "applied",
                    "previous_version": "0.9.9",
                    "target_version": "1.0.0",
                    "backup_created": True,
                    "restart_required": False,
                }, applied_body
                page.wait_for_function(
                    "() => Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0') >= 1",
                    timeout=60_000,
                )
                assert int(
                    page.evaluate(
                        "() => Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0')"
                    )
                ) >= 1
                page.wait_for_load_state("domcontentloaded", timeout=30_000)
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                assert page.url == PROD_ORIGIN + "/settings", page.url
                page.locator("#settings-tab-system").click()
                page.locator("#settings-panel-system").wait_for(state="visible", timeout=30_000)
                applied_banner = page.locator('[data-testid="update-applied"]')
                applied_banner.wait_for(state="visible", timeout=30_000)
                assert applied_banner.inner_text().strip() == (
                    "Actualización aplicada. Nueva versión: v1.0.0."
                )
                assert apply_button.is_disabled() is True
                page.wait_for_function(
                    """() => document.querySelector('[data-testid="update-current-version"]')
                        ?.textContent.trim() === 'Versión actual: v1.0.0'""",
                    timeout=30_000,
                )
                assert version.inner_text().strip() == "Versión actual: v1.0.0"
                _wait_footer_text(page, "DocLenz v1.0.0")
                assert _measure_footer_text(page) == "DocLenz v1.0.0"
                observations["footer_version_after_auto_reload"] = "DocLenz v1.0.0"
                assert _raw_health_version() == "1.0.0"
                observations["health_version_after_apply_public"] = "1.0.0"
                observations["auto_reload_observed"] = True
                captures["applied"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-imp23-update-applied-1440-light.png"
                )
                observations["apply"] = applied_body

                assert (app_root / "VERSION").read_bytes() == b"1.0.0\n"
                assert (
                    (app_root / "tools/dist/README-INSTALACION.txt").read_bytes()
                    == readme_payload
                )
                assert (app_root / "tools/dist/apply-update.ps1").read_bytes() == apply_payload
                assert (app_root / "tools/dist/Iniciar-DocLenz.vbs").is_file()
                assert (app_root / "tools/dist/Detener-DocLenz.bat").is_file()
                for excluded_name in (
                    "Generar-Release.bat",
                    "Instalar-DocLenz.bat",
                    "install-doclenz.ps1",
                ):
                    assert not (app_root / "tools" / "dist" / excluded_name).exists()
                assert env_file.read_bytes() == env_before
                assert sentinel.read_bytes() == sentinel_before
                backups_after = sorted(path.name for path in backups_dir.iterdir())
                new_backups = sorted(set(backups_after) - set(backups_before))
                assert len(new_backups) == 1, new_backups
                preventive = backups_dir / new_backups[0]
                assert re.fullmatch(r"doclenz-backup-\d{8}-\d{2,}\.zip", new_backups[0])
                assert preventive.is_file() and preventive.stat().st_size > 512
                with zipfile.ZipFile(preventive) as backup_archive:
                    assert backup_archive.testzip() is None
                    assert "metadata.json" in backup_archive.namelist()
                assert not staging_dir.exists() or list(staging_dir.iterdir()) == []
                status_file = app_root / ".update-status.json"
                assert json.loads(status_file.read_text(encoding="utf-8"))["status"] == "applied"

                status_after = expect(
                    admin.request("GET", "/api/v1/settings/update/status"), 200
                ).json()
                assert status_after == {
                    "current_version": "1.0.0",
                    "update_supported": True,
                    "last_update_status": "applied",
                }, status_after
                assert expect(admin.request("GET", "/api/v1/users"), 200).json() == users_before
                assert (
                    expect(admin.request("GET", "/api/v1/documents"), 200).json()
                    == documents_before
                )
                assert (
                    expect(admin.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
                    == document_before
                )

                page.reload(wait_until="domcontentloaded")
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                _wait_footer_text(page, "DocLenz v1.0.0")
                _open_settings_system(page)
                version.wait_for(state="visible", timeout=30_000)
                page.wait_for_function(
                    """() => document.querySelector('[data-testid="update-current-version"]')
                        ?.textContent.trim() === 'Versión actual: v1.0.0'""",
                    timeout=30_000,
                )
                captures["reloaded"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-imp23-update-reloaded-1440-light.png"
                )
                page.set_viewport_size({"width": 360, "height": 800})
                _set_theme(page, "dark")
                _set_language(page, "English", "en")
                assert version.inner_text().strip() == "Current version: v1.0.0"
                assert _measure_footer_text(page) == "DocLenz v1.0.0"
                footer_aria = page.locator('[data-testid="footer-version"]').get_attribute(
                    "aria-label"
                )
                assert footer_aria == "DocLenz version: v1.0.0", footer_aria
                overflow_360 = _measure_overflow(page)
                assert overflow_360 == 0, overflow_360
                captures["applied_360_en_dark"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-imp23-update-applied-360x800-dark-en.png"
                )
                assert events["page_errors"] == [], events["page_errors"]
                assert events["server_errors"] == [], events["server_errors"]
            finally:
                context.close()

            user_context, user_page, user_tracked = _tracked_page(browser)
            user_events = user_tracked
            try:
                _login_ui(user_page, USER_USERNAME, USER_PASSWORD)
                user_page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                _wait_footer_text(user_page, "DocLenz v1.0.0")
                assert _measure_footer_text(user_page) == "DocLenz v1.0.0"
                missing_system = []
                for route in ("/", "/library", "/settings"):
                    user_page.goto(PROD_ORIGIN + route, wait_until="domcontentloaded")
                    user_page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                    _wait_footer_text(user_page, "DocLenz v1.0.0")
                    if user_page.locator('[data-testid="settings-update-section"]').count() != 0:
                        missing_system.append(route)
                assert missing_system == [], missing_system
                assert user_page.locator("#settings-tab-system").count() == 0
                expect(user.request("GET", "/api/v1/settings/update/status"), 403)
                inspect_user = user.request(
                    "POST",
                    "/api/v1/settings/update/inspect",
                    files=[
                        ("file", update_copy.name, update_copy.read_bytes(), "application/zip")
                    ],
                )
                expect(inspect_user, 403)
                apply_user = user.request(
                    "POST",
                    "/api/v1/settings/update/apply",
                    form={"confirm": "true"},
                    files=[
                        ("file", update_copy.name, update_copy.read_bytes(), "application/zip")
                    ],
                )
                expect(apply_user, 403)
                assert user_tracked["page_errors"] == [], user_tracked["page_errors"]
                assert user_tracked["server_errors"] == [], user_tracked["server_errors"]
                observations["user_rbac"] = {
                    "status_api": 403,
                    "inspect_api": 403,
                    "apply_api": 403,
                    "ui_section_visible": False,
                    "footer_version": "DocLenz v1.0.0",
                }
            finally:
                user_context.close()
                browser.close()

        _assert_imp23_sources_unmodified(packages)
        details = {
            "workdir": workdir.relative_to(PROJECT_ROOT).as_posix(),
            "package_source": "dist-releases",
            "repo_dist_releases_untouched": True,
            "source_zip_unmodified": True,
            "update_zip": {
                **update_info,
                "expected_sha256": _IMP23_UPDATE_SHA256,
                "expected_bytes": _IMP23_UPDATE_BYTES,
                "manifest_version": manifest["version"],
                "prohibited_entries": 0,
                "generar_release_absent": True,
                "tools_dist_readme_copied": True,
            },
            "installer_zip": {
                **installer_info,
                "expected_sha256": _IMP23_INSTALLER_SHA256,
                "expected_bytes": _IMP23_INSTALLER_BYTES,
                "embedded_payload_sha256": _IMP23_EMBEDDED_PAYLOAD_SHA256,
                "embedded_payload_bytes": _IMP23_EMBEDDED_PAYLOAD_BYTES,
                "embedded_payload_v106_entries": embedded_info["entries"],
            },
            "powershell_parser": parse_lines,
            "expected_file_count": expected_file_count,
            "expected_total_bytes": expected_total_bytes,
            "observations": observations,
            "env_sha256_before": _sha256_bytes(env_before),
            "env_preserved": env_file.read_bytes() == env_before,
            "sentinel_preserved": sentinel.read_bytes() == sentinel_before,
            "version_after": (app_root / "VERSION").read_text(encoding="utf-8").strip(),
            "preventive_backup": new_backups[0],
            "backups_count_after": len(backups_after),
            "update_staging_clean": not staging_dir.exists() or list(staging_dir.iterdir()) == [],
            "users_preserved": True,
            "documents_preserved": True,
            "document_id": document_id,
            "admin_page_errors": browser_events.get("page_errors", []),
            "admin_5xx": browser_events.get("server_errors", []),
            "user_page_errors": user_events.get("page_errors", []),
            "user_5xx": user_events.get("server_errors", []),
            "captures": captures,
        }
        _write_evidence_json(f"{EVIDENCE_PREFIX}-imp24-ca03-real-update.json", details)
    finally:
        teardown_note = _stop_production_server(process)
        assert teardown_note == f"port {PROD_PORT}: 0 listeners"
        _cleanup_workdir(workdir)
