"""IMP23-T01 (CA-01/CA-03): lanzador silencioso, log y Detener-DocLenz reales."""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]
TESTS_TMP = PROJECT_ROOT / "tests" / ".tmp"
_WINDOWS_READY = (
    os.name == "nt"
    and shutil.which("powershell.exe") is not None
    and shutil.which("wscript.exe") is not None
)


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


def _wait_health(base_url: str, timeout: float) -> dict[str, Any] | None:
    deadline = time.monotonic() + timeout
    last: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        try:
            response = httpx.get(f"{base_url}/api/v1/health", timeout=2.0)
            if response.status_code == 200:
                payload = response.json()
                if isinstance(payload, dict):
                    last = payload
                    return last
        except (httpx.HTTPError, ValueError):
            pass
        time.sleep(0.25)
    return last


def _repo_python() -> Path:
    for candidate in (
        PROJECT_ROOT / "backend" / ".venv" / "Scripts" / "python.exe",
        Path(sys.executable),
    ):
        if candidate.is_file():
            return candidate
    raise AssertionError("No se encontro interprete Python del repositorio.")


def _make_isolated_root(workdir: Path, port: int, repo_python: Path) -> dict[str, Path]:
    app_root = workdir / "app root"
    app_root.mkdir(parents=True)
    (app_root / "VERSION").write_text("1.0.3\n", encoding="utf-8")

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

    data_dir = app_root / "data"
    (data_dir / "documents").mkdir(parents=True)
    forward_root = app_root.as_posix()
    storage_forward = (app_root / "data" / "documents").as_posix()
    env_lines = [
        f"DOCLENZ_DB_URL=sqlite+pysqlite:///{forward_root}/data/doclenz.db",
        f"DOCLENZ_STORAGE_PATH={storage_forward}",
        f"DOCLENZ_AUTH_SECRET={'synthetic-imp23-launcher-key-' + 'x' * 40}",
        f"DOCLENZ_APP_ROOT={forward_root}",
        "DOCLENZ_MANAGED_RESTART=1",
        f"DOCLENZ_PORT={port}",
        f"DOCLENZ_CORS_ALLOWED_ORIGINS=http://127.0.0.1:{port},http://localhost:{port}",
        "LLM_ENABLED=false",
        "HF_HUB_OFFLINE=1",
    ]
    (app_root / ".env").write_text("\n".join(env_lines) + "\n", encoding="utf-8")
    return {
        "app_root": app_root,
        "iso_python": iso_python,
        "vbs": dist_dir / "Iniciar-DocLenz.vbs",
        "bat_stop": dist_dir / "Detener-DocLenz.bat",
        "wscript": Path(os.environ.get("SystemRoot", "") ) / "System32" / "wscript.exe",
    }


def _clean_env(port: int) -> dict[str, str]:
    env = os.environ.copy()
    for key in list(env):
        upper = key.upper()
        if upper.startswith(("PYTEST", "DOCLENZ_")):
            env.pop(key, None)
        if upper in {"LLM_ENABLED", "LLM_PROVIDER", "FASTEMBED_CACHE_PATH"}:
            env.pop(key, None)
    env["DOCLENZ_PORT"] = str(port)
    env["HF_HUB_OFFLINE"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    return env


def _rmtree_retry(path: Path) -> None:
    for _ in range(60):
        if not path.exists():
            return
        shutil.rmtree(path, ignore_errors=True)
        if not path.exists():
            return
        time.sleep(0.25)


@pytest.mark.skipif(
    not _WINDOWS_READY,
    reason="Prueba real del lanzador solo disponible en Windows con PowerShell y wscript",
)
def test_imp23_silent_launcher_logs_and_detener_confines_to_venv() -> None:
    port = _free_port()
    workdir = TESTS_TMP / f"imp23 launch {uuid4().hex[:16]}"
    workdir.mkdir(parents=True)
    foreign_process: subprocess.Popen[bytes] | None = None
    try:
        repo_python = _repo_python()
        root = _make_isolated_root(workdir, port, repo_python)
        app_root = root["app_root"]
        vbs = root["vbs"]
        bat_stop = root["bat_stop"]
        wscript = root["wscript"]
        assert wscript.is_file()
        env = _clean_env(port)
        started = subprocess.run(
            [str(wscript), str(vbs), "--no-browser"],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert started.returncode == 0, started.stderr

        base_url = f"http://127.0.0.1:{port}"
        health = _wait_health(base_url, 75.0)
        assert health == {
            "status": "ok",
            "db_backend": "sqlite",
            "llm_enabled": False,
            "version": "1.0.3",
        }
        pids = _netstat_listening_pids(port)
        assert pids, "El servidor lanzado por VBS no escucha el puerto efimero"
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

        foreign_process = subprocess.Popen(
            [str(repo_python), "-c", "import time; time.sleep(120)"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        assert foreign_process.poll() is None

        stopped = subprocess.run(
            ["cmd.exe", "/d", "/c", str(bat_stop)],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert stopped.returncode == 0, stopped.stderr
        assert "DocLenz detenido" in stopped.stdout

        death_deadline = time.monotonic() + 12.0
        while time.monotonic() < death_deadline:
            if not _port_open(port) and not _netstat_listening_pids(port):
                break
            time.sleep(0.25)
        assert not _port_open(port)
        assert _netstat_listening_pids(port) == set()
        assert foreign_process.poll() is None, "Detener-DocLenz cerro un Python ajeno al .venv"

        second_stop = subprocess.run(
            ["cmd.exe", "/d", "/c", str(bat_stop)],
            cwd=workdir,
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert second_stop.returncode == 0, second_stop.stderr
        assert "no estaba en ejecucion" in second_stop.stdout
        print(
            "IMP23_SILENT_LAUNCHER "
            + json.dumps(
                {
                    "workdir": workdir.relative_to(PROJECT_ROOT).as_posix(),
                    "port": port,
                    "server_pid": server_pid,
                    "main_window_handle": 0,
                    "log_created": True,
                    "health_version": health["version"],
                    "foreign_python_alive_after_stop": True,
                    "second_stop_exit": second_stop.returncode,
                },
                sort_keys=True,
            )
        )
    finally:
        if foreign_process is not None and foreign_process.poll() is None:
            _kill_tree(foreign_process.pid)
            try:
                foreign_process.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                pass
        if port:
            stop_deadline = time.monotonic() + 15.0
            while time.monotonic() < stop_deadline:
                pids = _netstat_listening_pids(port) | _related_process_pids(workdir, port)
                if not pids and not _port_open(port):
                    break
                for pid in pids:
                    _kill_tree(pid)
                time.sleep(0.25)
        _rmtree_retry(workdir)
        try:
            TESTS_TMP.rmdir()
        except OSError:
            pass
        assert not workdir.exists(), "El workdir aislado IMP23 no se elimino"
        assert not _port_open(port), "El puerto efimero siguio ocupado"
        assert _netstat_listening_pids(port) == set()
