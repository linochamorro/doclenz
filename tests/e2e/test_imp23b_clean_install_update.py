"""IMP25-T03 (CA-03/CA-05): ciclo real aislado v0.9.9 equivalente -> boleta/Evals
-> update 1.0.0 con recarga automatica real del navegador.

Extrae el payload embebido v1.0.0 de ``doclenz-installer-v1.0.0.zip`` (sin
tocar la instalacion real), reproduce el layout/whitelist del instalador en
``tests/.tmp`` con ``VERSION=0.9.9`` (instalacion aislada equivalente a
v0.9.9) y aplica ``doclenz-update-v1.0.0.zip`` real en un solo paso desde la UI
real de Configuracion -> Sistema -> Actualizacion del sistema, con el worker
instalado sustituido por un centinela. Observa la barra de progreso
determinada (15 -> 40 -> 45-90 -> 100), el boton deshabilitado tras exito, la
recarga automatica sin Ctrl+F5 y el aviso restaurado tras la recarga; verifica
health/Footer/Sistema v1.0.0, ausencia de #search-phrase/#search-mode,
busqueda exacta con/sin tilde, datos/usuarios/``.env``/respaldos intactos y
reinicio silencioso. Playwright real sin mocks; 100 % datos sinteticos.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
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
    Path(os.environ["DOCLENZ_IMP23B_EVIDENCE_DIR"]).resolve()
    if os.environ.get("DOCLENZ_IMP23B_EVIDENCE_DIR")
    else None
)
EVIDENCE_PREFIX = os.environ.get("DOCLENZ_IMP23B_EVIDENCE_PREFIX", "IMP23B-T02-tester")

_FINAL_INSTALLER_NAME = "doclenz-installer-v1.0.0.zip"
_FINAL_INSTALLER_BYTES = 1_051_451
_FINAL_INSTALLER_SHA256 = "967257bc74a6f4bcafd360118954de172946c28b51e1bb73a7a76e8aa1773b31"
_EMBEDDED_PAYLOAD_NAME = "doclenz-update-v1.0.0.zip"
_EMBEDDED_PAYLOAD_BYTES = 1_052_936
_EMBEDDED_PAYLOAD_SHA256 = (
    "0f5900c3aa2830f13f7dcae84df9a7a354897ead28f3ad0a9198dcc6355731b2"
)
_FINAL_UPDATE_NAME = "doclenz-update-v1.0.0.zip"
_FINAL_UPDATE_BYTES = 1_052_936
_FINAL_UPDATE_SHA256 = "0f5900c3aa2830f13f7dcae84df9a7a354897ead28f3ad0a9198dcc6355731b2"

_EXPECTED_VERSION_BEFORE = "0.9.9"
_EXPECTED_VERSION_AFTER = "1.0.0"
_EXCLUDED_DIST_BASENAMES = (
    "Generar-Release.bat",
    "Instalar-DocLenz.bat",
    "install-doclenz.ps1",
)
_OCR_SHA256 = {
    "PP-OCRv6_rec_small.onnx": "6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884",
    "ppocrv6_dict.txt": "b5f2bfe2bdd9448429e3e82b51c789775d9b42f2403d082b00662eb77e401c5d",
}
_SENTINEL_BYTES = b"centinela-sintetico-imp23b-ca03\n"
_PREEXISTING_BACKUP = b"respaldo-sintetico-preexistente-imp23b-ca03\n"
_CENTINELA_SCRIPT = (
    "param([string]$AppRoot, [string]$JobDir, [int]$ServerPid = 0, [int]$Port = 8000)\n"
    "$ErrorActionPreference = 'Stop'\n"
    "$markerDir = Join-Path $AppRoot 'data'\n"
    "if (-not (Test-Path -LiteralPath $markerDir -PathType Container)) {\n"
    "  New-Item -ItemType Directory -Path $markerDir -Force | Out-Null\n"
    "}\n"
    "$marker = Join-Path $markerDir 'installed-worker-used.txt'\n"
    "Set-Content -LiteralPath $marker -Value 'installed worker executed' -Encoding UTF8\n"
    "exit 1\n"
)

# Credenciales y secreto 100 % sinteticos, armados por fragmentos.
_ADMIN_PASSWORD = "Imp23b" + "Admin#" + "2026" + "Synth!"
_USER_PASSWORD = "Imp23b" + "User#" + "2026" + "Synth!"
_AUTH_SECRET = (
    "imp23b-" + "synthetic-" + "signing-" + "key-" + "0123456789abcdef" + "0123456789"
)

_BOLETA_TEMPLATE = """\
BOLETA DE VENTA ELECTRONICA
RUC: 20123456786
Emisor: Comercial La Esquina S.A.C.
Direccion: Jr. Los Olivos 321, Lima
Fecha de emision: 2026-06-12
Hora: 09:30
MONEDA: PEN
Serie B020-{correlative}
CLIENTE: DNI 70123456 Marta Quispe
Subtotal: 120.00
IGV: 21.60
Total: 141.60
1 UNI Servicio de prueba temporal 120.00 120.00
{marker}
"""

_WINDOWS_READY = (
    os.name == "nt"
    and shutil.which("powershell.exe") is not None
    and shutil.which("wscript.exe") is not None
)


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _sanitize_text(text: str, replacements: dict[str, str]) -> str:
    result = text
    for old, new in replacements.items():
        if old:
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


def _related_process_pids(workdir: Path, port: int) -> set[int]:
    script = (
        "$needle = $env:IMP23B_WORKDIR; "
        "$portNeedle = '127.0.0.1:' + $env:IMP23B_PORT; "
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
            env={**os.environ, "IMP23B_WORKDIR": str(workdir), "IMP23B_PORT": str(port)},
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


def _process_exists(pid: int) -> bool:
    script = (
        f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ Write-Output 1 }} "
        "else { Write-Output 0 }"
    )
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", script],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    return bool(lines and lines[-1] == "1")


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


def _wait_health(
    base_url: str, expected_version: str, timeout: float
) -> tuple[dict[str, Any], float]:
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


def _render_boleta(text: str, *, fmt: str) -> bytes:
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
        "boleta_png": fixtures / "boleta-imp23b.png",
        "boleta_jpg": fixtures / "boleta-imp23b.jpg",
    }
    paths["boleta_png"].write_bytes(
        _render_boleta(
            _BOLETA_TEMPLATE.format(
                correlative="00000101", marker="ZZIMP23BBOLETAPNG2026"
            ),
            fmt="png",
        )
    )
    paths["boleta_jpg"].write_bytes(
        _render_boleta(
            _BOLETA_TEMPLATE.format(
                correlative="00000102", marker="ZZIMP23BBOLETAJPG2026"
            ),
            fmt="jpg",
        )
    )
    return paths


_SEED_SCRIPT = """
import os
from datetime import date
from decimal import Decimal
from sqlalchemy import update
from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import Document, Receipt, SystemSettings
from app.adapters.db.seed import seed_database
from app.modules.auth.security import hash_password

engine = make_engine(os.environ["DOCLENZ_DB_URL"])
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
            storage_path=os.environ["DOCLENZ_STORAGE_PATH"],
            quota_bytes=2048 * 1024 * 1024,
            llm_enabled=False,
            llm_provider="disabled",
            semantic_enabled=True,
        )
    )
    session.add(
        Document(
            id="doc-imp23b-seed",
            profile_id="boleta",
            uploaded_by="admin",
            title="Comprobante sintetico semilla IMP23B",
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
            id="receipt-imp23b-seed",
            document_id="doc-imp23b-seed",
            receipt_type="boleta",
            series="B020",
            correlative="00000077",
            receipt_number="B020-00000077",
            issue_date=date(2026, 6, 12),
            issuer_ruc="20123456786",
            issuer_name="Comercial La Esquina S.A.C.",
            total_amount=Decimal("59.00"),
            extraction_confidence=0.95,
        )
    )
engine.dispose()
"""


def _create_shortcut(
    link_path: Path,
    target_path: Path,
    *,
    arguments: str,
    workdir: Path,
    window_style: int = 1,
) -> None:
    script = (
        "$shell = New-Object -ComObject WScript.Shell; "
        "$shortcut = $shell.CreateShortcut($env:IMP23B_LINK); "
        "$shortcut.TargetPath = $env:IMP23B_TARGET; "
        "$shortcut.Arguments = $env:IMP23B_ARGS; "
        "$shortcut.WorkingDirectory = $env:IMP23B_WORKDIR; "
        "$shortcut.WindowStyle = [int]$env:IMP23B_STYLE; "
        "$shortcut.Save()"
    )
    link_path.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", script],
        env={
            **os.environ,
            "IMP23B_LINK": str(link_path),
            "IMP23B_TARGET": str(target_path),
            "IMP23B_ARGS": arguments,
            "IMP23B_WORKDIR": str(workdir),
            "IMP23B_STYLE": str(window_style),
        },
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr


def _read_shortcut(link_path: Path) -> dict[str, str]:
    script = (
        "$shell = New-Object -ComObject WScript.Shell; "
        "$shortcut = $shell.CreateShortcut($env:IMP23B_LINK); "
        "$payload = @{ target = [string]$shortcut.TargetPath; "
        "arguments = [string]$shortcut.Arguments; "
        "working = [string]$shortcut.WorkingDirectory }; "
        "$payload | ConvertTo-Json -Compress"
    )
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", script],
        env={**os.environ, "IMP23B_LINK": str(link_path)},
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip())


def _child_env(env_values: dict[str, str], *, extra: dict[str, str] | None = None) -> dict[str, str]:
    env = os.environ.copy()
    for key in list(env):
        upper = key.upper()
        if upper.startswith(("PYTEST", "DOCLENZ_")):
            env.pop(key, None)
        if upper in {"LLM_ENABLED", "LLM_PROVIDER", "FASTEMBED_CACHE_PATH", "HF_HUB_OFFLINE"}:
            env.pop(key, None)
    env.update(env_values)
    env["PYTHONUNBUFFERED"] = "1"
    env["HF_HUB_OFFLINE"] = "1"
    if extra:
        env.update(extra)
    return env


def _prepare_final_install(workdir: Path, port: int, repo_python: Path) -> dict[str, Any]:
    """Reproduce en aislamiento el layout del instalador final v1.0.0.

    El payload v1.0.0 se extrae del instalador final y se escribe con
    ``VERSION=0.9.9`` para representar una instalacion aislada equivalente a
    v0.9.9 lista para actualizar directo a v1.0.0 en un solo paso.
    """

    workdir.mkdir(parents=True, exist_ok=True)
    dist_dir = PROJECT_ROOT / "dist-releases"
    installer_source = dist_dir / _FINAL_INSTALLER_NAME
    update_source = dist_dir / _FINAL_UPDATE_NAME
    assert installer_source.is_file(), "missing final installer in dist-releases"
    assert update_source.is_file(), "missing final update in dist-releases"
    assert installer_source.stat().st_size == _FINAL_INSTALLER_BYTES
    assert _sha256_bytes(installer_source.read_bytes()) == _FINAL_INSTALLER_SHA256
    assert update_source.stat().st_size == _FINAL_UPDATE_BYTES
    assert _sha256_bytes(update_source.read_bytes()) == _FINAL_UPDATE_SHA256

    with zipfile.ZipFile(installer_source) as installer_zip:
        assert set(installer_zip.namelist()) == {
            "Instalar-DocLenz.bat",
            "scripts/install-doclenz.ps1",
            "README-INSTALACION.txt",
            _EMBEDDED_PAYLOAD_NAME,
        }
        embedded_payload = installer_zip.read(_EMBEDDED_PAYLOAD_NAME)
    assert len(embedded_payload) == _EMBEDDED_PAYLOAD_BYTES
    assert _sha256_bytes(embedded_payload) == _EMBEDDED_PAYLOAD_SHA256
    assert embedded_payload == update_source.read_bytes(), (
        "embedded payload must be byte-identical to final update zip"
    )
    payload_copy = workdir / "installer-embedded" / _EMBEDDED_PAYLOAD_NAME
    payload_copy.parent.mkdir(parents=True)
    payload_copy.write_bytes(embedded_payload)

    app_root = workdir / "app"
    app_root.mkdir(parents=True)
    with zipfile.ZipFile(payload_copy) as archive:
        names = archive.namelist()
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
        assert len(names) == 118 and len(manifest["files"]) == 117
        assert manifest["version"] == _EXPECTED_VERSION_AFTER
        assert archive.read("VERSION") == b"1.0.0\n"
        assert "tools/dist/README-INSTALACION.txt" in names
        for excluded in _EXCLUDED_DIST_BASENAMES:
            assert f"tools/dist/{excluded}" not in names, excluded
        listed = {str(item["path"]): item for item in manifest["files"]}
        actual = set(names) - {"manifest.json"}
        assert set(listed) == actual
        for relative in sorted(actual):
            data = archive.read(relative)
            assert len(data) == int(listed[relative]["size"]), relative
            assert _sha256_bytes(data) == listed[relative]["sha256"], relative
            parts = relative.split("/")
            assert not relative.startswith("/") and "\\" not in relative
            assert ".." not in parts and "" not in parts
            target = app_root / Path(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    # Instalacion aislada equivalente a v0.9.9 (antes de la actualizacion).
    (app_root / "VERSION").write_text(f"{_EXPECTED_VERSION_BEFORE}\n", encoding="utf-8")

    update_copy = workdir / _FINAL_UPDATE_NAME
    shutil.copy2(update_source, update_copy)
    assert update_copy.stat().st_size == _FINAL_UPDATE_BYTES
    assert _sha256_bytes(update_copy.read_bytes()) == _FINAL_UPDATE_SHA256
    assert update_copy.read_bytes() == embedded_payload

    # Envoltorio raiz que crea el instalador (Iniciar-DocLenz.bat).
    (app_root / "Iniciar-DocLenz.bat").write_bytes(
        b'@echo off\r\ncall "%~dp0tools\\dist\\Iniciar-DocLenz.bat" %*\r\n'
    )

    # Venv aislado sin descargar dependencias: .pth al site-packages del repo.
    backend_dir = app_root / "backend"
    venv_dir = backend_dir / ".venv"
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
    assert iso_site.is_dir() and repo_site.is_dir()
    (iso_site / "doclenz_repo_site.pth").write_text(
        repo_site.as_posix() + "\n", encoding="utf-8"
    )

    data_dir = app_root / "data"
    storage = data_dir / "documents"
    backups = storage / ".backups"
    backups.mkdir(parents=True)
    (backups / "doclenz-backup-20260101-01.zip").write_bytes(_PREEXISTING_BACKUP)

    repo_ocr = PROJECT_ROOT / "data" / "models" / "ocr"
    isolated_ocr = data_dir / "models" / "ocr"
    isolated_ocr.mkdir(parents=True)
    for name, expected_hash in _OCR_SHA256.items():
        source = repo_ocr / name
        assert source.is_file(), "missing local OCR model in repo data"
        shutil.copy2(source, isolated_ocr / name)
        assert _sha256_bytes((isolated_ocr / name).read_bytes()) == expected_hash

    repo_embeddings = PROJECT_ROOT / "data" / "models" / "embeddings"
    assert repo_embeddings.is_dir(), "missing local FastEmbed cache in repo data"
    isolated_embeddings = data_dir / "models" / "embeddings"
    shutil.copytree(repo_embeddings, isolated_embeddings)

    fixtures = _write_fixtures(workdir / "fixtures")
    seed_bytes = fixtures["boleta_png"].read_bytes()
    (storage / "boleta-semilla.png").write_bytes(seed_bytes)
    sentinel = data_dir / "centinela-imp23b.txt"
    sentinel.write_bytes(_SENTINEL_BYTES)

    forward_root = app_root.as_posix()
    db_url = "sqlite+pysqlite:///" + "/".join([forward_root, "data", "doclenz.db"])
    storage_forward = "/".join([forward_root, "data", "documents"])
    cache_forward = "/".join([forward_root, "data", "models", "embeddings"])
    env_lines = [
        "# DocLenz local production configuration (isolated IMP23B verification).",
        "DOCLENZ_ENV=production",
        "DOCLENZ_DB_BACKEND=sqlite",
        f"DOCLENZ_DB_URL={db_url}",
        f"DOCLENZ_AUTH_SECRET={_AUTH_SECRET}",
        "DOCLENZ_HOST=127.0.0.1",
        f"DOCLENZ_PORT={port}",
        f"DOCLENZ_STORAGE_PATH={storage_forward}",
        f"FASTEMBED_CACHE_PATH={cache_forward}",
        f"DOCLENZ_CORS_ALLOWED_ORIGINS=http://127.0.0.1:{port},http://localhost:{port}",
        "DOCLENZ_MANAGED_RESTART=1",
        "LLM_ENABLED=false",
        "LLM_PROVIDER=disabled",
    ]
    env_file = app_root / ".env"
    env_file.write_text("\n".join(env_lines) + "\n", encoding="utf-8")

    desktop_dir = workdir / "Desktop"
    programs_dir = workdir / "Programs"
    desktop_dir.mkdir()
    programs_dir.mkdir()
    wscript = Path(os.environ.get("SystemRoot", "")) / "System32" / "wscript.exe"
    vbs = app_root / "tools" / "dist" / "Iniciar-DocLenz.vbs"
    stop_bat = app_root / "tools" / "dist" / "Detener-DocLenz.bat"
    _create_shortcut(
        desktop_dir / "DocLenz.lnk",
        wscript,
        arguments='"' + str(vbs) + '"',
        workdir=app_root,
    )
    _create_shortcut(
        programs_dir / "DocLenz" / "DocLenz.lnk",
        wscript,
        arguments='"' + str(vbs) + '"',
        workdir=app_root,
    )
    _create_shortcut(
        programs_dir / "DocLenz" / "Detener DocLenz.lnk",
        stop_bat,
        arguments="",
        workdir=app_root,
        window_style=7,
    )

    env_values = {
        "DOCLENZ_ENV": "production",
        "DOCLENZ_DB_BACKEND": "sqlite",
        "DOCLENZ_DB_URL": db_url,
        "DOCLENZ_AUTH_SECRET": _AUTH_SECRET,
        "DOCLENZ_HOST": "127.0.0.1",
        "DOCLENZ_PORT": str(port),
        "DOCLENZ_STORAGE_PATH": storage_forward,
        "FASTEMBED_CACHE_PATH": cache_forward,
        "DOCLENZ_CORS_ALLOWED_ORIGINS": (
            f"http://127.0.0.1:{port},http://localhost:{port}"
        ),
        "DOCLENZ_MANAGED_RESTART": "1",
        "LLM_ENABLED": "false",
        "LLM_PROVIDER": "disabled",
        "DOCLENZ_DESKTOP_DIR": str(desktop_dir),
        "DOCLENZ_PROGRAMS_DIR": str(programs_dir),
    }
    return {
        "app_root": app_root,
        "backend_dir": backend_dir,
        "iso_python": iso_python,
        "data_dir": data_dir,
        "storage": storage,
        "backups": backups,
        "db_file": data_dir / "doclenz.db",
        "env_file": env_file,
        "sentinel": sentinel,
        "seed_doc": storage / "boleta-semilla.png",
        "fixtures": fixtures,
        "desktop_dir": desktop_dir,
        "programs_dir": programs_dir,
        "vbs": vbs,
        "stop_bat": stop_bat,
        "wscript": wscript,
        "update_copy": update_copy,
        "env_values": env_values,
        "installer_source": installer_source,
        "update_source": update_source,
    }


def _migrate_and_seed(root: dict[str, Any], env: dict[str, str]) -> None:
    app_root: Path = root["app_root"]
    iso_python: Path = root["iso_python"]
    backend_dir: Path = root["backend_dir"]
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
        "SEED_ADMIN_PASSWORD": _ADMIN_PASSWORD,
        "SEED_USER_PASSWORD": _USER_PASSWORD,
        "SEED_DOC_SIZE": str(root["seed_doc"].stat().st_size),
        "SEED_DOC_SHA256": _sha256_bytes(root["seed_doc"].read_bytes()),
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


def _launch_vbs(root: dict[str, Any], workdir: Path, env: dict[str, str]) -> dict[str, Any]:
    wscript: Path = root["wscript"]
    assert wscript.is_file()
    started = time.monotonic()
    launched = subprocess.run(
        [str(wscript), str(root["vbs"]), "--no-browser"],
        cwd=workdir,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert launched.returncode == 0, launched.stderr
    return {"launch_submit_seconds": round(time.monotonic() - started, 3)}


def _stop_via_bat(root: dict[str, Any], workdir: Path, env: dict[str, str]) -> dict[str, Any]:
    started = time.monotonic()
    stopped = subprocess.run(
        ["cmd.exe", "/d", "/c", str(root["stop_bat"])],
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


def _patch_issuer_name(client: ApiClient, document_id: str, issuer_name: str) -> dict[str, Any]:
    detail = expect(client.request("GET", f"/api/v1/documents/{document_id}"), 200).json()
    receipt = detail["receipt"]
    payload = {
        "receipt_type": receipt["receipt_type"],
        "series": receipt.get("series"),
        "correlative": receipt.get("correlative"),
        "issue_date": receipt.get("issue_date"),
        "issue_time": receipt.get("issue_time"),
        "due_date": receipt.get("due_date"),
        "currency": receipt.get("currency") or "PEN",
        "payment_method": receipt.get("payment_method"),
        "issuer_ruc": receipt.get("issuer_ruc"),
        "issuer_name": issuer_name,
        "issuer_address": receipt.get("issuer_address"),
        "customer_doc_type": receipt.get("customer_doc_type"),
        "customer_doc_number": receipt.get("customer_doc_number"),
        "customer_name": receipt.get("customer_name"),
        "customer_address": receipt.get("customer_address"),
        "subtotal": receipt.get("subtotal"),
        "tax_igv": receipt.get("tax_igv"),
        "discount_amount": receipt.get("discount_amount"),
        "other_charges": receipt.get("other_charges"),
        "total_amount": receipt.get("total_amount"),
        "items": [
            {
                "line_number": item["line_number"],
                "quantity": item.get("quantity"),
                "unit": item.get("unit"),
                "description": item["description"],
                "unit_price": item.get("unit_price"),
                "line_total": item.get("line_total"),
            }
            for item in receipt.get("items", [])
        ],
        "keep_draft": False,
    }
    patched = expect(
        client.request(
            "PATCH", f"/api/v1/documents/{document_id}/receipt", json_body=payload
        ),
        200,
    ).json()
    assert patched["receipt"]["issuer_name"] == issuer_name, patched["receipt"]
    assert patched["review_status"] == "confirmed", patched
    return patched


def _create_accent_pair(client: ApiClient) -> dict[str, dict[str, str]]:
    template = (
        "FACTURA ELECTRONICA\n"
        "RUC: 20123456786\n"
        "RAZON SOCIAL: {issuer}\n"
        "DIRECCION: Av. Sintetica 100, Lima\n"
        "FECHA DE EMISION: 2026-06-15\n"
        "MONEDA: PEN\n"
        "SERIE: F024  CORRELATIVO: {correlative}\n"
        "CLIENTE: DNI 70123456 Marta Quispe\n"
        "SUBTOTAL: 100.00\n"
        "IGV: 18.00\n"
        "TOTAL: 118.00\n"
        "1 UNI Servicio sintetico 100.00 100.00\n"
    )
    docs: dict[str, dict[str, str]] = {}
    for key, issuer, correlative in (
        ("accented", "BOTICA PRÓCERES FARMA", "00000501"),
        ("plain", "BOTICA PROCERES FARMA", "00000502"),
    ):
        pdf = _digital_pdf(template.format(issuer=issuer, correlative=correlative))
        created = expect(
            client.request(
                "POST",
                "/api/v1/documents",
                form={"profile_id": "factura", "title": f"imp24-{key}.pdf"},
                files=[("file", f"imp24-{key}.pdf", pdf, "application/pdf")],
            ),
            201,
        ).json()
        document_id = str(created["id"])
        _patch_issuer_name(client, document_id, issuer)
        docs[key] = {"document_id": document_id, "issuer_name": issuer}
    return docs


_PROGRESS_LOG_KEY = "doclenz.imp24ProgressLog.v1"
_PROGRESS_OBSERVER_JS = """() => {
    const snapshot = () => {
        const box = document.querySelector('[data-testid="update-restarting"]');
        if (!box) return null;
        const bar = box.querySelector('[data-testid="update-progress-bar"]');
        if (!bar) return null;
        const label = box.querySelector('[data-testid="update-progress-label"]');
        const applied = document.querySelector('[data-testid="update-applied"]');
        const applyBtn = document.querySelector('[data-testid="update-apply"]');
        return {
            stage: box.getAttribute('data-stage'),
            value: Number(bar.value),
            max: Number(bar.max),
            valueAttr: bar.getAttribute('value'),
            maxAttr: bar.getAttribute('max'),
            ariaNow: bar.getAttribute('aria-valuenow'),
            ariaMin: bar.getAttribute('aria-valuemin'),
            ariaMax: bar.getAttribute('aria-valuemax'),
            ariaLabel: bar.getAttribute('aria-label'),
            role: box.getAttribute('role'),
            live: box.getAttribute('aria-live'),
            label: label ? label.textContent.trim() : '',
            applied: !!applied,
            appliedText: applied ? applied.textContent.trim() : '',
            applyDisabled: applyBtn ? applyBtn.disabled : null,
        };
    };
    const key = 'doclenz.imp24ProgressLog.v1';
    const readLog = () => {
        try {
            const parsed = JSON.parse(sessionStorage.getItem(key) || '[]');
            return Array.isArray(parsed) ? parsed : [];
        } catch {
            return [];
        }
    };
    const record = () => {
        const entry = snapshot();
        if (!entry) return;
        const log = readLog();
        const last = log[log.length - 1];
        if (!last || JSON.stringify(last) !== JSON.stringify(entry)) {
            log.push(entry);
            try { sessionStorage.setItem(key, JSON.stringify(log)); } catch {}
        }
        const memory = window.__imp24Progress || (window.__imp24Progress = []);
        const lastMemory = memory[memory.length - 1];
        if (!lastMemory || JSON.stringify(lastMemory) !== JSON.stringify(entry)) {
            memory.push(entry);
        }
    };
    try { sessionStorage.setItem(key, '[]'); } catch {}
    window.__imp24Progress = [];
    new MutationObserver(record).observe(document.body, {
        subtree: true,
        childList: true,
        attributes: true,
        characterData: true,
    });
    window.addEventListener('pagehide', record, { once: true });
    window.addEventListener('beforeunload', record, { once: true });
    record();
}"""


@pytest.mark.skipif(
    not _WINDOWS_READY,
    reason="Ciclo real aislado CA-03 solo disponible en Windows con PowerShell y wscript",
)
def test_imp24_ca03_clean_install_v106_boleta_evals_update_v107() -> None:
    port = _free_port()
    workdir = TESTS_TMP / f"imp24-ca03-{uuid4().hex[:16]}"
    workdir.mkdir(parents=True)
    origin = f"http://127.0.0.1:{port}"
    replacements: dict[str, str] = {}
    root: dict[str, Any] | None = None
    old_pid = 0
    try:
        repo_python = _repo_python()
        root = _prepare_final_install(workdir, port, repo_python)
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
        env_sha_before = _sha256_bytes(env_before)
        sentinel_before = sentinel.read_bytes()
        seed_before = root["seed_doc"].read_bytes()
        preexisting_backup_before = (backups / "doclenz-backup-20260101-01.zip").read_bytes()

        with zipfile.ZipFile(root["update_copy"]) as update_archive:
            update_manifest = json.loads(update_archive.read("manifest.json").decode("utf-8"))
        expected_file_count = len(update_manifest["files"])
        expected_total_bytes = sum(int(item["size"]) for item in update_manifest["files"])

        child_env = _child_env(root["env_values"])
        _migrate_and_seed(root, child_env)

        launch = _launch_vbs(root, workdir, child_env)
        health_before, launch_health_seconds = _wait_health(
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
        assert _main_window_handle(old_pid) == 0
        log_path = app_root / "data" / "logs" / "doclenz.log"
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            if log_path.is_file() and log_path.stat().st_size > 0:
                break
            time.sleep(0.25)
        assert log_path.is_file() and log_path.stat().st_size > 0

        admin = ApiClient.login(origin, ADMIN_USERNAME, _ADMIN_PASSWORD)
        user = ApiClient.login(origin, USER_USERNAME, _USER_PASSWORD)
        assert user.request("GET", "/api/v1/auth/me").status == 200
        users_before = expect(admin.request("GET", "/api/v1/users"), 200).json()
        documents_before = expect(admin.request("GET", "/api/v1/documents"), 200).json()
        assert documents_before["total"] == 1
        assert documents_before["items"][0]["id"] == "doc-imp23b-seed"
        seed_detail_before_uploads = expect(
            admin.request("GET", "/api/v1/documents/doc-imp23b-seed"), 200
        ).json()
        assert seed_detail_before_uploads["receipt"]["receipt_number"] == "B020-00000077"

        events: dict[str, list[str]] = {
            "page_errors": [],
            "console_errors": [],
            "server_errors": [],
        }
        captures: dict[str, Any] = {}
        uploads: dict[str, Any] = {}
        uploaded_ids: list[str] = []
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)
            context, page = _new_page(browser, origin, events)
            try:
                page.goto(origin + "/login", wait_until="domcontentloaded")
                page.wait_for_selector("footer.footer", timeout=30_000)
                login_footer = page.locator('[data-testid="footer-version"]').inner_text().strip()
                assert login_footer == f"DocLenz v{_EXPECTED_VERSION_BEFORE}", login_footer
                captures["login_v105"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-ca03-login-v105.png"
                )
                _login_ui(page, origin)
                page.wait_for_function(
                    """(wanted) => document.querySelector('[data-testid="footer-version"]')
                        ?.textContent?.trim() === wanted""",
                    arg=f"DocLenz v{_EXPECTED_VERSION_BEFORE}",
                    timeout=30_000,
                )
                footer_before = page.locator('[data-testid="footer-version"]').inner_text().strip()
                assert footer_before == f"DocLenz v{_EXPECTED_VERSION_BEFORE}", footer_before

                for key in ("boleta_png", "boleta_jpg"):
                    uploaded = _upload_ui(
                        page, origin, root["fixtures"][key], expect_status=201
                    )
                    body = uploaded["body"]
                    receipt = body.get("receipt")
                    assert receipt is not None, (key, body)
                    assert body.get("profile_id") == "boleta", (key, body.get("profile_id"))
                    assert receipt.get("receipt_type") == "boleta", (key, receipt)
                    assert receipt.get("issuer_ruc") == "20123456786", (key, receipt)
                    assert receipt.get("receipt_number"), (key, receipt)
                    assert float(receipt.get("total_amount") or 0) > 0, (key, receipt)
                    assert body.get("ocr_engine") == "RapidOCR ONNX CPU", (
                        key,
                        body.get("ocr_engine"),
                    )
                    document_id = str(body["id"])
                    uploaded_ids.append(document_id)
                    uploads[key] = {
                        "status": uploaded["status"],
                        "elapsed_seconds": uploaded["elapsed_seconds"],
                        "document_id": document_id,
                        "profile_id": body.get("profile_id"),
                        "receipt_type": receipt.get("receipt_type"),
                        "receipt_number": receipt.get("receipt_number"),
                        "issuer_ruc": receipt.get("issuer_ruc"),
                        "issuer_name": receipt.get("issuer_name"),
                        "total_amount": str(receipt.get("total_amount")),
                        "ocr_engine": body.get("ocr_engine"),
                    }
                    if key == "boleta_png":
                        page.wait_for_selector(
                            "#viewer-panel-image img", state="visible", timeout=30_000
                        )
                        captures["viewer_boleta_png"] = _screenshot(
                            page, f"{EVIDENCE_PREFIX}-ca03-viewer-boleta.png"
                        )
                assert len(uploaded_ids) == 2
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

                evals_started = time.monotonic()
                evals_response = admin.request("POST", "/api/v1/evals/runs", json_body={})
                evals_elapsed = round(time.monotonic() - evals_started, 3)
                assert evals_response.status == 201, (
                    evals_response.status,
                    evals_response.text()[:300],
                )
                evals_body = evals_response.json()
                assert evals_body.get("status") == "completed", evals_body
                evals_listing = expect(admin.request("GET", "/api/v1/evals/runs"), 200).json()
                assert evals_listing["total"] >= 1

                documents_after_uploads = expect(
                    admin.request("GET", "/api/v1/documents"), 200
                ).json()
                assert documents_after_uploads["total"] == 3
                seed_detail_before_update = expect(
                    admin.request("GET", "/api/v1/documents/doc-imp23b-seed"), 200
                ).json()
                assert seed_detail_before_update == seed_detail_before_uploads
                uploaded_details_before = {
                    document_id: expect(
                        admin.request("GET", f"/api/v1/documents/{document_id}"), 200
                    ).json()
                    for document_id in uploaded_ids
                }
                assert all(
                    detail["review_status"] == "confirmed"
                    for detail in uploaded_details_before.values()
                )

                accent_pair = _create_accent_pair(admin)
                documents_after_accents = expect(
                    admin.request("GET", "/api/v1/documents"), 200
                ).json()
                assert documents_after_accents["total"] == 5
                accent_details_before = {
                    key: expect(
                        admin.request(
                            "GET", f"/api/v1/documents/{entry['document_id']}"
                        ),
                        200,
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
                assert expected_worker != _CENTINELA_SCRIPT.encode("utf-8")
                assert "tools/dist/README-INSTALACION.txt" in expected_tools_dist
                installed_worker.write_text(_CENTINELA_SCRIPT, encoding="utf-8")
                worker_marker = app_root / "data" / "installed-worker-used.txt"
                assert not worker_marker.exists()

                # --- Actualizacion real v0.9.9 -> v1.0.0 desde la UI ---
                page.goto(origin + "/settings", wait_until="domcontentloaded")
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                page.locator("#settings-tab-system").click()
                page.locator("#settings-panel-system").wait_for(state="visible", timeout=30_000)
                update_section = page.locator('[data-testid="settings-update-section"]')
                update_section.wait_for(state="visible", timeout=30_000)
                current_version = page.locator('[data-testid="update-current-version"]')
                current_version.wait_for(state="visible", timeout=30_000)
                page.wait_for_function(
                    """(wanted) => document.querySelector('[data-testid="update-current-version"]')
                        ?.textContent?.trim() === wanted""",
                    arg=f"Versi\u00f3n actual: v{_EXPECTED_VERSION_BEFORE}",
                    timeout=30_000,
                )
                assert (
                    current_version.inner_text().strip()
                    == f"Versi\u00f3n actual: v{_EXPECTED_VERSION_BEFORE}"
                )
                page.wait_for_function(
                    """(wanted) => document.querySelector('[data-testid="footer-version"]')
                        ?.textContent?.trim() === wanted""",
                    arg=f"DocLenz v{_EXPECTED_VERSION_BEFORE}",
                    timeout=30_000,
                )
                captures["system_before"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-ca03-system-v105.png"
                )

                page.evaluate(_PROGRESS_OBSERVER_JS)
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
                assert f"{expected_file_count} archivos" in card_text, card_text
                assert "Integridad SHA-256 verificada" in card_text, card_text
                assert apply_button.is_enabled()
                captures["inspect_card"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-ca03-update-inspect-card.png"
                )

                page.add_init_script(
                    "sessionStorage.setItem('doclenz.e2eReloadCount', "
                    "String(Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0') + 1));"
                )
                apply_button.click()
                dialog = page.locator('[data-testid="settings-update-confirm-dialog"]')
                dialog.wait_for(state="visible", timeout=30_000)
                assert dialog.get_attribute("role") == "dialog"
                assert dialog.get_attribute("aria-modal") == "true"
                dialog_text = dialog.inner_text()
                assert "respaldo preventivo" in dialog_text.lower(), dialog_text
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

                # Etapa de polling visible con la barra de progreso real.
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
                            label: box.querySelector('[data-testid="update-progress-label"]').textContent.trim(),
                        };
                    }"""
                )
                assert waiting_metrics["stage"] == "waiting", waiting_metrics
                assert 45 <= waiting_metrics["value"] <= 90, waiting_metrics
                assert waiting_metrics["max"] == 100 and waiting_metrics["ariaMax"] == "100"
                assert waiting_metrics["ariaMin"] == "0"
                assert waiting_metrics["ariaNow"] == str(waiting_metrics["value"])
                assert waiting_metrics["role"] == "status"
                assert waiting_metrics["live"] == "polite"
                assert "Esperando reconexi\u00f3n del servidor" in waiting_metrics["label"]
                captures["progress_waiting"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-ca03-progress-waiting.png"
                )

                death_started = time.monotonic()
                death_deadline = death_started + 15.0
                while time.monotonic() < death_deadline:
                    if not _process_exists(old_pid):
                        break
                    time.sleep(0.15)
                old_process_exit_seconds = round(time.monotonic() - death_started, 3)
                assert not _process_exists(old_pid), "old server PID did not exit"
                assert not _port_open(port) or _netstat_listening_pids(port) != {old_pid}

                health_after, relaunch_seconds = _wait_health(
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
                main_window_handle = _main_window_handle(new_pid)
                assert main_window_handle == 0

                # La recarga automatica real ocurre al confirmar el 100 % y el
                # aviso persiste en sessionStorage para restaurar el banner.
                page.wait_for_function(
                    "() => Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0') >= 1",
                    timeout=90_000,
                )
                reload_count = {
                    "count": int(
                        page.evaluate(
                            "() => Number(sessionStorage.getItem('doclenz.e2eReloadCount') || '0')"
                        )
                    )
                }
                assert reload_count["count"] >= 1, "el navegador no se recargo automaticamente"
                auto_reload_observed = True
                page.wait_for_load_state("domcontentloaded", timeout=60_000)
                page.wait_for_selector(".app-shell .topbar", timeout=30_000)
                assert page.url == origin + "/settings", page.url
                page.locator("#settings-tab-system").click()
                page.locator("#settings-panel-system").wait_for(state="visible", timeout=30_000)
                applied_banner = page.locator('[data-testid="update-applied"]')
                applied_banner.wait_for(state="visible", timeout=60_000)
                assert applied_banner.inner_text().strip() == (
                    f"Actualizaci\u00f3n aplicada. Nueva versi\u00f3n: v{_EXPECTED_VERSION_AFTER}."
                )
                assert page.locator('[data-testid="update-apply"]').is_disabled() is True
                assert page.locator('[data-testid="update-progress-bar"]').count() == 0
                assert page.evaluate(
                    "() => sessionStorage.getItem('doclenz.updateAppliedNotice.v1')"
                ) is None

                progress_log = page.evaluate(
                    "(key) => JSON.parse(sessionStorage.getItem(key) || '[]')",
                    _PROGRESS_LOG_KEY,
                )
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
                assert "Validando paquete y creando respaldo preventivo" in validating[0]["label"]
                assert applying and applying[0]["value"] == 40, applying
                assert "reiniciando DocLenz" in applying[0]["label"]
                waiting_values = [entry["value"] for entry in waiting]
                assert waiting, progress_log
                assert min(waiting_values) >= 45 and max(waiting_values) <= 90, waiting_values
                assert waiting_values == sorted(waiting_values), waiting_values
                assert any(
                    "Esperando reconexi\u00f3n del servidor" in entry["label"]
                    and f"({entry['value']} %)" in entry["label"]
                    for entry in waiting
                ), waiting
                assert completed and completed[-1]["value"] == 100, completed
                assert completed[-1]["label"] == "Actualizaci\u00f3n completada (100 %)."
                assert completed[-1]["applied"] is True
                assert completed[-1]["applyDisabled"] is True
                idx15 = progress_log.index(validating[0])
                idx40 = progress_log.index(applying[0])
                idx_wait = progress_log.index(waiting[0])
                idx100 = progress_log.index(completed[-1])
                assert idx15 < idx40 < idx_wait < idx100, (idx15, idx40, idx_wait, idx100)
                completed_metrics = completed[-1]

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
                    arg=f"Versi\u00f3n actual: v{_EXPECTED_VERSION_AFTER}",
                    timeout=30_000,
                )
                system_version_after = current_version.inner_text().strip()
                assert system_version_after == f"Versi\u00f3n actual: v{_EXPECTED_VERSION_AFTER}"
                captures["update_completed"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-ca03-update-completed.png"
                )

                # Comprobacion 360 px / Oscuro / EN del aviso restaurado tras la recarga.
                page.set_viewport_size({"width": 360, "height": 800})
                theme_switch = page.locator("button.theme-switch")
                if theme_switch.get_attribute("aria-checked") != "true":
                    theme_switch.click()
                page.wait_for_function(
                    "() => document.documentElement.getAttribute('data-theme') === 'dark'"
                )
                page.get_by_role("button", name="English", exact=True).click()
                page.wait_for_function("() => document.documentElement.lang === 'en'")
                page.wait_for_function(
                    """(wanted) => document.querySelector('[data-testid="update-applied"]')
                        ?.textContent?.trim() === wanted""",
                    arg=f"Update applied. New version: v{_EXPECTED_VERSION_AFTER}.",
                    timeout=30_000,
                )
                completed_360 = page.evaluate(
                    """() => {
                        const applied = document.querySelector('[data-testid="update-applied"]');
                        const applyBtn = document.querySelector('[data-testid="update-apply"]');
                        const footer = document.querySelector('[data-testid="footer-version"]');
                        return {
                            banner: applied ? applied.textContent.trim() : '',
                            applyDisabled: applyBtn ? applyBtn.disabled : false,
                            footer: footer ? footer.textContent.trim() : '',
                            progressBarPresent: !!document.querySelector('[data-testid="update-progress-bar"]'),
                            overflow: Math.max(
                                document.documentElement.scrollWidth - document.documentElement.clientWidth,
                                document.body.scrollWidth - document.body.clientWidth,
                            ),
                        };
                    }"""
                )
                assert completed_360["banner"] == (
                    f"Update applied. New version: v{_EXPECTED_VERSION_AFTER}."
                )
                assert completed_360["applyDisabled"] is True
                assert completed_360["footer"] == f"DocLenz v{_EXPECTED_VERSION_AFTER}"
                assert completed_360["progressBarPresent"] is False
                assert completed_360["overflow"] <= 0, completed_360
                assert events["page_errors"] == [], events["page_errors"]
                assert events["server_errors"] == [], events["server_errors"]
                captures["update_completed_360_en_dark"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-ca03-update-completed-360x800-dark-en.png"
                )

                # --- Verificaciones de disco / datos / reinicio ---
                assert not worker_marker.exists(), "installed worker centinela was executed"
                assert installed_worker.read_bytes() == expected_worker
                for relative, content in expected_tools_dist.items():
                    target = app_root / Path(*relative.split("/"))
                    assert target.is_file(), relative
                    assert target.read_bytes() == content, relative
                for excluded_name in _EXCLUDED_DIST_BASENAMES:
                    assert not (app_root / "tools" / "dist" / excluded_name).exists()
                assert (app_root / "VERSION").read_text(encoding="utf-8") == "1.0.0\n"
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
                    == documents_after_accents
                )
                assert (
                    expect(
                        admin.request("GET", "/api/v1/documents/doc-imp23b-seed"), 200
                    ).json()
                    == seed_detail_before_update
                )
                for document_id, detail in uploaded_details_before.items():
                    assert (
                        expect(
                            admin.request("GET", f"/api/v1/documents/{document_id}"), 200
                        ).json()
                        == detail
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

                # Busqueda exacta con/sin tilde sobre el servicio reiniciado.
                exact_accented = expect(
                    admin.request(
                        "POST",
                        "/api/v1/search?exact=true",
                        json_body={"query": "BOTICA PR\u00d3CERES FARMA", "mode": "hybrid"},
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
                        json_body={"query": "BOTICA PROCERES FARMA", "mode": "hybrid"},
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

                # IMP24B: busqueda por campo/exacta y titulo coherente tras 0.9.9.
                field_exact = expect(
                    admin.request(
                        "POST",
                        "/api/v1/search?exact=true&field=issuer_name",
                        json_body={"query": "BOTICA PR\u00d3CERES FARMA", "mode": "hybrid"},
                    ),
                    200,
                ).json()
                assert field_exact["total"] == 1, field_exact
                assert [
                    item["document_id"] for item in field_exact["items"]
                ] == [accent_pair["accented"]["document_id"]], field_exact
                assert "BOTICA PR\u00d3CERES FARMA" in field_exact["items"][0]["title"]
                field_normalized = expect(
                    admin.request(
                        "POST",
                        "/api/v1/search?field=issuer_name",
                        json_body={"query": "BOTICA PROCERES FARMA", "mode": "hybrid"},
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
                        json_body={"query": "BOTICA PR\u00d3CERES FARMA", "mode": "hybrid"},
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
                assert len(documents_rows) == 5, documents_rows
                assert ("doc-imp23b-seed",) in documents_rows
                assert len(receipts_rows) == 5, receipts_rows
                assert ("receipt-imp23b-seed",) in receipts_rows

                log_deadline = time.monotonic() + 10.0
                while time.monotonic() < log_deadline:
                    if log_path.is_file() and log_path.stat().st_size > 0:
                        break
                    time.sleep(0.25)
                assert log_path.is_file() and log_path.stat().st_size > 0
                log_text = log_path.read_text(encoding="utf-8", errors="replace")
                assert "Uvicorn running" in log_text or "Application startup complete" in log_text

                desktop_written = _read_shortcut(root["desktop_dir"] / "DocLenz.lnk")
                assert desktop_written["target"].lower().endswith("wscript.exe")
                assert "Iniciar-DocLenz.vbs" in desktop_written["arguments"]
                start_written = _read_shortcut(
                    root["programs_dir"] / "DocLenz" / "DocLenz.lnk"
                )
                assert start_written["target"].lower().endswith("wscript.exe")
                assert "Iniciar-DocLenz.vbs" in start_written["arguments"]
                stop_written = _read_shortcut(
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
                    arg=f"Current version: v{_EXPECTED_VERSION_AFTER}",
                    timeout=30_000,
                )
                captures["footer_v106"] = _screenshot(
                    page, f"{EVIDENCE_PREFIX}-ca03-footer-v106.png"
                )

                # IMP24B: busqueda por campo/exacta y resaltado de frase completa
                # sobre la UI real del servicio reiniciado v0.9.9.
                page.set_viewport_size({"width": 1440, "height": 900})
                page.goto(origin + "/search", wait_until="domcontentloaded")
                page.wait_for_selector(".search-form", timeout=30_000)
                assert page.locator("#search-field").is_visible()
                assert page.locator("#search-exact").is_visible()
                assert page.locator("#search-phrase").count() == 0
                assert page.locator("#search-mode").count() == 0
                assert "Frase exacta" not in page.locator("body").inner_text()
                assert "Modo" not in page.locator(".search-form").inner_text()
                option_pairs = page.locator("#search-field option").evaluate_all(
                    "(options) => options.map((option) => [option.value, option.textContent.trim()])"
                )
                assert [pair[0] for pair in option_pairs] == [
                    "all",
                    "issuer_name",
                    "issuer_ruc",
                    "customer_name",
                    "customer_doc_number",
                    "receipt_number",
                    "items",
                ], option_pairs
                assert len(option_pairs) == 7
                page.select_option("#search-field", "issuer_name")
                page.fill("#search-query", "BOTICA PR\u00d3CERES FARMA")
                page.check("#search-exact")
                with page.expect_response(
                    lambda response: "/api/v1/search" in response.url
                    and response.request.method == "POST"
                    and "exact=true" in response.url
                    and "field=issuer_name" in response.url,
                    timeout=90_000,
                ) as field_ui_info:
                    page.locator(".search-form button[type=submit]").click()
                field_ui_response = field_ui_info.value
                assert field_ui_response.status == 200, field_ui_response.text()[:400]
                field_ui_body = field_ui_response.json()
                assert field_ui_body["total"] == 1, field_ui_body
                assert [
                    item["document_id"] for item in field_ui_body["items"]
                ] == [accent_pair["accented"]["document_id"]], field_ui_body
                page.wait_for_function(
                    "(count) => document.querySelectorAll('.result-list .result-card').length === count",
                    arg=1,
                    timeout=60_000,
                )
                field_marks = [
                    text.casefold()
                    for text in page.locator(
                        '[data-testid="search-result-list"] mark'
                    ).all_inner_texts()
                ]
                assert field_marks, "no marks rendered after update"
                assert all(
                    mark == "botica pr\u00f3ceres farma" for mark in field_marks
                ), field_marks
                assert not any(mark in {"botica", "farma"} for mark in field_marks)
                field_card_text = page.locator(
                    '[data-testid="search-result-list"]'
                ).inner_text()
                assert "BOTICA PR\u00d3CERES FARMA" in field_card_text
                assert "BOTICA PROCERES FARMA" not in field_card_text
                assert events["page_errors"] == [], events["page_errors"]
                assert events["server_errors"] == [], events["server_errors"]
            finally:
                context.close()
                browser.close()

        stop = _stop_via_bat(root, workdir, child_env)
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
            "instalacion": "aislada-equivalente-v0.9.9-desde-payload-embebido-instalador-final",
            "installer_zip": {
                "name": _FINAL_INSTALLER_NAME,
                "bytes": _FINAL_INSTALLER_BYTES,
                "sha256": _FINAL_INSTALLER_SHA256,
                "embedded_payload": {
                    "name": _EMBEDDED_PAYLOAD_NAME,
                    "bytes": _EMBEDDED_PAYLOAD_BYTES,
                    "sha256": _EMBEDDED_PAYLOAD_SHA256,
                    "manifest_version": "1.0.0",
                    "entries": 118,
                    "files": 117,
                    "identical_to_update": True,
                },
            },
            "update_zip": {
                "name": _FINAL_UPDATE_NAME,
                "bytes": _FINAL_UPDATE_BYTES,
                "sha256": _FINAL_UPDATE_SHA256,
                "manifest_version": "1.0.0",
                "entries": 118,
                "files": 117,
            },
            "models": {
                "ocr_preseeded_hashes": _OCR_SHA256,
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
            "baseline": {
                "users": len(users_before),
                "documents_seed": 1,
                "seed_receipt_number": seed_detail_before_uploads["receipt"]["receipt_number"],
                "env_sha256": env_sha_before,
                "env_preserved_exact": True,
            },
            "browser_before_update": {
                "login_footer": login_footer,
                "authenticated_footer": footer_before,
                "uploads": uploads,
                "confirm_batch": confirm_body,
                "accent_pair": accent_pair,
            },
            "evals": {
                "status": evals_response.status,
                "elapsed_seconds": evals_elapsed,
                "run_status": evals_body.get("status"),
                "run_id": evals_body.get("id"),
                "listing_total": evals_listing["total"],
            },
            "update_apply": {
                "status": applied_response.status,
                "body": apply_body,
                "request_seconds": apply_seconds,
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
                "waiting_metrics": waiting_metrics,
                "completed_metrics": completed_metrics,
                "auto_reload_observed": auto_reload_observed,
                "reload_count": reload_count["count"],
                "banner_restored_after_reload": True,
                "completed_360_en_dark": completed_360,
                "observed_log": progress_log,
                "stages": ["validating:15", "applying:40", "waiting:45-90", "completed:100"],
                "button_disabled_after_success": True,
            },
            "system_and_footer": {
                "system_before": f"Versi\u00f3n actual: v{_EXPECTED_VERSION_BEFORE}",
                "footer_after_no_reload": footer_after_no_reload,
                "system_after_no_reload": system_version_after,
                "footer_after_reload": footer_after,
            },
            "exact_search_after_update": {
                "accented_total": exact_accented["total"],
                "accented_document_id": accent_pair["accented"]["document_id"],
                "plain_total": exact_plain["total"],
                "plain_document_id": accent_pair["plain"]["document_id"],
                "non_exact_ids_contains_pair": True,
                "field_issuer_name_exact_total": field_exact["total"],
                "field_issuer_name_normalized_total": field_normalized["total"],
                "field_items_isolated_total": field_items_isolated["total"],
                "ui_field_exact_after_update_total": field_ui_body["total"],
                "ui_field_select_options": len(option_pairs),
                "ui_full_phrase_marks_only": True,
            },
            "payload_worker": {
                "installed_worker_replaced_by_payload": True,
                "installed_worker_sentinel_absent": not worker_marker.exists(),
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
            "footer_after_update": footer_after,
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
            f"{EVIDENCE_PREFIX}-ca03-clean-install-update.json", details, replacements
        )
    finally:
        if root is not None:
            launch_env = _child_env(root["env_values"])
            try:
                _stop_via_bat(root, workdir, launch_env)
            except Exception:
                pass
        _cleanup_workdir(workdir, port)
