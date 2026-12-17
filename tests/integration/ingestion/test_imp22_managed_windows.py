"""IMP22-T01 (CA-03): actualización gestionada REAL en Windows con uvicorn real."""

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
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
import jwt
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]
TESTS_TMP = PROJECT_ROOT / "tests" / ".tmp"
_SYNTHETIC_SECRET = "synthetic-imp22-managed-secret-" + "x" * 40
_DOCUMENT_PDF = b"%PDF-1.4\n% synthetic imp22 document\n%%EOF\n"
_SENTINEL_BYTES = b"centinela-sintetico-imp22\n"
_WINDOWS_READY = os.name == "nt" and shutil.which("powershell.exe") is not None

_SEED_SCRIPT = """
import os
from decimal import Decimal
from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import Document, Receipt, SystemSettings, User

engine = make_engine(os.environ["DOCLENZ_DB_URL"])
sessions = make_session_factory(engine)
storage = os.environ["DOCLENZ_STORAGE_PATH"]
with sessions.begin() as session:
    session.add(
        SystemSettings(
            id="default",
            storage_path=storage,
            quota_bytes=2048 * 1024 * 1024,
            llm_enabled=False,
            llm_provider="disabled",
            semantic_enabled=True,
        )
    )
    session.add(
        User(
            id="user-imp22-admin",
            username="admin.imp22",
            email="admin.imp22@doclenz.test",
            display_name="Admin Imp22",
            password_hash="synthetic-not-used-by-bearer",
            role="admin",
            is_active=True,
            session_version=0,
            preferred_language="es",
            preferred_theme="light",
        )
    )
    session.add(
        User(
            id="user-imp22-user",
            username="user.imp22",
            email="user.imp22@doclenz.test",
            display_name="User Imp22",
            password_hash="synthetic-not-used-by-bearer",
            role="user",
            is_active=True,
            session_version=0,
            preferred_language="es",
            preferred_theme="light",
        )
    )
    session.add(
        Document(
            id="doc-imp22-1",
            profile_id="factura",
            uploaded_by="user-imp22-admin",
            title="Comprobante sintetico IMP22",
            original_filename="doc-imp22.pdf",
            mime_type="application/pdf",
            detected_format="pdf",
            size_bytes=len(open(os.path.join(storage, "doc-imp22.pdf"), "rb").read()),
            sha256=os.environ["IMP22_DOC_SHA256"],
            storage_rel_path="doc-imp22.pdf",
            ocr_status="ready",
            review_status="confirmed",
            page_count=1,
        )
    )
    session.flush()
    session.add(
        Receipt(
            id="receipt-imp22-1",
            document_id="doc-imp22-1",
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


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def _powershell_listening_pids(port: int) -> set[int]:
    command = (
        f"@(Get-NetTCPConnection -LocalPort {port} -State Listen "
        "-ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess) -join ','"
    )
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return set()
    if result.returncode != 0:
        return set()
    pids: set[int] = set()
    for part in result.stdout.strip().split(","):
        value = part.strip()
        if value.isdigit() and int(value) > 0:
            pids.add(int(value))
    return pids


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


def _listening_pids(port: int) -> set[int]:
    return _powershell_listening_pids(port) | _netstat_listening_pids(port)


def _related_process_pids(workdir: Path, port: int) -> set[int]:
    script = (
        "$needle = $env:IMP22_WORKDIR; "
        "$portNeedle = '127.0.0.1:' + $env:IMP22_PORT; "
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
            env={**os.environ, "IMP22_WORKDIR": str(workdir), "IMP22_PORT": str(port)},
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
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


def _create_legacy_shortcut(link_path: Path, target_path: Path, workdir: Path) -> None:
    script = (
        "$shell = New-Object -ComObject WScript.Shell; "
        "$shortcut = $shell.CreateShortcut($env:IMP22_LINK); "
        "$shortcut.TargetPath = $env:IMP22_TARGET; "
        "$shortcut.WorkingDirectory = $env:IMP22_WORKDIR; "
        "$shortcut.WindowStyle = 1; "
        "$shortcut.Save()"
    )
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", script],
        env={
            **os.environ,
            "IMP22_LINK": str(link_path),
            "IMP22_TARGET": str(target_path),
            "IMP22_WORKDIR": str(workdir),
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
        "$shortcut = $shell.CreateShortcut($env:IMP22_LINK); "
        "$payload = @{ target = [string]$shortcut.TargetPath; "
        "arguments = [string]$shortcut.Arguments; "
        "working = [string]$shortcut.WorkingDirectory }; "
        "$payload | ConvertTo-Json -Compress"
    )
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command", script],
        env={**os.environ, "IMP22_LINK": str(link_path)},
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip())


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


def _get_health(base_url: str) -> dict[str, Any] | None:
    try:
        response = httpx.get(f"{base_url}/api/v1/health", timeout=2.0)
    except httpx.HTTPError:
        return None
    if response.status_code != 200:
        return None
    try:
        payload = response.json()
    except ValueError:
        return None
    return payload if isinstance(payload, dict) else None


def _wait_health(
    base_url: str,
    expected_version: str,
    timeout: float,
    process: subprocess.Popen[bytes] | None = None,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    last_payload: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        if process is not None and process.poll() is not None:
            raise AssertionError(
                f"El servidor uvicorn termino antes de tiempo con codigo {process.returncode}."
            )
        payload = _get_health(base_url)
        if payload is not None:
            last_payload = payload
            if payload.get("version") == expected_version:
                return payload
        time.sleep(0.25)
    raise AssertionError(
        f"health no devolvio version {expected_version} a tiempo; ultimo={last_payload!r}"
    )


def _clean_child_env(extra: dict[str, str]) -> dict[str, str]:
    env = os.environ.copy()
    for key in list(env):
        upper = key.upper()
        if upper.startswith(("PYTEST", "DOCLENZ_")):
            env.pop(key, None)
        if upper in {"LLM_ENABLED", "LLM_PROVIDER"}:
            env.pop(key, None)
    env.update(extra)
    env["PYTHONUNBUFFERED"] = "1"
    return env


def _repo_python() -> Path:
    for candidate in (
        PROJECT_ROOT / "backend" / ".venv" / "Scripts" / "python.exe",
        Path(sys.executable),
    ):
        if candidate.is_file():
            return candidate
    raise AssertionError("No se encontro un interprete Python del repositorio.")


def _make_isolated_root(workdir: Path, port: int, repo_python: Path) -> dict[str, Any]:
    app_root = workdir / "app"
    app_root.mkdir(parents=True)
    (app_root / "VERSION").write_text("1.0.2\n", encoding="utf-8")

    def _ignore(_directory: str, names: list[str]) -> set[str]:
        blocked = {
            "__pycache__",
            ".pytest_cache",
            ".mypy_cache",
            ".ruff_cache",
            ".venv",
            "tests",
            "temporary",
            "data",
        }
        return {name for name in names if name in blocked or name.endswith(".pyc")}

    shutil.copytree(PROJECT_ROOT / "backend", app_root / "backend", ignore=_ignore)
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
    assert iso_site.is_dir()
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
    ):
        shutil.copy2(PROJECT_ROOT / "tools" / "dist" / name, dist_dir / name)
    (app_root / "Iniciar-DocLenz.bat").write_bytes(
        b'@echo off\r\ncall "%~dp0tools\\dist\\Iniciar-DocLenz.bat" %*\r\n'
    )
    frontend_dist = app_root / "frontend" / "dist"
    frontend_dist.mkdir(parents=True)
    (frontend_dist / "index.html").write_text(
        "<!doctype html><html><body><div id='root'>IMP22 synthetic</div></body></html>\n",
        encoding="utf-8",
    )

    data_dir = app_root / "data"
    storage = data_dir / "documents"
    storage.mkdir(parents=True)
    repo_ocr_dir = PROJECT_ROOT / "data" / "models" / "ocr"
    repo_ocr_files = [
        repo_ocr_dir / "PP-OCRv6_rec_small.onnx",
        repo_ocr_dir / "ppocrv6_dict.txt",
    ]
    if all(path.is_file() for path in repo_ocr_files):
        isolated_ocr_dir = data_dir / "models" / "ocr"
        isolated_ocr_dir.mkdir(parents=True)
        for source_file in repo_ocr_files:
            shutil.copy2(source_file, isolated_ocr_dir / source_file.name)
    (app_root / ".backups").mkdir()
    sentinel = data_dir / "centinela-imp22.txt"
    sentinel.write_bytes(_SENTINEL_BYTES)
    (storage / "doc-imp22.pdf").write_bytes(_DOCUMENT_PDF)

    forward_root = app_root.as_posix()
    storage_forward = forward_root + "/data" + "/documents"
    env_lines = [
        f"DOCLENZ_DB_URL=sqlite+pysqlite:///{forward_root}/data/doclenz.db",
        f"DOCLENZ_STORAGE_PATH={storage_forward}",
        f"DOCLENZ_AUTH_SECRET={_SYNTHETIC_SECRET}",
        f"DOCLENZ_APP_ROOT={forward_root}",
        "DOCLENZ_MANAGED_RESTART=1",
        f"DOCLENZ_PORT={port}",
        f"DOCLENZ_CORS_ALLOWED_ORIGINS=http://127.0.0.1:{port},http://localhost:{port}",
        "LLM_ENABLED=false",
    ]
    env_file = app_root / ".env"
    env_file.write_text("\n".join(env_lines) + "\n", encoding="utf-8")
    desktop_dir = workdir / "Desktop"
    programs_dir = workdir / "Programs"
    desktop_dir.mkdir()
    programs_dir.mkdir()
    return {
        "app_root": app_root,
        "iso_python": iso_python,
        "storage": storage,
        "sentinel": sentinel,
        "env_file": env_file,
        "desktop_dir": desktop_dir,
        "programs_dir": programs_dir,
        "env_values": {
            "DOCLENZ_DB_URL": f"sqlite+pysqlite:///{forward_root}/data/doclenz.db",
            "DOCLENZ_STORAGE_PATH": storage_forward,
            "DOCLENZ_AUTH_SECRET": _SYNTHETIC_SECRET,
            "DOCLENZ_APP_ROOT": forward_root,
            "DOCLENZ_MANAGED_RESTART": "1",
            "DOCLENZ_PORT": str(port),
            "DOCLENZ_CORS_ALLOWED_ORIGINS": (
                f"http://127.0.0.1:{port},http://localhost:{port}"
            ),
            "LLM_ENABLED": "false",
            "HF_HUB_OFFLINE": "1",
            "DOCLENZ_DESKTOP_DIR": str(desktop_dir),
            "DOCLENZ_PROGRAMS_DIR": str(programs_dir),
        },
    }


def _migrate_and_seed(root: dict[str, Any], child_env: dict[str, str]) -> None:
    app_root: Path = root["app_root"]
    iso_python: Path = root["iso_python"]
    backend_dir = app_root / "backend"
    migrated = subprocess.run(
        [str(iso_python), "-m", "alembic", "upgrade", "head"],
        cwd=backend_dir,
        env=child_env,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert migrated.returncode == 0, migrated.stderr
    seed_env = {**child_env, "IMP22_DOC_SHA256": hashlib.sha256(_DOCUMENT_PDF).hexdigest()}
    seeded = subprocess.run(
        [str(iso_python), "-c", _SEED_SCRIPT],
        cwd=backend_dir,
        env=seed_env,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert seeded.returncode == 0, seeded.stderr


def _build_update_zip(workdir: Path, repo_python: Path) -> Path:
    releases = workdir / "releases"
    built = subprocess.run(
        [
            str(repo_python),
            str(PROJECT_ROOT / "tools" / "scripts" / "build-release.py"),
            "--version",
            "1.0.3",
            "--skip-build",
            "--output-dir",
            str(releases),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=180,
    )
    assert built.returncode == 0, built.stderr
    update_zip = releases / "doclenz-update-v1.0.3.zip"
    assert update_zip.is_file()
    return update_zip


def _rmtree_retry(path: Path) -> None:
    for _ in range(40):
        if not path.exists():
            return
        shutil.rmtree(path, ignore_errors=True)
        if not path.exists():
            return
        time.sleep(0.25)


@pytest.mark.skipif(
    not _WINDOWS_READY,
    reason="Prueba real de reinicio gestionado solo disponible en Windows con PowerShell",
)
def test_imp22_real_windows_managed_update_restarts_and_bumps_version() -> None:
    repo_ocr_dir = PROJECT_ROOT / "data" / "models" / "ocr"
    if not all(
        (repo_ocr_dir / name).is_file()
        for name in ("PP-OCRv6_rec_small.onnx", "ppocrv6_dict.txt")
    ):
        pytest.skip("Modelos OCR locales del repo no disponibles para pre-sembrar el root aislado")
    repo_python = _repo_python()
    port = _free_port()
    workdir = TESTS_TMP / f"imp22-managed-{uuid4().hex[:16]}"
    workdir.mkdir(parents=True)
    old_process: subprocess.Popen[bytes] | None = None
    log_handle: Any = None
    try:
        root = _make_isolated_root(workdir, port, repo_python)
        app_root: Path = root["app_root"]
        iso_python: Path = root["iso_python"]
        storage: Path = root["storage"]
        sentinel: Path = root["sentinel"]
        env_file: Path = root["env_file"]
        desktop_dir: Path = root["desktop_dir"]
        programs_dir: Path = root["programs_dir"]
        child_env = _clean_child_env(root["env_values"])
        _migrate_and_seed(root, child_env)
        db_path = app_root / "data" / "doclenz.db"
        assert db_path.is_file()
        env_text_before = env_file.read_text(encoding="utf-8")
        sentinel_before = sentinel.read_bytes()
        document_before = (storage / "doc-imp22.pdf").read_bytes()
        legacy_shortcut = desktop_dir / "DocLenz.lnk"
        _create_legacy_shortcut(legacy_shortcut, app_root / "Iniciar-DocLenz.bat", app_root)
        update_zip = _build_update_zip(workdir, repo_python)
        with zipfile.ZipFile(update_zip) as archive:
            update_names = set(archive.namelist())
        assert "tools/dist/Iniciar-DocLenz.vbs" in update_names
        assert "tools/dist/Detener-DocLenz.bat" in update_names

        base_url = f"http://127.0.0.1:{port}"
        log_path = workdir / "uvicorn-old.log"
        log_handle = log_path.open("wb")
        old_process = subprocess.Popen(
            [
                str(iso_python),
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
        health_before = _wait_health(base_url, "1.0.2", 45.0, old_process)
        assert health_before == {
            "status": "ok",
            "db_backend": "sqlite",
            "llm_enabled": False,
            "version": "1.0.2",
        }

        now = datetime.now(UTC)
        token = jwt.encode(
            {
                "sub": "user-imp22-admin",
                "jti": str(uuid4()),
                "iat": now,
                "exp": now + timedelta(minutes=10),
                "iss": "doclenz.local",
                "aud": "doclenz.api",
                "sv": 0,
            },
            _SYNTHETIC_SECRET,
            algorithm="HS256",
        )
        headers = {"Authorization": f"Bearer {token}"}
        started_at = time.monotonic()
        response = httpx.post(
            f"{base_url}/api/v1/settings/update/apply",
            headers=headers,
            files={
                "file": (
                    "doclenz-update-v1.0.3.zip",
                    update_zip.read_bytes(),
                    "application/zip",
                )
            },
            data={"confirm": "true"},
            timeout=60.0,
        )
        apply_elapsed = time.monotonic() - started_at
        assert response.status_code == 200, response.text
        assert response.json() == {
            "status": "restarting",
            "previous_version": "1.0.2",
            "target_version": "1.0.3",
            "backup_created": True,
            "restart_required": True,
        }

        death_started = time.monotonic()
        try:
            old_exit_code = old_process.wait(timeout=10.0)
        except subprocess.TimeoutExpired:
            raise AssertionError("El uvicorn antiguo no se detuvo en 10 s.") from None
        old_death_elapsed = time.monotonic() - death_started
        assert old_exit_code is not None

        restart_started = time.monotonic()
        health_after = _wait_health(base_url, "1.0.3", 90.0)
        restart_elapsed = time.monotonic() - restart_started
        assert health_after == {
            "status": "ok",
            "db_backend": "sqlite",
            "llm_enabled": False,
            "version": "1.0.3",
        }
        new_pids = _listening_pids(port)
        assert new_pids and old_pid not in new_pids, (old_pid, new_pids)
        new_pid = min(new_pids)
        assert _main_window_handle(new_pid) == 0

        env_text_after = env_file.read_text(encoding="utf-8")
        cache_forward = (app_root / "data" / "models" / "embeddings").as_posix()
        expected_cache_line = f"FASTEMBED_CACHE_PATH={cache_forward}"
        assert env_text_after.startswith(env_text_before)
        assert env_text_after.count("FASTEMBED_CACHE_PATH=") == 1
        assert expected_cache_line in env_text_after.splitlines()
        assert sentinel.read_bytes() == sentinel_before
        assert (storage / "doc-imp22.pdf").read_bytes() == document_before
        assert (app_root / "VERSION").read_text(encoding="utf-8").strip() == "1.0.3"
        log_path = app_root / "data" / "logs" / "doclenz.log"
        log_deadline = time.monotonic() + 10.0
        while time.monotonic() < log_deadline:
            if log_path.is_file() and log_path.stat().st_size > 0:
                break
            time.sleep(0.25)
        assert log_path.is_file() and log_path.stat().st_size > 0

        desktop_written = _read_shortcut(desktop_dir / "DocLenz.lnk")
        assert desktop_written["target"].lower().endswith("wscript.exe")
        assert "Iniciar-DocLenz.vbs" in desktop_written["arguments"]
        start_group = programs_dir / "DocLenz"
        start_written = _read_shortcut(start_group / "DocLenz.lnk")
        assert start_written["target"].lower().endswith("wscript.exe")
        assert "Iniciar-DocLenz.vbs" in start_written["arguments"]
        stop_written = _read_shortcut(start_group / "Detener DocLenz.lnk")
        assert stop_written["target"].lower().endswith("detener-doclenz.bat")
        assert "Detener-DocLenz.bat" in stop_written["target"]
        assert not (app_root / ".update-staging").exists() or list(
            (app_root / ".update-staging").iterdir()
        ) == []
        assert list(app_root.rglob("update-error.log")) == []
        assert json.loads((app_root / ".update-status.json").read_text(encoding="utf-8")) == {
            "status": "applied"
        }
        backups = sorted((storage / ".backups").glob("doclenz-backup-*.zip"))
        assert len(backups) >= 1

        connection = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
        try:
            users = connection.execute(
                "SELECT id, username, role FROM users ORDER BY username"
            ).fetchall()
            documents = connection.execute(
                "SELECT id, title, uploaded_by FROM documents ORDER BY id"
            ).fetchall()
            receipts = connection.execute(
                "SELECT id, document_id, receipt_number FROM receipts ORDER BY id"
            ).fetchall()
        finally:
            connection.close()
        assert users == [
            ("user-imp22-admin", "admin.imp22", "admin"),
            ("user-imp22-user", "user.imp22", "user"),
        ]
        assert documents == [("doc-imp22-1", "Comprobante sintetico IMP22", "user-imp22-admin")]
        assert receipts == [("receipt-imp22-1", "doc-imp22-1", "F001-00000123")]

        status_response = httpx.get(
            f"{base_url}/api/v1/settings/update/status", headers=headers, timeout=5.0
        )
        assert status_response.status_code == 200
        assert status_response.json() == {
            "current_version": "1.0.3",
            "update_supported": True,
            "last_update_status": "applied",
        }
        print(
            "IMP22_MANAGED_WINDOWS "
            + json.dumps(
                {
                    "workdir": workdir.relative_to(PROJECT_ROOT).as_posix(),
                    "port": port,
                    "old_pid": old_pid,
                    "old_exit_code": old_exit_code,
                    "new_pid": new_pid,
                    "version_before": health_before["version"],
                    "version_after": health_after["version"],
                    "apply_request_seconds": round(apply_elapsed, 3),
                    "old_process_exit_seconds": round(old_death_elapsed, 3),
                    "relaunch_health_seconds": round(restart_elapsed, 3),
                    "env_preserved_with_fastembed_key": True,
                    "sentinel_preserved": True,
                    "document_preserved": True,
                    "users_preserved": True,
                    "receipts_preserved": True,
                    "staging_clean": True,
                    "update_error_log_absent": True,
                    "silent_relaunch_main_window_zero": True,
                    "log_created": True,
                    "shortcuts_migrated": True,
                    "preventive_backups": len(backups),
                },
                sort_keys=True,
            )
        )
    finally:
        if old_process is not None and old_process.poll() is None:
            _kill_tree(old_process.pid)
            try:
                old_process.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                pass
        if port:
            deadline = time.monotonic() + 12.0
            while time.monotonic() < deadline:
                pids = _listening_pids(port) | _related_process_pids(workdir, port)
                if not pids and not _port_open(port):
                    break
                for pid in pids:
                    _kill_tree(pid)
                time.sleep(0.25)
        if log_handle is not None:
            log_handle.close()
        _rmtree_retry(workdir)
        try:
            TESTS_TMP.rmdir()
        except OSError:
            pass
        assert not workdir.exists(), "El workdir aislado IMP22 no se elimino"
        assert _listening_pids(port) == set(), "Quedaron procesos escuchando el puerto"
        assert not _port_open(port), "El puerto efimero siguio ocupado"
