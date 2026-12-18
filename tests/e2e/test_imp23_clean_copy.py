"""IMP23-T03 (CA-05/CA-02): copia limpia aislada real con y sin modelos OCR.

Pruebas reales sobre Windows con lanzador silencioso (``Iniciar-DocLenz.vbs``),
``Detener-DocLenz.bat``, backend y frontend reales, Playwright real sin mocks
y datos 100 % sinteticos. Todo ocurre en ``tests/.tmp`` en copias aisladas que
se eliminan al terminar; nunca se toca la instalacion real del usuario.
"""

from __future__ import annotations

import hashlib
import io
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
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
import pytest
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_HERE / "support"))

from api import ApiClient, expect  # noqa: E402
from constants import ADMIN_USERNAME, BROWSER_CHANNEL, USER_USERNAME  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TESTS_TMP = PROJECT_ROOT / "tests" / ".tmp"
EVIDENCE_DIR = (
    Path(os.environ["DOCLENZ_IMP23_EVIDENCE_DIR"]).resolve()
    if os.environ.get("DOCLENZ_IMP23_EVIDENCE_DIR")
    else None
)
EVIDENCE_PREFIX = os.environ.get("DOCLENZ_IMP23_EVIDENCE_PREFIX", "IMP23-T03-tester")
_EXPECTED_VERSION = "1.0.6"
# Payload embebido v1.0.6 dentro del instalador final doclenz-installer-v1.0.6.zip
# (identico byte a byte a doclenz-update-v1.0.6.zip).
_UPDATE_ZIP_NAME = "doclenz-update-v1.0.6.zip"
_UPDATE_ZIP_BYTES = 1_052_751
_UPDATE_ZIP_SHA256 = "65695fc7ae86c89cbececde590c036147f23df4624b3eff3e36c057abaa8e042"
_INSTALLER_ZIP_NAME = "doclenz-installer-v1.0.6.zip"
_INSTALLER_ZIP_BYTES = 1_051_215
_INSTALLER_ZIP_SHA256 = "27d7429dde1f44f74ba3b0adb6cd927a805dd09c2e8cab3ad764e478bf4ca7fe"

# Credenciales y secreto 100 % sinteticos, armados por fragmentos.
_ADMIN_PASSWORD = "Imp23" + "Admin#" + "2026" + "Synth!"
_USER_PASSWORD = "Imp23" + "User#" + "2026" + "Synth!"
_AUTH_SECRET = (
    "imp23-" + "synthetic-" + "signing-" + "key-" + "0123456789abcdef" + "0123456789"
)

_OCR_ES = (
    "El motor OCR local no está disponible. Reinstala o actualiza DocLenz "
    "para aprovisionar los modelos."
)
_OCR_EN = (
    "The local OCR engine is unavailable. Reinstall or update DocLenz to "
    "provision the required models."
)

_WINDOWS_READY = (
    os.name == "nt"
    and shutil.which("powershell.exe") is not None
    and shutil.which("wscript.exe") is not None
)

_BOLETA_TEMPLATE = """\
BOLETA DE VENTA ELECTRONICA
RUC: 20123456786
Emisor: Comercial La Esquina S.A.C.
Direccion: Jr. Los Olivos 321, Lima
Fecha de emision: 2026-06-12
Hora: 09:30
MONEDA: PEN
Serie B010-{correlative}
CLIENTE: DNI 70123456 Marta Quispe
Subtotal: 120.00
IGV: 21.60
Total: 141.60
1 UNI Servicio de prueba temporal 120.00 120.00
{marker}
"""

_FACTURA_TEMPLATE = """\
FACTURA ELECTRONICA
RUC: 20123456786
RAZON SOCIAL: Inversiones Nandu S.A.C.
DIRECCION: Av. Los Olivos 321, Lima
FECHA DE EMISION: 2026-06-10
Serie F010-00042424
CLIENTE: DNI 44556677 Rosa Medina
SUBTOTAL: 500.00
IGV: 90.00
TOTAL: 590.00
1 UNI Consulta medica 300.00 300.00
2 UNI Examen de laboratorio 200.00 200.00
{marker}
"""


def _sanitize_text(text: str, replacements: dict[str, str]) -> str:
    result = text
    for old, new in replacements.items():
        result = result.replace(old, new)
    return result


def _sanitize_value(value: Any, replacements: dict[str, str]) -> Any:
    if isinstance(value, str):
        return _sanitize_text(value, replacements)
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
    del replacements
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


def _related_process_pids(workdir: Path, port: int) -> set[int]:
    script = (
        "$needle = $env:IMP23_WORKDIR; "
        "$portNeedle = '127.0.0.1:' + $env:IMP23_PORT; "
        "Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and ("
        "($_.ExecutablePath -and $_.ExecutablePath.StartsWith("
        "$needle, [System.StringComparison]::OrdinalIgnoreCase)) -or "
        "($_.CommandLine -and $_.CommandLine.IndexOf("
        "$needle, [System.StringComparison]::OrdinalIgnoreCase) -ge 0) -or "
        "($_.CommandLine -and $_.CommandLine.IndexOf("
        "$portNeedle, [System.StringComparison]::OrdinalIgnoreCase) -ge 0)"
        ") } | Select-Object -ExpandProperty ProcessId"
    )
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", script],
            env={**os.environ, "IMP23_WORKDIR": str(workdir), "IMP23_PORT": str(port)},
            capture_output=True,
            text=True,
            check=False,
            timeout=20,
        )
    except (OSError, subprocess.SubprocessError):
        return set()
    pids: set[int] = set()
    for line in result.stdout.splitlines():
        value = line.strip()
        if value.isdigit() and int(value) > 0:
            pids.add(int(value))
    return pids


def _main_window_handle(pid: int) -> int:
    script = (
        f"$handle = 0; "
        f"try {{ $handle = [int64](Get-Process -Id {pid} -ErrorAction Stop).MainWindowHandle }} "
        "catch { $handle = -1 }; Write-Output $handle"
    )
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", script],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    if result.returncode != 0:
        return -1
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    return int(lines[-1]) if lines else -1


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


def _wait_health(base_url: str, expected_version: str, timeout: float) -> tuple[dict[str, Any], float]:
    started = time.monotonic()
    deadline = started + timeout
    last: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        try:
            response = httpx.get(f"{base_url}/api/v1/health", timeout=2.0)
            if response.status_code == 200:
                payload = response.json()
                if isinstance(payload, dict):
                    last = payload
                    if payload.get("version") == expected_version:
                        return payload, round(time.monotonic() - started, 3)
        except (httpx.HTTPError, ValueError):
            pass
        time.sleep(0.25)
    raise AssertionError(f"health did not return version {expected_version}: {last!r}")


def _repo_python() -> Path:
    candidate = PROJECT_ROOT / "backend" / ".venv" / "Scripts" / "python.exe"
    if candidate.is_file():
        return candidate
    return Path(sys.executable)


def _font(size: int) -> Any:
    windir = os.environ.get("WINDIR", "")
    for candidate in (
        Path(windir) / "Fonts" / "arial.ttf" if windir else None,
        Path(windir) / "Fonts" / "segoeui.ttf" if windir else None,
    ):
        if candidate is not None and candidate.is_file():
            return ImageFont.truetype(str(candidate), size)
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default()


def _render_receipt(text: str, *, fmt: str) -> bytes:
    lines = text.splitlines()
    image = Image.new("RGB", (1500, 70 + 52 * len(lines)), "white")
    draw = ImageDraw.Draw(image)
    font = _font(30)
    for index, line in enumerate(lines):
        draw.text((30, 20 + index * 52), line, fill="black", font=font)
    buffer = io.BytesIO()
    if fmt.lower() in {"jpg", "jpeg"}:
        image.save(buffer, format="JPEG", quality=96)
    else:
        image.save(buffer, format="PNG")
    return buffer.getvalue()


def _write_fixtures(fixtures: Path) -> dict[str, Path]:
    fixtures.mkdir(parents=True, exist_ok=True)
    paths = {
        "boleta_png": fixtures / "boleta-imp23.png",
        "boleta_jpg": fixtures / "boleta-imp23.jpg",
        "factura_jpg": fixtures / "factura-imp23.jpg",
    }
    paths["boleta_png"].write_bytes(
        _render_receipt(
            _BOLETA_TEMPLATE.format(correlative="00000091", marker="ZZIMP23BOLETAPNG2026"),
            fmt="png",
        )
    )
    paths["boleta_jpg"].write_bytes(
        _render_receipt(
            _BOLETA_TEMPLATE.format(correlative="00000092", marker="ZZIMP23BOLETAJPG2026"),
            fmt="jpg",
        )
    )
    paths["factura_jpg"].write_bytes(
        _render_receipt(
            _FACTURA_TEMPLATE.format(marker="ZZIMP23FACTURA2026"),
            fmt="jpg",
        )
    )
    return paths


_SEED_SCRIPT = """
import hashlib
import os
from datetime import date
from decimal import Decimal
from sqlalchemy import update
from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import Document, Receipt, SystemSettings
from app.adapters.db.seed import seed_database
from app.modules.auth.security import hash_password

engine = make_engine(os.environ["SEED_DB_URL"])
sessions = make_session_factory(engine)
seed_database(
    sessions,
    hash_password(os.environ["SEED_ADMIN_PASSWORD"]),
    hash_password(os.environ["SEED_USER_PASSWORD"]),
)
with sessions.begin() as session:
    session.execute(
        update(SystemSettings)
        .where(SystemSettings.id == "default")
        .values(
            storage_path=os.environ["SEED_STORAGE_PATH"],
            quota_bytes=2048 * 1024 * 1024,
            llm_enabled=False,
            llm_provider="disabled",
            semantic_enabled=True,
        )
    )
    if os.environ.get("SEED_DOCUMENT") == "1":
        session.add(
            Document(
                id="doc-imp23-seed",
                profile_id="boleta",
                uploaded_by="admin",
                title="Comprobante sintetico semilla IMP23",
                original_filename="boleta-semilla.png",
                mime_type="image/png",
                detected_format="png",
                size_bytes=int(os.environ["SEED_DOC_SIZE"]),
                sha256=os.environ["SEED_DOC_SHA256"],
                storage_rel_path="boleta-semilla.png",
                document_date=date(2026, 6, 12),
                ocr_status="ready",
                review_status="confirmed",
                page_count=1,
            )
        )
        session.flush()
        session.add(
            Receipt(
                id="receipt-imp23-seed",
                document_id="doc-imp23-seed",
                receipt_type="boleta",
                series="B001",
                correlative="00000077",
                receipt_number="B001-00000077",
                issue_date=date(2026, 6, 12),
                issuer_ruc="20123456786",
                issuer_name="Comercial La Esquina S.A.C.",
                total_amount=Decimal("59.00"),
                extraction_confidence=0.95,
            )
        )
engine.dispose()
"""


_IGNORE = {
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".venv",
    "tests",
    "temporary",
    "data",
}


def _ignore_backend(_directory: str, names: list[str]) -> set[str]:
    return {name for name in names if name in _IGNORE or name.endswith(".pyc")}


def _make_isolated_root(
    workdir: Path,
    port: int,
    repo_python: Path,
    *,
    seed_image_document: bool = False,
) -> dict[str, Any]:
    app_root = workdir / "app"
    app_root.mkdir(parents=True)
    (app_root / "VERSION").write_text(f"{_EXPECTED_VERSION}\n", encoding="utf-8")

    shutil.copytree(PROJECT_ROOT / "backend", app_root / "backend", ignore=_ignore_backend)
    venv_dir = app_root / "backend" / ".venv"
    created = subprocess.run(
        [str(repo_python), "-m", "venv", "--without-pip", str(venv_dir)],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert created.returncode == 0, created.stderr
    iso_python = venv_dir / "Scripts" / "python.exe"
    assert iso_python.is_file()
    iso_site = venv_dir / "Lib" / "site-packages"
    repo_site = PROJECT_ROOT / "backend" / ".venv" / "Lib" / "site-packages"
    assert repo_site.is_dir()
    (iso_site / "doclenz_repo_site.pth").write_text(
        repo_site.as_posix() + "\n", encoding="utf-8"
    )

    dist_dir = app_root / "tools" / "dist"
    dist_dir.mkdir(parents=True)
    for name in (
        "Iniciar-DocLenz.bat",
        "Iniciar-DocLenz.vbs",
        "Detener-DocLenz.bat",
        "apply-update.ps1",
        "install-doclenz.ps1",
        "Instalar-DocLenz.bat",
        "README-INSTALACION.txt",
    ):
        source = PROJECT_ROOT / "tools" / "dist" / name
        if source.is_file():
            shutil.copy2(source, dist_dir / name)
    (app_root / "Iniciar-DocLenz.bat").write_bytes(
        b'@echo off\r\ncall "%~dp0tools\\dist\\Iniciar-DocLenz.bat" %*\r\n'
    )
    shutil.copytree(PROJECT_ROOT / "frontend" / "dist", app_root / "frontend" / "dist")

    data_dir = app_root / "data"
    storage = data_dir / "documents"
    storage.mkdir(parents=True)
    storage_work = "data" + "/" + "documents"
    fixtures = workdir / "fixtures"
    fixtures_paths = _write_fixtures(fixtures)
    imports_dir = app_root / "imports"
    imports_dir.mkdir()
    folder = imports_dir / "lote-imp23"
    folder.mkdir()
    shutil.copy2(fixtures_paths["boleta_png"], folder / "boleta-lote.png")

    doc_size = 0
    doc_sha = ""
    if seed_image_document:
        seed_bytes = fixtures_paths["boleta_png"].read_bytes()
        (storage / "boleta-semilla.png").write_bytes(seed_bytes)
        doc_size = len(seed_bytes)
        doc_sha = hashlib.sha256(seed_bytes).hexdigest()

    forward_root = app_root.as_posix()
    imports_forward = imports_dir.as_posix()
    cache_forward = forward_root + "/".join(["", "data", "models", "embeddings"])
    db_url = "sqlite+pysqlite:///" + "/".join([forward_root, "data", "doclenz.db"])
    storage_forward = forward_root + "/" + storage_work
    env_lines = [
        f"DOCLENZ_DB_URL={db_url}",
        f"DOCLENZ_STORAGE_PATH={storage_forward}",
        f"DOCLENZ_AUTH_SECRET={_AUTH_SECRET}",
        f"DOCLENZ_APP_ROOT={forward_root}",
        "DOCLENZ_MANAGED_RESTART=1",
        f"DOCLENZ_PORT={port}",
        f"DOCLENZ_CORS_ALLOWED_ORIGINS=http://127.0.0.1:{port},http://localhost:{port}",
        "LLM_ENABLED=false",
        f"FASTEMBED_CACHE_PATH={cache_forward}",
        "DOCLENZ_DISABLE_NATIVE_PICKER=1",
        f"DOCLENZ_IMPORT_ALLOWED_ROOTS={imports_forward}",
    ]
    env_file = app_root / ".env"
    env_file.write_text("\n".join(env_lines) + "\n", encoding="utf-8")
    env_values = {
        "DOCLENZ_DB_URL": db_url,
        "DOCLENZ_STORAGE_PATH": storage_forward,
        "DOCLENZ_AUTH_SECRET": _AUTH_SECRET,
        "DOCLENZ_APP_ROOT": forward_root,
        "DOCLENZ_MANAGED_RESTART": "1",
        "DOCLENZ_PORT": str(port),
        "DOCLENZ_CORS_ALLOWED_ORIGINS": f"http://127.0.0.1:{port},http://localhost:{port}",
        "LLM_ENABLED": "false",
        "FASTEMBED_CACHE_PATH": cache_forward,
        "DOCLENZ_DISABLE_NATIVE_PICKER": "1",
        "DOCLENZ_IMPORT_ALLOWED_ROOTS": imports_forward,
    }
    return {
        "app_root": app_root,
        "iso_python": iso_python,
        "storage": storage,
        "db_file": data_dir / "doclenz.db",
        "db_url": db_url,
        "storage_forward": storage_forward,
        "fixtures": fixtures_paths,
        "imports_dir": imports_dir,
        "import_folder": folder,
        "env_file": env_file,
        "env_values": env_values,
        "vbs": dist_dir / "Iniciar-DocLenz.vbs",
        "bat_stop": dist_dir / "Detener-DocLenz.bat",
        "wscript": Path(os.environ.get("SystemRoot", "")) / "System32" / "wscript.exe",
        "seed_doc_size": doc_size,
        "seed_doc_sha": doc_sha,
    }


def _child_env(
    env_values: dict[str, str], *, port: int, offline: bool, extra: dict[str, str] | None = None
) -> dict[str, str]:
    env = os.environ.copy()
    for key in list(env):
        upper = key.upper()
        if upper.startswith(("PYTEST", "DOCLENZ_")):
            env.pop(key, None)
        if upper in {"LLM_ENABLED", "LLM_PROVIDER", "FASTEMBED_CACHE_PATH", "HF_HUB_OFFLINE"}:
            env.pop(key, None)
    env.update(env_values)
    env["DOCLENZ_PORT"] = str(port)
    env["PYTHONUNBUFFERED"] = "1"
    if offline:
        env["HF_HUB_OFFLINE"] = "1"
    if extra:
        env.update(extra)
    return env


def _migrate_and_seed(
    root: dict[str, Any],
    env: dict[str, str],
    *,
    seed_document: bool,
) -> None:
    app_root: Path = root["app_root"]
    iso_python: Path = root["iso_python"]
    backend_dir = app_root / "backend"
    migrated = subprocess.run(
        [str(iso_python), "-m", "alembic", "upgrade", "head"],
        cwd=backend_dir,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=180,
    )
    assert migrated.returncode == 0, migrated.stderr[-2000:]
    seed_env = {
        **env,
        "SEED_DB_URL": root["db_url"],
        "SEED_STORAGE_PATH": root["storage_forward"],
        "SEED_ADMIN_PASSWORD": _ADMIN_PASSWORD,
        "SEED_USER_PASSWORD": _USER_PASSWORD,
        "SEED_DOCUMENT": "1" if seed_document else "0",
        "SEED_DOC_SIZE": str(root["seed_doc_size"]),
        "SEED_DOC_SHA256": root["seed_doc_sha"] or "0" * 64,
    }
    seeded = subprocess.run(
        [str(iso_python), "-c", _SEED_SCRIPT],
        cwd=backend_dir,
        env=seed_env,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert seeded.returncode == 0, seeded.stderr[-2000:]


def _run_provision(
    root: dict[str, Any], env: dict[str, str], module: str
) -> dict[str, Any]:
    started = time.monotonic()
    result = subprocess.run(
        [str(root["iso_python"]), "-m", module],
        cwd=root["app_root"] / "backend",
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=900,
    )
    elapsed = round(time.monotonic() - started, 3)
    return {
        "module": module,
        "returncode": result.returncode,
        "elapsed_seconds": elapsed,
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
    }


def _tree_snapshot(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False, "files": 0, "bytes": 0, "fingerprint": ""}
    files: list[tuple[str, int]] = []
    for item in sorted(path.rglob("*")):
        if item.is_file():
            files.append((item.relative_to(path).as_posix(), item.stat().st_size))
    digest = hashlib.sha256(
        json.dumps(files, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return {
        "exists": True,
        "files": len(files),
        "bytes": sum(size for _, size in files),
        "fingerprint": digest,
    }


def _launch_vbs(root: dict[str, Any], workdir: Path, env: dict[str, str]) -> dict[str, Any]:
    wscript: Path = root["wscript"]
    assert wscript.is_file()
    started_at = time.monotonic()
    started = subprocess.run(
        [str(wscript), str(root["vbs"]), "--no-browser"],
        cwd=workdir,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert started.returncode == 0, started.stderr
    return {"launch_submit_seconds": round(time.monotonic() - started_at, 3)}


def _stop_via_bat(root: dict[str, Any], workdir: Path, env: dict[str, str]) -> dict[str, Any]:
    started = time.monotonic()
    stopped = subprocess.run(
        ["cmd.exe", "/d", "/c", str(root["bat_stop"])],
        cwd=workdir,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    return {
        "returncode": stopped.returncode,
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "stdout": stopped.stdout.strip(),
        "stderr": stopped.stderr.strip(),
    }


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
            pids = _netstat_listening_pids(port) | _related_process_pids(workdir, port)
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


def _new_page(browser: Any, origin: str, events: dict[str, list[str]]) -> tuple[Any, Any]:
    context = browser.new_context(
        viewport={"width": 1440, "height": 900},
        locale="es-ES",
        color_scheme="light",
    )
    page = context.new_page()

    def on_console(message: Any) -> None:
        if message.type == "error":
            events["console_errors"].append(message.text)

    def on_response(response: Any) -> None:
        if response.status >= 500:
            events["server_errors"].append(
                response.url.replace(origin, "").split("?")[0].lstrip("/")
            )

    def on_pageerror(error: Any) -> None:
        events["page_errors"].append(str(error))

    page.on("console", on_console)
    page.on("response", on_response)
    page.on("pageerror", on_pageerror)
    return context, page


def _login_ui(page: Any, origin: str) -> None:
    page.goto(origin + "/login", wait_until="domcontentloaded")
    page.wait_for_selector("footer.footer", timeout=30_000)
    page.fill("#login-username", ADMIN_USERNAME)
    page.fill("#login-password", _ADMIN_PASSWORD)
    page.locator(".login-form button[type=submit]").click()
    page.wait_for_url(origin + "/", timeout=30_000)
    page.wait_for_selector(".app-shell .topbar", timeout=30_000)


def _wait_alert_text(page: Any, selector: str, expected: str, timeout: int = 30_000) -> str:
    page.wait_for_function(
        """({ selector, expected }) => {
            const node = document.querySelector(selector);
            return !!node && node.textContent.trim() === expected;
        }""",
        arg={"selector": selector, "expected": expected},
        timeout=timeout,
    )
    return page.locator(selector).inner_text().strip()


def _language(page: Any, label: str, code: str) -> None:
    page.locator("footer.footer .language-switch").get_by_role(
        "button", name=label, exact=True
    ).click()
    page.wait_for_function("(code) => document.documentElement.lang === code", arg=code)


def _upload_ui(
    page: Any, origin: str, path: Path, *, expect_status: int
) -> dict[str, Any]:
    page.goto(origin + "/library", wait_until="domcontentloaded")
    page.wait_for_selector(".drop-zone input[type=file]", state="attached", timeout=30_000)
    started = time.monotonic()
    with page.expect_response(
        lambda response: response.url.rstrip("/").endswith("/api/v1/documents")
        and response.request.method == "POST",
        timeout=120_000,
    ) as response_info:
        with page.expect_file_chooser() as chooser_info:
            page.locator("button:has-text('Seleccionar archivo')").click()
        chooser_info.value.set_files(str(path))
    response = response_info.value
    elapsed = round(time.monotonic() - started, 3)
    assert response.status == expect_status, (response.status, response.text()[:300])
    body = response.json()
    if expect_status == 201:
        page.wait_for_url("**/documents/*", timeout=60_000)
        page.wait_for_selector(".viewer-grid", timeout=30_000)
        body_text = page.locator("body").inner_text()
        assert "Archivo ilegible" not in body_text
        assert "unreadable-review" not in page.url
    return {"status": response.status, "elapsed_seconds": elapsed, "body": body}


def _new_isolated_browser(playwright: Any) -> Any:
    return playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)


@pytest.mark.skipif(
    not _WINDOWS_READY,
    reason="Copia limpia real solo disponible en Windows con PowerShell y wscript",
)
def test_imp23_ca05_clean_copy_provision_upload_search_evals() -> None:
    port = _free_port()
    workdir = TESTS_TMP / f"imp23-ca05-{uuid4().hex[:16]}"
    workdir.mkdir(parents=True)
    origin = f"http://127.0.0.1:{port}"
    replacements: dict[str, str] = {}
    root: dict[str, Any] | None = None
    try:
        repo_python = _repo_python()
        root = _make_isolated_root(workdir, port, repo_python, seed_image_document=False)
        app_root: Path = root["app_root"]
        replacements = {
            str(PROJECT_ROOT): "<PROJECT_ROOT>",
            str(app_root): "<ISO_ROOT>",
            str(workdir): "<WORKDIR>",
            origin: "<ISO_ORIGIN>",
        }
        assert not (app_root / "data" / "models").exists(), "clean copy must start without models"
        provision_env = _child_env(root["env_values"], port=port, offline=False)
        _migrate_and_seed(root, provision_env, seed_document=False)

        ocr_first = _run_provision(root, provision_env, "app.adapters.ocr.model_assets")
        assert ocr_first["returncode"] == 0, ocr_first["stderr"]
        ocr_files = sorted(
            (app_root / "data" / "models" / "ocr").glob("*")
        )
        ocr_hashes = {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in ocr_files
            if path.is_file()
        }
        assert ocr_hashes.get("PP-OCRv6_rec_small.onnx") == (
            "6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884"
        ), ocr_hashes
        assert ocr_hashes.get("ppocrv6_dict.txt") == (
            "b5f2bfe2bdd9448429e3e82b51c789775d9b42f2403d082b00662eb77e401c5d"
        ), ocr_hashes
        ocr_mtimes = {
            path.name: path.stat().st_mtime_ns
            for path in ocr_files
            if path.is_file()
        }
        ocr_second = _run_provision(root, provision_env, "app.adapters.ocr.model_assets")
        assert ocr_second["returncode"] == 0, ocr_second["stderr"]
        assert {
            path.name: path.stat().st_mtime_ns
            for path in ocr_files
            if path.is_file()
        } == ocr_mtimes, "second OCR provision rewrote files"
        assert ocr_second["elapsed_seconds"] < max(10.0, ocr_first["elapsed_seconds"]), (
            ocr_first,
            ocr_second,
        )

        emb_first = _run_provision(
            root, provision_env, "app.adapters.embeddings.model_assets"
        )
        assert emb_first["returncode"] == 0, emb_first["stderr"]
        cache_dir = app_root / "data" / "models" / "embeddings"
        cache_after_first = _tree_snapshot(cache_dir)
        assert cache_after_first["exists"] and cache_after_first["files"] > 0
        assert cache_after_first["bytes"] > 100_000_000, cache_after_first
        emb_second = _run_provision(
            root, provision_env, "app.adapters.embeddings.model_assets"
        )
        assert emb_second["returncode"] == 0, emb_second["stderr"]
        cache_after_second = _tree_snapshot(cache_dir)
        assert cache_after_second == cache_after_first, (
            cache_after_first,
            cache_after_second,
        )
        assert emb_second["elapsed_seconds"] < max(15.0, emb_first["elapsed_seconds"]), (
            emb_first,
            emb_second,
        )

        launch_env = _child_env(root["env_values"], port=port, offline=True)
        launch = _launch_vbs(root, workdir, launch_env)
        health, health_seconds = _wait_health(origin, _EXPECTED_VERSION, 90.0)
        assert health == {
            "status": "ok",
            "db_backend": "sqlite",
            "llm_enabled": False,
            "version": _EXPECTED_VERSION,
        }, health
        pids = _netstat_listening_pids(port)
        assert pids, "VBS launcher did not start listening server"
        server_pid = min(pids)
        assert _main_window_handle(server_pid) == 0
        log_path = app_root / "data" / "logs" / "doclenz.log"
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            if log_path.is_file() and log_path.stat().st_size > 0:
                break
            time.sleep(0.25)
        assert log_path.is_file() and log_path.stat().st_size > 0
        log_text = log_path.read_text(encoding="utf-8", errors="replace")
        assert "Uvicorn running" in log_text or "Application startup complete" in log_text

        admin = ApiClient.login(origin, ADMIN_USERNAME, _ADMIN_PASSWORD)
        user_client = ApiClient.login(origin, USER_USERNAME, _USER_PASSWORD)
        assert user_client.request("GET", "/api/v1/auth/me").status == 200
        cache_before_runtime = _tree_snapshot(cache_dir)

        events: dict[str, list[str]] = {"page_errors": [], "console_errors": [], "server_errors": []}
        uploads: dict[str, Any] = {}
        search_results: dict[str, Any] = {}
        captures: dict[str, Any] = {}
        uploaded_ids: list[str] = []
        with sync_playwright() as playwright:
            browser = _new_isolated_browser(playwright)
            context, page = _new_page(browser, origin, events)
            try:
                page.goto(origin + "/login", wait_until="domcontentloaded")
                page.wait_for_selector("footer.footer", timeout=30_000)
                login_footer = page.locator('[data-testid="footer-version"]').inner_text().strip()
                assert login_footer == f"DocLenz v{_EXPECTED_VERSION}", login_footer
                captures["login"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-ca05-login.png", replacements
                )
                _login_ui(page, origin)
                page.wait_for_function(
                    """(wanted) => document.querySelector('[data-testid="footer-version"]')
                        ?.textContent?.trim() === wanted""",
                    arg=f"DocLenz v{_EXPECTED_VERSION}",
                    timeout=30_000,
                )
                auth_footer = page.locator('[data-testid="footer-version"]').inner_text().strip()
                assert auth_footer == f"DocLenz v{_EXPECTED_VERSION}", auth_footer

                for key in ("boleta_png", "boleta_jpg", "factura_jpg"):
                    uploaded = _upload_ui(
                        page, origin, root["fixtures"][key], expect_status=201
                    )
                    body = uploaded["body"]
                    receipt = body.get("receipt")
                    assert receipt is not None, (key, body)
                    expected_type = "boleta" if key.startswith("boleta") else "factura"
                    assert body.get("profile_id") == expected_type, (key, body.get("profile_id"))
                    assert receipt.get("receipt_type") == expected_type, (key, receipt)
                    assert receipt.get("issuer_ruc") == "20123456786", (key, receipt)
                    assert receipt.get("receipt_number"), (key, receipt)
                    assert float(receipt.get("total_amount") or 0) > 0, (key, receipt)
                    assert body.get("ocr_engine") == "RapidOCR ONNX CPU", (key, body.get("ocr_engine"))
                    uploaded_ids.append(str(body["id"]))
                    uploads[key] = {
                        "status": uploaded["status"],
                        "elapsed_seconds": uploaded["elapsed_seconds"],
                        "document_id": body.get("id"),
                        "profile_id": body.get("profile_id"),
                        "receipt_type": receipt.get("receipt_type"),
                        "receipt_number": receipt.get("receipt_number"),
                        "issuer_ruc": receipt.get("issuer_ruc"),
                        "issuer_name": receipt.get("issuer_name"),
                        "total_amount": str(receipt.get("total_amount")),
                        "ocr_engine": body.get("ocr_engine"),
                    }
                    if key == "boleta_png":
                        page.wait_for_selector("#viewer-panel-image img", state="visible", timeout=30_000)
                        captures["viewer_boleta"] = _screenshot(
                            page, f"{EVIDENCE_PREFIX}-ca05-viewer-boleta.png", replacements
                        )
                assert "unreadable-review" not in page.url

                confirm_response = admin.request(
                    "POST",
                    "/api/v1/documents/confirm-batch",
                    json_body={"document_ids": uploaded_ids},
                )
                assert confirm_response.status == 200, (
                    confirm_response.status,
                    confirm_response.text()[:300],
                )
                confirm_body = confirm_response.json()
                assert confirm_body["confirmed"] == len(uploaded_ids), confirm_body

                for mode in ("lexical", "hybrid"):
                    started = time.monotonic()
                    response = admin.request(
                        "POST",
                        "/api/v1/search",
                        json_body={"query": "Comercial La Esquina", "mode": mode},
                    )
                    elapsed = round(time.monotonic() - started, 3)
                    assert response.status == 200, (mode, response.status, response.text()[:300])
                    payload = response.json()
                    assert payload["total"] >= 2, (mode, payload["total"])
                    assert all(item.get("citation") for item in payload["items"]), mode
                    search_results[mode] = {
                        "status": response.status,
                        "elapsed_seconds": elapsed,
                        "total": payload["total"],
                        "citations": [item["citation"] for item in payload["items"][:3]],
                    }

                started = time.monotonic()
                evals_response = admin.request("POST", "/api/v1/evals/runs", json_body={})
                evals_elapsed = round(time.monotonic() - started, 3)
                assert evals_response.status in (200, 201), (
                    evals_response.status,
                    evals_response.text()[:300],
                )
                evals_body = evals_response.json()
                assert evals_body.get("status") in {"completed", "finished", "ok", "success"}, evals_body
                evals_listing = expect(admin.request("GET", "/api/v1/evals/runs"), 200).json()
                assert evals_listing["total"] >= 1

                assert events["page_errors"] == [], events["page_errors"]
                assert events["server_errors"] == [], events["server_errors"]
            finally:
                context.close()
                browser.close()

        cache_after_runtime = _tree_snapshot(cache_dir)
        assert cache_after_runtime == cache_before_runtime, (
            "FastEmbed cache changed during runtime",
            cache_before_runtime,
            cache_after_runtime,
        )

        stop = _stop_via_bat(root, workdir, launch_env)
        assert stop["returncode"] == 0, stop
        assert "DocLenz detenido" in stop["stdout"], stop
        _wait_port_closed(port)
        assert log_path.is_file() and log_path.stat().st_size > 0
        assert _netstat_listening_pids(port) == set()

        details = {
            "workdir": workdir.relative_to(PROJECT_ROOT).as_posix(),
            "version": _EXPECTED_VERSION,
            "provisioning": {
                "ocr_first": {
                    "returncode": ocr_first["returncode"],
                    "elapsed_seconds": ocr_first["elapsed_seconds"],
                    "stdout": ocr_first["stdout"],
                    "sha256": ocr_hashes,
                },
                "ocr_second_idempotent": {
                    "returncode": ocr_second["returncode"],
                    "elapsed_seconds": ocr_second["elapsed_seconds"],
                    "files_unchanged": True,
                    "stdout": ocr_second["stdout"],
                },
                "embeddings_first": {
                    "returncode": emb_first["returncode"],
                    "elapsed_seconds": emb_first["elapsed_seconds"],
                    "stdout": emb_first["stdout"],
                    "cache": cache_after_first,
                },
                "embeddings_second_idempotent": {
                    "returncode": emb_second["returncode"],
                    "elapsed_seconds": emb_second["elapsed_seconds"],
                    "stdout": emb_second["stdout"],
                    "cache_unchanged": True,
                },
            },
            "launcher": {
                **launch,
                "health": health,
                "health_seconds": health_seconds,
                "main_window_handle": 0,
                "log_created": True,
                "port": port,
                "server_pid": server_pid,
            },
            "uploads": uploads,
            "confirm_batch": confirm_body,
            "search": search_results,
            "evals": {
                "status": evals_response.status,
                "elapsed_seconds": evals_elapsed,
                "run_status": evals_body.get("status"),
                "run_id": evals_body.get("id"),
                "listing_total": evals_listing["total"],
            },
            "runtime_cache_unchanged": True,
            "runtime_cache": cache_after_runtime,
            "footer_login": login_footer,
            "footer_authenticated": auth_footer,
            "browser": {
                "page_errors": events["page_errors"],
                "server_errors": events["server_errors"],
                "console_errors_expected_4xx": len(events["console_errors"]),
            },
            "stop": stop,
            "port_closed_after_stop": True,
            "log_exists_after_stop": True,
            "captures": captures,
        }
        _write_evidence(
            f"{EVIDENCE_PREFIX}-ca05-clean-copy.json", details, replacements
        )
    finally:
        if root is not None:
            launch_env = _child_env(root["env_values"], port=port, offline=True)
            _stop_via_bat(root, workdir, launch_env)
        _cleanup_workdir(workdir, port)


@pytest.mark.skipif(
    not _WINDOWS_READY,
    reason="Copia limpia real sin modelos solo disponible en Windows",
)
def test_imp23_ca02_without_models_real_503_and_ui_es_en() -> None:
    port = _free_port()
    workdir = TESTS_TMP / f"imp23-nomodels-{uuid4().hex[:16]}"
    workdir.mkdir(parents=True)
    origin = f"http://127.0.0.1:{port}"
    replacements: dict[str, str] = {}
    root: dict[str, Any] | None = None
    try:
        repo_python = _repo_python()
        root = _make_isolated_root(workdir, port, repo_python, seed_image_document=True)
        app_root: Path = root["app_root"]
        replacements = {
            str(PROJECT_ROOT): "<PROJECT_ROOT>",
            str(app_root): "<ISO_ROOT>",
            str(workdir): "<WORKDIR>",
            origin: "<ISO_ORIGIN>",
        }
        assert not (app_root / "data" / "models").exists(), "no-models copy must not have models"
        child_env = _child_env(root["env_values"], port=port, offline=True)
        _migrate_and_seed(root, child_env, seed_document=True)
        launch = _launch_vbs(root, workdir, child_env)
        health, health_seconds = _wait_health(origin, _EXPECTED_VERSION, 90.0)
        assert health["version"] == _EXPECTED_VERSION
        pids = _netstat_listening_pids(port)
        assert pids
        server_pid = min(pids)
        assert _main_window_handle(server_pid) == 0
        log_path = app_root / "data" / "logs" / "doclenz.log"
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline and not (
            log_path.is_file() and log_path.stat().st_size > 0
        ):
            time.sleep(0.25)
        assert log_path.is_file() and log_path.stat().st_size > 0

        admin = ApiClient.login(origin, ADMIN_USERNAME, _ADMIN_PASSWORD)
        header = {"Authorization": f"Bearer {admin.token}"}
        png_bytes = root["fixtures"]["boleta_png"].read_bytes()

        def assert_unavailable(response: Any, label: str) -> dict[str, Any]:
            assert response.status == 503, (label, response.status, response.text()[:300])
            assert response.header("content-type").startswith("application/json"), label
            body = response.json()
            assert body == {"error": {"code": "OCR_MODEL_UNAVAILABLE"}}, (label, body)
            text = response.text()
            assert "approved" not in text and "Traceback" not in text, label
            assert str(app_root) not in text and str(PROJECT_ROOT) not in text, label
            return body

        api_results: dict[str, Any] = {}
        upload_response = admin.request(
            "POST",
            "/api/v1/documents",
            form={"profile_id": "auto", "title": "boleta-sin-modelos.png"},
            files=[("file", "boleta-sin-modelos.png", png_bytes, "image/png")],
        )
        api_results["upload"] = assert_unavailable(upload_response, "upload")
        listing = expect(admin.request("GET", "/api/v1/documents"), 200).json()
        assert listing["total"] == 1 and listing["items"][0]["id"] == "doc-imp23-seed"
        assert not list(root["storage"].glob("boleta-sin-modelos*"))

        reextract = admin.request("POST", "/api/v1/documents/doc-imp23-seed/reextract")
        api_results["reextract"] = assert_unavailable(reextract, "reextract")
        detail = expect(
            admin.request("GET", "/api/v1/documents/doc-imp23-seed"), 200
        ).json()
        assert detail["receipt"]["receipt_number"] == "B001-00000077"

        folder_path = str(root["import_folder"])
        folder = admin.request(
            "POST",
            "/api/v1/documents/import-folder",
            json_body={"folder_path": folder_path, "profile_id": "boleta", "recursive": False},
        )
        api_results["import_folder"] = assert_unavailable(folder, "import_folder")
        stream = admin.request(
            "POST",
            "/api/v1/documents/import-folder/stream",
            json_body={"folder_path": folder_path, "profile_id": "boleta", "recursive": False},
        )
        assert stream.status == 200, (stream.status, stream.text()[:300])
        events_ndjson = [
            json.loads(line) for line in stream.text().splitlines() if line.strip()
        ]
        assert {"type": "error", "code": "OCR_MODEL_UNAVAILABLE"} in events_ndjson, events_ndjson
        assert "UNREADABLE_RECEIPT" not in stream.text()
        assert "IMPORT_STREAM_FAILED" not in stream.text()
        api_results["import_folder_stream"] = {
            "status": stream.status,
            "events": events_ndjson,
        }
        batch = admin.request(
            "POST",
            "/api/v1/documents/import-batch",
            files=[("files", "boleta-lote.png", png_bytes, "image/png")],
        )
        api_results["import_batch"] = assert_unavailable(batch, "import_batch")
        evals = admin.request("POST", "/api/v1/evals/runs", json_body={})
        api_results["evals"] = assert_unavailable(evals, "evals")
        evals_listing = expect(admin.request("GET", "/api/v1/evals/runs"), 200).json()
        assert evals_listing["total"] == 0

        events: dict[str, list[str]] = {"page_errors": [], "console_errors": [], "server_errors": []}
        captures: dict[str, Any] = {}
        ui_results: dict[str, Any] = {}
        with sync_playwright() as playwright:
            browser = _new_isolated_browser(playwright)
            context, page = _new_page(browser, origin, events)
            try:
                _login_ui(page, origin)
                page.wait_for_function(
                    """(wanted) => document.querySelector('[data-testid="footer-version"]')
                        ?.textContent?.trim() === wanted""",
                    arg=f"DocLenz v{_EXPECTED_VERSION}",
                    timeout=30_000,
                )

                # --- Carga individual ES/EN: 503 accionable, sin /unreadable-review ---
                individual: dict[str, Any] = {}
                for code, label, expected_text in (
                    ("es", "Español", _OCR_ES),
                    ("en", "English", _OCR_EN),
                ):
                    if code == "en":
                        _language(page, label, "en")
                    page.goto(origin + "/library", wait_until="domcontentloaded")
                    page.wait_for_selector(
                        ".drop-zone input[type=file]", state="attached", timeout=30_000
                    )
                    with page.expect_response(
                        lambda response: response.url.rstrip("/").endswith("/api/v1/documents")
                        and response.request.method == "POST",
                        timeout=60_000,
                    ) as upload_info:
                        with page.expect_file_chooser() as chooser_info:
                            page.locator(
                                "button:has-text('Seleccionar archivo'), "
                                "button:has-text('Select file')"
                            ).first.click()
                        chooser_info.value.set_files(str(root["fixtures"]["boleta_png"]))
                    response = upload_info.value
                    assert response.status == 503, (code, response.status)
                    assert response.json() == {"error": {"code": "OCR_MODEL_UNAVAILABLE"}}
                    message = _wait_alert_text(
                        page, ".upload-panel .form-error[role=alert]", expected_text
                    )
                    assert page.url.rstrip("/").endswith("/library"), page.url
                    assert "unreadable-review" not in page.url
                    body_text = page.locator("body").inner_text()
                    assert "Archivo ilegible" not in body_text
                    assert "Unreadable file" not in body_text
                    individual[code] = {"status": response.status, "message": message, "url_after": "/library"}
                    captures[f"upload_{code}"] = _screenshot(
                        page, f"{EVIDENCE_PREFIX}-nomodels-upload-{code}.png", replacements
                    )
                ui_results["individual_upload"] = individual

                # --- Carpeta/lote ES/EN: mensaje accionable en el diálogo ---
                folder_ui: dict[str, Any] = {}
                for code, label, expected_text in (
                    ("es", "Español", _OCR_ES),
                    ("en", "English", _OCR_EN),
                ):
                    _language(page, label, code)
                    page.goto(origin + "/library", wait_until="domcontentloaded")
                    page.get_by_role(
                        "button",
                        name=re.compile(r"^(Importar carpeta|Import folder)$"),
                    ).first.click()
                    page.wait_for_selector(".import-folder-dialog", timeout=10_000)
                    manual = page.locator(".import-folder-dialog details.import-folder-manual")
                    manual.wait_for(state="attached", timeout=10_000)
                    if not manual.evaluate("(node) => node.open"):
                        manual.locator("summary").click()
                    page.fill("#import-folder-path", str(root["import_folder"]))
                    with page.expect_response(
                        lambda response: "/api/v1/documents/import-folder" in response.url
                        and response.request.method == "POST",
                        timeout=60_000,
                    ) as folder_response_info:
                        page.locator(".import-folder-dialog button[type=submit]").click()
                    folder_response = folder_response_info.value
                    assert folder_response.status in (200, 503), (code, folder_response.status)
                    if folder_response.status == 503:
                        assert folder_response.json() == {
                            "error": {"code": "OCR_MODEL_UNAVAILABLE"}
                        }
                    message = _wait_alert_text(
                        page,
                        ".import-folder-dialog .form-error[role=alert]",
                        expected_text,
                    )
                    assert page.url.rstrip("/").endswith("/library"), page.url
                    assert "unreadable-review" not in page.url
                    body_text = page.locator("body").inner_text()
                    assert "Archivo ilegible" not in body_text
                    assert "Unreadable file" not in body_text
                    folder_ui[code] = {
                        "status": folder_response.status,
                        "message": message,
                        "url_after": "/library",
                    }
                    captures[f"folder_{code}"] = _screenshot(
                        page, f"{EVIDENCE_PREFIX}-nomodels-folder-{code}.png", replacements
                    )
                    cancel = page.locator(
                        ".import-folder-dialog .form-actions button[type='button']"
                    )
                    if cancel.count() > 0:
                        cancel.first.click()
                        page.wait_for_selector(
                            ".import-folder-dialog", state="detached", timeout=10_000
                        )
                ui_results["folder_import"] = folder_ui

                # --- Visor (re-extracción) ES/EN ---
                viewer_ui: dict[str, Any] = {}
                _language(page, "Español", "es")
                page.goto(
                    origin + "/".join(["", "documents", "doc-imp23-seed"]),
                    wait_until="domcontentloaded",
                )
                page.wait_for_selector(".receipt-editor", timeout=30_000)
                if page.get_by_role("button", name="Editar", exact=True).count() == 1:
                    page.get_by_role("button", name="Editar", exact=True).click()
                for code, label, expected_text in (
                    ("es", "Español", _OCR_ES),
                    ("en", "English", _OCR_EN),
                ):
                    if code == "en":
                        _language(page, label, "en")
                    page.wait_for_selector(".receipt-reextract > button", timeout=30_000)
                    button = page.locator(".receipt-reextract > button")
                    button.wait_for(state="visible", timeout=20_000)
                    with page.expect_response(
                        lambda response: "/api/v1/documents/doc-imp23-seed/reextract" in response.url
                        and response.request.method == "POST",
                        timeout=60_000,
                    ) as reextract_info:
                        button.click()
                    reextract_response = reextract_info.value
                    assert reextract_response.status == 503, (code, reextract_response.status)
                    message = _wait_alert_text(
                        page,
                        ".receipt-reextract .form-error[role=alert]",
                        expected_text,
                    )
                    body_text = page.locator("body").inner_text()
                    assert "Archivo ilegible" not in body_text
                    assert "Unreadable file" not in body_text
                    viewer_ui[code] = {"status": reextract_response.status, "message": message}
                    captures[f"reextract_{code}"] = _screenshot(
                        page, f"{EVIDENCE_PREFIX}-nomodels-reextract-{code}.png", replacements
                    )
                ui_results["viewer_reextract"] = viewer_ui

                # --- Evals ES/EN ---
                evals_ui: dict[str, Any] = {}
                for code, label, expected_text in (
                    ("es", "Español", _OCR_ES),
                    ("en", "English", _OCR_EN),
                ):
                    _language(page, label, code)
                    page.goto(origin + "/evals", wait_until="domcontentloaded")
                    button = page.locator(".toolbar button.button-primary")
                    button.wait_for(state="visible", timeout=30_000)
                    with page.expect_response(
                        lambda response: response.url.rstrip("/").endswith("/api/v1/evals/runs")
                        and response.request.method == "POST",
                        timeout=60_000,
                    ) as evals_info:
                        button.click()
                    evals_response = evals_info.value
                    assert evals_response.status == 503, (code, evals_response.status)
                    assert evals_response.json() == {"error": {"code": "OCR_MODEL_UNAVAILABLE"}}
                    message = _wait_alert_text(
                        page, "section.view p.form-error[role=alert]", expected_text
                    )
                    body_text = page.locator("body").inner_text()
                    assert "Archivo ilegible" not in body_text
                    assert "Unreadable file" not in body_text
                    evals_ui[code] = {"status": evals_response.status, "message": message}
                    captures[f"evals_{code}"] = _screenshot(
                        page, f"{EVIDENCE_PREFIX}-nomodels-evals-{code}.png", replacements
                    )
                ui_results["evals"] = evals_ui

                assert events["page_errors"] == [], events["page_errors"]
                allowed_503 = {
                    "api/v1/documents",
                    "api/v1/documents/import-folder",
                    "api/v1/documents/import-folder/stream",
                    "api/v1/documents/doc-imp23-seed/reextract",
                    "api/v1/evals/runs",
                }
                unexpected = [
                    entry
                    for entry in events["server_errors"]
                    if entry not in allowed_503
                ]
                assert unexpected == [], unexpected
                assert all(entry in allowed_503 for entry in events["server_errors"])
            finally:
                context.close()
                browser.close()

        stop = _stop_via_bat(root, workdir, child_env)
        assert stop["returncode"] == 0, stop
        assert "DocLenz detenido" in stop["stdout"], stop
        _wait_port_closed(port)
        assert log_path.is_file() and log_path.stat().st_size > 0

        details = {
            "workdir": workdir.relative_to(PROJECT_ROOT).as_posix(),
            "version": _EXPECTED_VERSION,
            "models_present_at_start": False,
            "launcher": {
                **launch,
                "health": health,
                "health_seconds": health_seconds,
                "main_window_handle": 0,
                "port": port,
                "server_pid": server_pid,
            },
            "api": api_results,
            "ui": ui_results,
            "expected_5xx_503": sorted(set(events["server_errors"])),
            "browser": {
                "page_errors": events["page_errors"],
                "console_errors_expected_4xx": len(events["console_errors"]),
            },
            "stop": stop,
            "port_closed_after_stop": True,
            "captures": captures,
        }
        _write_evidence(
            f"{EVIDENCE_PREFIX}-ca02-nomodels-503-ui.json", details, replacements
        )
    finally:
        if root is not None:
            launch_env = _child_env(root["env_values"], port=port, offline=True)
            _stop_via_bat(root, workdir, launch_env)
        _cleanup_workdir(workdir, port)


def _read_shortcut(link_path: Path) -> dict[str, str]:
    script = (
        "$shell = New-Object -ComObject WScript.Shell; "
        "$shortcut = $shell.CreateShortcut($env:IMP23_LINK); "
        "$payload = @{ target = [string]$shortcut.TargetPath; "
        "arguments = [string]$shortcut.Arguments; "
        "working = [string]$shortcut.WorkingDirectory }; "
        "$payload | ConvertTo-Json -Compress"
    )
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", script],
        env={**os.environ, "IMP23_LINK": str(link_path)},
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip())


def _create_legacy_shortcut(link_path: Path, target_path: Path, workdir: Path) -> None:
    script = (
        "$shell = New-Object -ComObject WScript.Shell; "
        "$shortcut = $shell.CreateShortcut($env:IMP23_LINK); "
        "$shortcut.TargetPath = $env:IMP23_TARGET; "
        "$shortcut.WorkingDirectory = $env:IMP23_WORKDIR; "
        "$shortcut.WindowStyle = 1; "
        "$shortcut.Save()"
    )
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", script],
        env={
            **os.environ,
            "IMP23_LINK": str(link_path),
            "IMP23_TARGET": str(target_path),
            "IMP23_WORKDIR": str(workdir),
        },
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr


def _managed_seed_script() -> str:
    return """
import hashlib
import os
from decimal import Decimal
from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import Document, Receipt, SystemSettings, User
from app.adapters.db.seed import seed_database
from app.modules.auth.security import hash_password
from sqlalchemy import update

engine = make_engine(os.environ["SEED_DB_URL"])
sessions = make_session_factory(engine)
seed_database(
    sessions,
    hash_password(os.environ["SEED_ADMIN_PASSWORD"]),
    hash_password(os.environ["SEED_USER_PASSWORD"]),
)
with sessions.begin() as session:
    session.execute(
        update(SystemSettings)
        .where(SystemSettings.id == "default")
        .values(
            storage_path=os.environ["SEED_STORAGE_PATH"],
            quota_bytes=2048 * 1024 * 1024,
            llm_enabled=False,
            llm_provider="disabled",
            semantic_enabled=True,
        )
    )
    user = session.get(User, "user-imp23-user")
    if user is not None:
        user.display_name = "User Imp23"
    session.add(
        Document(
            id="doc-imp23-update",
            profile_id="factura",
            uploaded_by="admin",
            title="Comprobante sintetico IMP23 update",
            original_filename="doc-imp23-update.pdf",
            mime_type="application/pdf",
            detected_format="pdf",
            size_bytes=int(os.environ["SEED_DOC_SIZE"]),
            sha256=os.environ["SEED_DOC_SHA256"],
            storage_rel_path="doc-imp23-update.pdf",
            ocr_status="ready",
            review_status="confirmed",
            page_count=1,
        )
    )
    session.flush()
    session.add(
        Receipt(
            id="receipt-imp23-update",
            document_id="doc-imp23-update",
            receipt_type="factura",
            series="F001",
            correlative="00000123",
            receipt_number="F001-00000123",
            issuer_ruc="20123456786",
            issuer_name="Emisor Sintetico S.A.C.",
            total_amount=Decimal("118.00"),
            extraction_confidence=0.95,
        )
    )
engine.dispose()
"""


def _tree_hash(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(path.rglob("*")):
        if item.is_file():
            digest.update(item.relative_to(path).as_posix().encode("utf-8"))
            digest.update(b"\0")
            digest.update(item.read_bytes())
    return digest.hexdigest()


@pytest.mark.skipif(
    not _WINDOWS_READY,
    reason="Actualizacion gestionada real solo disponible en Windows con PowerShell",
)
def test_imp24_ca05_real_update_105_to_106_with_dist_releases_zip() -> None:
    dist_dir = PROJECT_ROOT / "dist-releases"
    source_installer = dist_dir / _INSTALLER_ZIP_NAME
    source_update = dist_dir / _UPDATE_ZIP_NAME
    assert source_installer.is_file(), "missing real installer zip in dist-releases"
    assert source_update.is_file(), "missing real update zip in dist-releases"
    assert source_installer.stat().st_size == _INSTALLER_ZIP_BYTES
    assert hashlib.sha256(source_installer.read_bytes()).hexdigest() == _INSTALLER_ZIP_SHA256
    assert source_update.stat().st_size == _UPDATE_ZIP_BYTES
    assert hashlib.sha256(source_update.read_bytes()).hexdigest() == _UPDATE_ZIP_SHA256
    with zipfile.ZipFile(source_installer) as installer_archive:
        assert _UPDATE_ZIP_NAME in installer_archive.namelist()
        embedded_payload = installer_archive.read(_UPDATE_ZIP_NAME)
    assert len(embedded_payload) == _UPDATE_ZIP_BYTES
    assert hashlib.sha256(embedded_payload).hexdigest() == _UPDATE_ZIP_SHA256
    assert embedded_payload == source_update.read_bytes(), "embedded payload differs from update"

    port = _free_port()
    workdir = TESTS_TMP / f"imp23-real-update-{uuid4().hex[:16]}"
    workdir.mkdir(parents=True)
    origin = f"http://127.0.0.1:{port}"
    replacements: dict[str, str] = {}
    root: dict[str, Any] | None = None
    old_process: subprocess.Popen[bytes] | None = None
    log_handle: Any = None
    try:
        repo_python = _repo_python()
        root = _make_isolated_root(workdir, port, repo_python, seed_image_document=False)
        app_root: Path = root["app_root"]
        replacements = {
            str(PROJECT_ROOT): "<PROJECT_ROOT>",
            str(app_root): "<ISO_ROOT>",
            str(workdir): "<WORKDIR>",
            origin: "<ISO_ORIGIN>",
        }
        (app_root / "VERSION").write_text("1.0.5\n", encoding="utf-8")
        (app_root / ".backups").mkdir()
        repo_ocr_dir = PROJECT_ROOT / "data" / "models" / "ocr"
        isolated_ocr = app_root / "data" / "models" / "ocr"
        isolated_ocr.mkdir(parents=True)
        for name in ("PP-OCRv6_rec_small.onnx", "ppocrv6_dict.txt"):
            shutil.copy2(repo_ocr_dir / name, isolated_ocr / name)
        pdf_bytes = b"%PDF-1.4\n% synthetic imp23 update document\n%%EOF\n"
        storage = root["storage"]
        (storage / "doc-imp23-update.pdf").write_bytes(pdf_bytes)
        sentinel = app_root / "data" / "centinela-imp23.txt"
        sentinel.write_bytes(b"centinela-sintetico-imp23\n")

        update_copy = workdir / _UPDATE_ZIP_NAME
        update_copy.write_bytes(embedded_payload)
        assert hashlib.sha256(update_copy.read_bytes()).hexdigest() == _UPDATE_ZIP_SHA256
        with zipfile.ZipFile(update_copy) as archive:
            names = set(archive.namelist())
            manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
            assert manifest["version"] == _EXPECTED_VERSION
            assert archive.read("VERSION") == b"1.0.6\n"
            assert "backend/app/adapters/embeddings/model_assets.py" in names
            assert "tools/dist/Iniciar-DocLenz.vbs" in names
            assert "tools/dist/Detener-DocLenz.bat" in names
            assert "tools/dist/README-INSTALACION.txt" in names
            assert len(names) == 118 and len(manifest["files"]) == 117
            for excluded in (
                "tools/dist/Generar-Release.bat",
                "tools/dist/Instalar-DocLenz.bat",
                "tools/dist/install-doclenz.ps1",
            ):
                assert excluded not in names, excluded

        desktop_dir = workdir / "Desktop"
        programs_dir = workdir / "Programs"
        desktop_dir.mkdir()
        programs_dir.mkdir()
        _create_legacy_shortcut(
            desktop_dir / "DocLenz.lnk", app_root / "Iniciar-DocLenz.bat", app_root
        )

        child_env = _child_env(
            root["env_values"],
            port=port,
            offline=True,
            extra={
                "DOCLENZ_DESKTOP_DIR": str(desktop_dir),
                "DOCLENZ_PROGRAMS_DIR": str(programs_dir),
                "SEED_ADMIN_PASSWORD": _ADMIN_PASSWORD,
                "SEED_USER_PASSWORD": _USER_PASSWORD,
                "SEED_DOC_SIZE": str(len(pdf_bytes)),
                "SEED_DOC_SHA256": hashlib.sha256(pdf_bytes).hexdigest(),
            },
        )
        # Preserve legacy .env without FASTEMBED_CACHE_PATH to verify migration.
        env_file = app_root / ".env"
        legacy_env = "\n".join(
            line for line in env_file.read_text(encoding="utf-8").splitlines()
            if not line.startswith("FASTEMBED_CACHE_PATH=")
        ) + "\n"
        env_file.write_text(legacy_env, encoding="utf-8")
        env_text_before = env_file.read_text(encoding="utf-8")
        child_env.pop("FASTEMBED_CACHE_PATH", None)

        migrated = subprocess.run(
            [str(root["iso_python"]), "-m", "alembic", "upgrade", "head"],
            cwd=app_root / "backend",
            env=child_env,
            capture_output=True,
            text=True,
            check=False,
            timeout=180,
        )
        assert migrated.returncode == 0, migrated.stderr[-2000:]
        seeded = subprocess.run(
            [str(root["iso_python"]), "-c", _managed_seed_script()],
            cwd=app_root / "backend",
            env={
                **child_env,
                "SEED_DB_URL": root["db_url"],
                "SEED_STORAGE_PATH": root["storage_forward"],
                "SEED_ADMIN_PASSWORD": _ADMIN_PASSWORD,
                "SEED_USER_PASSWORD": _USER_PASSWORD,
                "SEED_DOC_SIZE": str(len(pdf_bytes)),
                "SEED_DOC_SHA256": hashlib.sha256(pdf_bytes).hexdigest(),
            },
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        assert seeded.returncode == 0, seeded.stderr[-2000:]

        log_path = workdir / "uvicorn-old.log"
        log_handle = log_path.open("wb")
        old_process = subprocess.Popen(
            [
                str(root["iso_python"]),
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
            ],
            cwd=app_root / "backend",
            env=child_env,
            stdin=subprocess.DEVNULL,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        old_pid = old_process.pid
        health_before, before_seconds = _wait_health(origin, "1.0.5", 60.0)
        assert health_before == {
            "status": "ok",
            "db_backend": "sqlite",
            "llm_enabled": False,
            "version": "1.0.5",
        }

        admin = ApiClient.login(origin, ADMIN_USERNAME, _ADMIN_PASSWORD)
        started = time.monotonic()
        response = admin.request(
            "POST",
            "/api/v1/settings/update/apply",
            form={"confirm": "true"},
            files=[("file", _UPDATE_ZIP_NAME, update_copy.read_bytes(), "application/zip")],
        )
        apply_seconds = round(time.monotonic() - started, 3)
        assert response.status == 200, (response.status, response.text()[:400])
        assert response.json() == {
            "status": "restarting",
            "previous_version": "1.0.5",
            "target_version": _EXPECTED_VERSION,
            "backup_created": True,
            "restart_required": True,
        }
        death_started = time.monotonic()
        try:
            old_exit_code = old_process.wait(timeout=12.0)
        except subprocess.TimeoutExpired:
            raise AssertionError("old uvicorn did not stop in 12s") from None
        old_death_seconds = round(time.monotonic() - death_started, 3)
        assert old_exit_code is not None

        health_after, relaunch_seconds = _wait_health(origin, _EXPECTED_VERSION, 90.0)
        assert health_after == {
            "status": "ok",
            "db_backend": "sqlite",
            "llm_enabled": False,
            "version": _EXPECTED_VERSION,
        }
        new_pids = _netstat_listening_pids(port)
        assert new_pids and old_pid not in new_pids
        new_pid = min(new_pids)
        assert _main_window_handle(new_pid) == 0

        env_text_after = env_file.read_text(encoding="utf-8")
        cache_line = f"FASTEMBED_CACHE_PATH={(app_root / 'data' / 'models' / 'embeddings').as_posix()}"
        assert env_text_after.startswith(env_text_before)
        assert env_text_after.count("FASTEMBED_CACHE_PATH=") == 1
        assert cache_line in env_text_after.splitlines()
        assert sentinel.read_bytes() == b"centinela-sintetico-imp23\n"
        assert (storage / "doc-imp23-update.pdf").read_bytes() == pdf_bytes
        assert (app_root / "VERSION").read_text(encoding="utf-8").strip() == _EXPECTED_VERSION
        new_log = app_root / "data" / "logs" / "doclenz.log"
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline and not (
            new_log.is_file() and new_log.stat().st_size > 0
        ):
            time.sleep(0.25)
        assert new_log.is_file() and new_log.stat().st_size > 0

        desktop_written = _read_shortcut(desktop_dir / "DocLenz.lnk")
        assert desktop_written["target"].lower().endswith("wscript.exe")
        assert "Iniciar-DocLenz.vbs" in desktop_written["arguments"]
        start_group = programs_dir / "DocLenz"
        start_written = _read_shortcut(start_group / "DocLenz.lnk")
        assert start_written["target"].lower().endswith("wscript.exe")
        assert "Iniciar-DocLenz.vbs" in start_written["arguments"]
        stop_written = _read_shortcut(start_group / "Detener DocLenz.lnk")
        assert stop_written["target"].lower().endswith("detener-doclenz.bat")
        assert not (app_root / ".update-staging").exists() or list(
            (app_root / ".update-staging").iterdir()
        ) == []
        assert list(app_root.rglob("update-error.log")) == []
        assert json.loads(
            (app_root / ".update-status.json").read_text(encoding="utf-8")
        ) == {"status": "applied"}

        connection = sqlite3.connect(f"file:{root['db_file'].as_posix()}?mode=ro", uri=True)
        try:
            users = connection.execute(
                "SELECT username, role, is_active FROM users ORDER BY username"
            ).fetchall()
            documents = connection.execute(
                "SELECT id, title FROM documents ORDER BY id"
            ).fetchall()
            receipts = connection.execute(
                "SELECT id, document_id, receipt_number FROM receipts ORDER BY id"
            ).fetchall()
        finally:
            connection.close()
        assert users == [("admin", "admin", 1), ("user", "user", 1)], users
        assert documents == [("doc-imp23-update", "Comprobante sintetico IMP23 update")]
        assert receipts == [("receipt-imp23-update", "doc-imp23-update", "F001-00000123")]

        status_response = expect(
            admin.request("GET", "/api/v1/settings/update/status"), 200
        ).json()
        assert status_response == {
            "current_version": _EXPECTED_VERSION,
            "update_supported": True,
            "last_update_status": "applied",
        }
        assert not (app_root / "data" / "models" / "embeddings").exists() or _tree_snapshot(
            app_root / "data" / "models" / "embeddings"
        )["files"] == 0

        stop = _stop_via_bat(root, workdir, child_env)
        assert stop["returncode"] == 0, stop
        assert "DocLenz detenido" in stop["stdout"], stop
        _wait_port_closed(port)
        assert _netstat_listening_pids(port) == set()
        assert update_copy.stat().st_size == _UPDATE_ZIP_BYTES
        assert hashlib.sha256(update_copy.read_bytes()).hexdigest() == _UPDATE_ZIP_SHA256
        assert source_installer.stat().st_size == _INSTALLER_ZIP_BYTES
        assert hashlib.sha256(source_installer.read_bytes()).hexdigest() == _INSTALLER_ZIP_SHA256

        details = {
            "workdir": workdir.relative_to(PROJECT_ROOT).as_posix(),
            "package_source": "dist-releases",
            "source_zip_unmodified": True,
            "embedded_payload_from_final_installer": True,
            "update_zip": {
                "name": _UPDATE_ZIP_NAME,
                "bytes": _UPDATE_ZIP_BYTES,
                "sha256": _UPDATE_ZIP_SHA256,
                "manifest_version": manifest["version"],
                "entries": len(names),
                "files": len(manifest["files"]),
                "tools_dist_readme_included": True,
                "excluded_tools_dist_absent": True,
            },
            "health_before": health_before,
            "health_before_seconds": before_seconds,
            "apply_status": response.status,
            "apply_body": response.json(),
            "apply_seconds": apply_seconds,
            "old_exit_code": old_exit_code,
            "old_death_seconds": old_death_seconds,
            "relaunch_seconds": relaunch_seconds,
            "health_after": health_after,
            "main_window_handle": 0,
            "log_created": True,
            "env_preserved_with_fastembed_key": True,
            "shortcuts_migrated": {
                "desktop_doclenz": "wscript.exe + Iniciar-DocLenz.vbs",
                "start_doclenz": "wscript.exe + Iniciar-DocLenz.vbs",
                "start_detener": "Detener-DocLenz.bat",
            },
            "sentinel_preserved": True,
            "document_preserved": True,
            "users_preserved": True,
            "receipts_preserved": True,
            "staging_clean": True,
            "update_error_log_absent": True,
            "status_after": status_response,
            "embeddings_provision_skipped_offline": True,
            "stop": stop,
            "port_closed_after_stop": True,
        }
        _write_evidence(
            f"{EVIDENCE_PREFIX}-ca05-real-update-104-105.json", details, replacements
        )
    finally:
        if old_process is not None and old_process.poll() is None:
            _kill_tree(old_process.pid)
            try:
                old_process.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                pass
        if log_handle is not None:
            log_handle.close()
        if root is not None:
            launch_env = _child_env(root["env_values"], port=port, offline=True)
            _stop_via_bat(root, workdir, launch_env)
        _cleanup_workdir(workdir, port)
