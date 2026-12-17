"""IMP22-T01 (CA-01): cierre gestionado fiable y puerto del worker en Windows."""

from __future__ import annotations

import inspect
import os
import shutil
import signal
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any, ClassVar
from uuid import uuid4

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))


def _updater():
    from app.modules.settings import updater

    return updater


@pytest.fixture
def work_dir() -> Iterator[Path]:
    root = PROJECT_ROOT / "tests" / ".tmp" / f"imp22-updater-{uuid4().hex}"
    root.mkdir(parents=True)
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


class _FakeTimer:
    instances: ClassVar[list[_FakeTimer]] = []

    def __init__(self, interval: float, function: Any, *args: Any, **kwargs: Any) -> None:
        self.interval = interval
        self.function = function
        self.args = args
        self.kwargs = kwargs
        self.daemon = False
        self.started = False
        _FakeTimer.instances.append(self)

    def start(self) -> None:
        self.started = True

    def cancel(self) -> None:
        pass


def _fake_uvicorn_server(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "uvicorn.server", ModuleType("uvicorn.server"))


def _capture_watchdog(monkeypatch: pytest.MonkeyPatch) -> Any:
    updater = _updater()
    _FakeTimer.instances = []
    monkeypatch.setattr(updater, "_pytest_active", lambda: False)
    monkeypatch.setattr(updater.time, "sleep", lambda _delay: None)
    monkeypatch.setattr(updater.signal, "raise_signal", lambda _signal: None)
    monkeypatch.setattr(updater.threading, "Timer", _FakeTimer)
    updater.schedule_process_shutdown()
    assert len(_FakeTimer.instances) == 1
    return _FakeTimer.instances[0].function


def test_pytest_active_is_true_in_pytest() -> None:
    assert _updater()._pytest_active() is True


def test_running_under_uvicorn_is_false_under_pytest_even_with_server_loaded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    updater = _updater()
    _fake_uvicorn_server(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["uvicorn", "app.main:app"])
    assert updater._pytest_active() is True
    assert updater.running_under_uvicorn() is False


@pytest.mark.parametrize(
    "argv",
    [
        ["uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        [
            str(Path("python.exe")),
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ],
    ],
)
def test_running_under_uvicorn_detects_real_server_for_both_invocations(
    monkeypatch: pytest.MonkeyPatch, argv: list[str]
) -> None:
    updater = _updater()
    _fake_uvicorn_server(monkeypatch)
    monkeypatch.setattr(updater, "_pytest_active", lambda: False)
    monkeypatch.setattr(sys, "argv", argv)
    assert updater.running_under_uvicorn() is True


def test_running_under_uvicorn_requires_uvicorn_server_module(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    updater = _updater()
    monkeypatch.delitem(sys.modules, "uvicorn.server", raising=False)
    monkeypatch.setattr(updater, "_pytest_active", lambda: False)
    monkeypatch.setattr(sys, "argv", ["python", "-m", "uvicorn", "app.main:app"])
    assert updater.running_under_uvicorn() is False


def test_schedule_process_shutdown_signals_after_default_delay_and_starts_daemon_watchdog(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    updater = _updater()
    _FakeTimer.instances = []
    sleeps: list[float] = []
    signals: list[int] = []
    monkeypatch.setattr(updater, "_pytest_active", lambda: False)
    monkeypatch.setattr(updater.time, "sleep", sleeps.append)
    monkeypatch.setattr(updater.signal, "raise_signal", signals.append)
    monkeypatch.setattr(updater.threading, "Timer", _FakeTimer)

    default_delay = inspect.signature(updater.schedule_process_shutdown).parameters["delay"].default
    assert default_delay == 0.75

    updater.schedule_process_shutdown()

    assert sleeps == [0.75]
    assert signals == [signal.SIGINT]
    assert len(_FakeTimer.instances) == 1
    timer = _FakeTimer.instances[0]
    assert timer.interval == 1.5
    assert timer.daemon is True
    assert timer.started is True


@pytest.mark.parametrize("error", [OSError("synthetic signal error"), ValueError("synthetic")])
def test_schedule_process_shutdown_tolerates_signal_errors_and_still_schedules_watchdog(
    monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    updater = _updater()
    _FakeTimer.instances = []
    monkeypatch.setattr(updater, "_pytest_active", lambda: False)
    monkeypatch.setattr(updater.time, "sleep", lambda _delay: None)
    monkeypatch.setattr(updater.threading, "Timer", _FakeTimer)

    def _raise_signal(_signal: int) -> None:
        raise error

    monkeypatch.setattr(updater.signal, "raise_signal", _raise_signal)

    updater.schedule_process_shutdown(delay=0.25)

    assert len(_FakeTimer.instances) == 1
    assert _FakeTimer.instances[0].started is True


def test_schedule_process_shutdown_is_noop_under_pytest(monkeypatch: pytest.MonkeyPatch) -> None:
    updater = _updater()
    calls: list[Any] = []
    monkeypatch.setattr(updater, "_pytest_active", lambda: True)
    monkeypatch.setattr(updater.time, "sleep", calls.append)
    monkeypatch.setattr(updater.signal, "raise_signal", calls.append)
    monkeypatch.setattr(updater.threading, "Timer", lambda *args, **kwargs: calls.append("timer"))

    updater.schedule_process_shutdown()

    assert calls == []


def test_watchdog_forces_exit_on_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    callback = _capture_watchdog(monkeypatch)
    exits: list[int] = []
    monkeypatch.setattr(os, "name", "nt")
    monkeypatch.setattr(os, "_exit", exits.append)

    callback()

    assert exits == [0]


def test_watchdog_does_not_force_exit_off_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    callback = _capture_watchdog(monkeypatch)
    exits: list[int] = []
    monkeypatch.setattr(os, "name", "posix")
    monkeypatch.setattr(os, "_exit", exits.append)

    callback()

    assert exits == []


def test_launch_managed_update_passes_port_to_worker(
    work_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    updater = _updater()
    app_root = work_dir / "app"
    script = app_root / "tools" / "dist" / "apply-update.ps1"
    script.parent.mkdir(parents=True)
    script.write_text(
        "param([string]$AppRoot, [string]$JobDir, [int]$ServerPid = 0, [int]$Port = 8000)\n",
        encoding="utf-8",
    )
    job_dir = app_root / ".update-staging" / "job-imp22"
    job_dir.mkdir(parents=True)
    calls: list[tuple[list[str], dict[str, Any]]] = []

    class _FakeProcess:
        pid = 515151

    def _fake_popen(argv: list[str], **kwargs: Any) -> _FakeProcess:
        calls.append((argv, kwargs))
        return _FakeProcess()

    monkeypatch.setattr(updater.subprocess, "Popen", _fake_popen)

    updater.launch_managed_update(app_root, job_dir, port=8123)

    assert len(calls) == 1
    argv, kwargs = calls[0]
    assert kwargs.get("shell") is False
    assert "-Port" in argv
    assert argv[argv.index("-Port") + 1] == "8123"
    assert "-ServerPid" in argv
    assert argv[argv.index("-ServerPid") + 1] == str(os.getpid())
    assert Path(argv[argv.index("-File") + 1]).name == "apply-update.ps1"
    if os.name == "nt":
        creationflags = int(kwargs.get("creationflags", 0))
        assert creationflags & getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        assert creationflags & getattr(subprocess, "CREATE_NO_WINDOW", 0)

    calls.clear()
    updater.launch_managed_update(app_root, job_dir)
    default_argv, _ = calls[0]
    assert default_argv[default_argv.index("-Port") + 1] == "8000"


def test_update_whitelist_uses_exact_core_and_tools_dist_prefix() -> None:
    updater = _updater()
    assert set(updater.UPDATE_WHITELIST_EXACT) == {
        "VERSION",
        "backend/alembic.ini",
        "backend/pyproject.toml",
        "backend/uv.lock",
        ".env.example",
    }
    assert tuple(updater.UPDATE_WHITELIST_PREFIXES) == (
        "backend/app/",
        "backend/alembic/",
        "frontend/dist/",
        "tools/dist/",
    )
    for allowed in (
        "tools/dist/Iniciar-DocLenz.bat",
        "tools/dist/apply-update.ps1",
        "tools/dist/Iniciar-DocLenz.vbs",
        "tools/dist/Detener-DocLenz.bat",
        "tools/dist/README-INSTALACION.txt",
        "tools/dist/nota-prueba.txt",
    ):
        assert updater._is_whitelisted_path(allowed) is True, allowed
    for rejected in ("tools/dist/Generar-Release.bat", "tools/dist/GENERAR-RELEASE.BAT"):
        assert updater._is_whitelisted_path(rejected) is False, rejected


def test_windows_scripts_parse_and_stay_silent_without_invoke_expression() -> None:
    dist_dir = PROJECT_ROOT / "tools" / "dist"
    install_text = (dist_dir / "install-doclenz.ps1").read_text(encoding="utf-8")
    apply_text = (dist_dir / "apply-update.ps1").read_text(encoding="utf-8")
    for name, text in (
        ("install-doclenz.ps1", install_text),
        ("apply-update.ps1", apply_text),
    ):
        assert "Set-StrictMode" in text, name
        assert "invoke-expression" not in text.lower(), name
        assert "Iniciar-DocLenz.vbs" in text, name
        assert "Detener-DocLenz.bat" in text, name
        assert "app.adapters.ocr.model_assets" in text, name
        assert "app.adapters.embeddings.model_assets" in text, name
        assert "FASTEMBED_CACHE_PATH" in text, name
    vbs = (dist_dir / "Iniciar-DocLenz.vbs").read_text(encoding="utf-8")
    assert "WshShell.Run commandLine, 0, False" in vbs
    bat = (dist_dir / "Iniciar-DocLenz.bat").read_text(encoding="utf-8")
    assert "-WindowStyle Hidden" in bat
    assert "LOG_DIR=%APP_ROOT%\\data\\logs" in bat
    assert "DOCLENZ_LOG_FILE=%LOG_DIR%\\doclenz.log" in bat
    stop = (dist_dir / "Detener-DocLenz.bat").read_text(encoding="utf-8")
    assert "OrdinalIgnoreCase" in stop
    assert ".venv" in stop

    executable = shutil.which("powershell.exe") or shutil.which("pwsh")
    if executable is None:
        return
    command = (
        "$errors=$null; "
        "[System.Management.Automation.Language.Parser]::ParseFile("
        "$env:DL_PS_SCRIPT, [ref]$null, [ref]$errors) | Out-Null; "
        "if ($errors.Count -gt 0) { $errors | ForEach-Object { $_.Message }; exit 1 }"
    )
    for name in ("install-doclenz.ps1", "apply-update.ps1"):
        result = subprocess.run(
            [executable, "-NoProfile", "-Command", command],
            env={**os.environ, "DL_PS_SCRIPT": str(dist_dir / name)},
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert result.returncode == 0, (name, result.stdout, result.stderr)
