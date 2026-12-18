"""Real server lifecycle for the Gate E2E Human-Like battery.

Starts the documented Uvicorn and Vite commands against an isolated SQLite
database under ``tests/.tmp/``, waits for both to be healthy and guarantees a
complete teardown with zero listeners on 8000/5173.
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import uuid4

try:
    from .constants import (
        ADMIN_PASSWORD,
        ADMIN_USERNAME,
        API_ORIGIN,
        API_PORT,
        AUTH_SECRET,
        UI_BASE,
        UI_PORT,
        USER_PASSWORD,
        USER_USERNAME,
    )
except ImportError:  # direct execution of helper scripts
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from constants import (  # type: ignore[no-redef]
        ADMIN_PASSWORD,
        ADMIN_USERNAME,
        API_ORIGIN,
        API_PORT,
        AUTH_SECRET,
        UI_BASE,
        UI_PORT,
        USER_PASSWORD,
        USER_USERNAME,
    )

PROJECT_ROOT = Path(__file__).resolve().parents[3]
UI_ORIGIN = UI_BASE


def _port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            probe.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def _wait_until(predicate, timeout: float, description: str) -> None:
    deadline = time.monotonic() + timeout
    last_error = ""
    while time.monotonic() < deadline:
        try:
            if predicate():
                return
        except Exception as error:  # pragma: no cover - diagnostic only
            last_error = str(error)
        time.sleep(0.4)
    raise RuntimeError(f"timeout waiting for {description}: {last_error}")


def _http_ok(url: str, needle: str | None = None) -> bool:
    with urllib.request.urlopen(url, timeout=3) as response:
        body = response.read().decode("utf-8", errors="replace")
        return response.status == 200 and (needle is None or needle in body)


def _terminate(process: subprocess.Popen[Any] | None) -> None:
    if process is None or process.poll() is not None:
        return
    subprocess.run(
        ["taskkill", "/PID", str(process.pid), "/T", "/F"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    try:
        process.wait(timeout=8)
    except subprocess.TimeoutExpired:
        process.kill()


@dataclass
class E2EEnvironment:
    workdir: Path
    db_file: Path
    storage: Path
    fixtures: Path
    imports_dir: Path
    manifest: dict[str, Any]
    processes: list[subprocess.Popen[Any]] = field(default_factory=list)
    logs: dict[str, Path] = field(default_factory=dict)

    def fixture(self, key: str) -> Path:
        return self.fixtures / self.manifest["fixtures"][key]

    def import_path(self, key: str) -> Path:
        return self.imports_dir / self.manifest["fixtures"][key]

    @property
    def api_base(self) -> str:
        """Origen de la API real; las rutas completas /api/v1/... se pasan a cada llamada."""
        return API_ORIGIN


def _vite_config_for_ports(workdir: Path) -> Path:
    """Genera una config temporal de Vite con el proxy apuntando al API aislado."""

    frontend_dir = PROJECT_ROOT / "frontend"
    original_url = (frontend_dir / "vite.config.ts").resolve().as_uri()
    config_path = workdir / "vite.e2e.config.mjs"
    frontend_posix = frontend_dir.as_posix().replace("'", "\\'")
    config_text = (
        f"import baseConfig from '{original_url}';\n"
        "export default {\n"
        "  ...baseConfig,\n"
        f"  root: '{frontend_posix}',\n"
        "  server: {\n"
        "    ...baseConfig.server,\n"
        "    proxy: {\n"
        "      '/api': {\n"
        f"        target: '{API_ORIGIN}',\n"
        "        changeOrigin: false,\n"
        "      },\n"
        "    },\n"
        "  },\n"
        "};\n"
    )
    config_path.write_text(config_text, encoding="utf-8")
    return config_path


def start_environment() -> E2EEnvironment:
    if not _port_is_free(API_PORT) or not _port_is_free(UI_PORT):
        raise RuntimeError(
            f"E2E ports {API_PORT}/{UI_PORT} are already in use; refusing to start"
        )

    workdir = PROJECT_ROOT / "tests" / ".tmp" / ("e2e-" + uuid4().hex)
    db_file = workdir / "metadata.sqlite3"
    storage = workdir / "documents"
    imports_dir = workdir / "imports"
    fixtures = workdir / "fixtures"
    for directory in (workdir, storage, imports_dir, fixtures):
        directory.mkdir(parents=True, exist_ok=True)

    provision_env = os.environ.copy()
    provision_env.update(
        {
            "DOCLENZ_E2E_ADMIN_PASSWORD": ADMIN_PASSWORD,
            "DOCLENZ_E2E_USER_PASSWORD": USER_PASSWORD,
        }
    )
    provision = subprocess.run(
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
            str(workdir),
            "--storage",
            str(storage),
            "--db-file",
            str(db_file),
        ],
        cwd=PROJECT_ROOT,
        env=provision_env,
        capture_output=True,
        text=True,
        timeout=600,
    )
    if provision.returncode != 0:
        raise RuntimeError("provisioning failed: " + provision.stderr[-2000:])
    marker = "E2E_MANIFEST="
    line = next((line for line in provision.stdout.splitlines() if line.startswith(marker)), None)
    if line is None:
        raise RuntimeError("provisioning produced no manifest")
    manifest = json.loads(line[len(marker) :])

    environment = E2EEnvironment(
        workdir=workdir,
        db_file=db_file,
        storage=storage,
        fixtures=fixtures,
        imports_dir=imports_dir,
        manifest=manifest,
    )

    server_env = os.environ.copy()
    server_env.update(
        {
            "DOCLENZ_ENV": "local",
            "DOCLENZ_DB_BACKEND": "sqlite",
            "DOCLENZ_DB_URL": "sqlite:///" + db_file.as_posix(),
            "DOCLENZ_AUTH_SECRET": AUTH_SECRET,
            "DOCLENZ_STORAGE_PATH": str(storage),
            "DOCLENZ_STORAGE_QUOTA_MB": "2048",
            "DOCLENZ_IMPORT_ALLOWED_ROOTS": str(imports_dir),
            "DOCLENZ_DISABLE_NATIVE_PICKER": "1",
            "DOCLENZ_CORS_ALLOWED_ORIGINS": (
                f"{API_ORIGIN},http://localhost:{API_PORT},"
                f"{UI_ORIGIN},http://localhost:{UI_PORT}"
            ),
            "LLM_ENABLED": "false",
            "LLM_PROVIDER": "disabled",
        }
    )
    environment.logs["backend"] = workdir / "backend.log"
    environment.logs["frontend"] = workdir / "frontend.log"
    with environment.logs["backend"].open("wb") as sink:
        backend = subprocess.Popen(
            [
                "uv",
                "run",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(API_PORT),
            ],
            cwd=PROJECT_ROOT / "backend",
            env=server_env,
            stdout=sink,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
        )
        environment.processes.append(backend)
    vite_command = f"pnpm dev --host 127.0.0.1 --port {UI_PORT}"
    if API_PORT != 8000:
        config_path = _vite_config_for_ports(workdir)
        vite_command += f" --config {config_path}"
    with environment.logs["frontend"].open("wb") as sink:
        frontend = subprocess.Popen(
            ["cmd.exe", "/c", vite_command],
            cwd=PROJECT_ROOT / "frontend",
            env=server_env,
            stdout=sink,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
        )
        environment.processes.append(frontend)

    _wait_until(
        lambda: _http_ok(API_ORIGIN + "/api/v1/health", '"status":"ok"'),
        90,
        "backend /health",
    )
    _wait_until(lambda: _http_ok(UI_ORIGIN + "/", "DocLenz"), 90, "frontend UI")
    return environment


def stop_environment(environment: E2EEnvironment | None) -> list[str]:
    notes: list[str] = []
    if environment is None:
        return notes
    for process in environment.processes:
        _terminate(process)
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline and not (
        _port_is_free(API_PORT) and _port_is_free(UI_PORT)
    ):
        time.sleep(0.4)
    for port in (API_PORT, UI_PORT):
        if _port_is_free(port):
            notes.append(f"port {port}: 0 listeners")
        else:
            notes.append(f"port {port}: STILL LISTENING")
    shutil.rmtree(environment.workdir, ignore_errors=True)
    notes.append("workdir removed: " + ("yes" if not environment.workdir.exists() else "no"))
    return notes


__all__ = [
    "API_ORIGIN",
    "PROJECT_ROOT",
    "UI_ORIGIN",
    "E2EEnvironment",
    "start_environment",
    "stop_environment",
]
