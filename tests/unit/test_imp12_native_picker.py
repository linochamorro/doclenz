"""IMP12-T01 (CA-02): aislamiento, disponibilidad y degradación del selector nativo."""

from __future__ import annotations

import sys
import types
from pathlib import Path
from typing import Any

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.core.config import Settings  # noqa: E402
from app.modules.system import native_picker  # noqa: E402


class _FakeRoot:
    def __init__(self) -> None:
        self.withdrawn = False
        self.destroyed = False

    def withdraw(self) -> None:
        self.withdrawn = True

    def destroy(self) -> None:
        self.destroyed = True


def _install_fake_tkinter(
    monkeypatch: pytest.MonkeyPatch,
    *,
    selection: str | None,
    box: dict[str, Any],
    failure: Exception | None = None,
) -> None:
    tkinter = types.ModuleType("tkinter")
    filedialog = types.ModuleType("tkinter.filedialog")
    root = _FakeRoot()
    box["root"] = root

    def askdirectory(**kwargs: Any) -> str | None:
        box["dialog_kwargs"] = kwargs
        if failure is not None:
            raise failure
        return selection

    filedialog.askdirectory = askdirectory
    tkinter.Tk = lambda: root
    tkinter.filedialog = filedialog
    monkeypatch.setitem(sys.modules, "tkinter", tkinter)
    monkeypatch.setitem(sys.modules, "tkinter.filedialog", filedialog)


def test_disable_native_picker_reads_the_documented_environment_variable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DOCLENZ_DISABLE_NATIVE_PICKER", "1")

    settings = Settings(_env_file=None)

    assert settings.disable_native_picker is True
    assert native_picker.native_picker_available(settings) is False


def test_native_picker_is_unavailable_without_display_on_posix(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(native_picker.os, "name", "posix")
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)

    assert native_picker.graphical_environment() is False

    monkeypatch.setenv("DISPLAY", ":0")

    assert native_picker.graphical_environment() is True


def test_runner_withdraws_destroys_and_returns_the_selected_folder(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    box: dict[str, Any] = {}
    _install_fake_tkinter(monkeypatch, selection="selected-folder", box=box)

    result = native_picker.run_native_folder_picker()

    assert result == "selected-folder"
    root = box["root"]
    assert root.withdrawn is True
    assert root.destroyed is True
    assert box["dialog_kwargs"]["mustexist"] is True
    assert "parent" in box["dialog_kwargs"]


def test_runner_returns_none_and_cleans_up_when_the_user_cancels(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    box: dict[str, Any] = {}
    _install_fake_tkinter(monkeypatch, selection="", box=box)

    assert native_picker.run_native_folder_picker() is None
    assert box["root"].destroyed is True


def test_runner_destroys_root_and_raises_stable_error_on_dialog_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    box: dict[str, Any] = {}
    _install_fake_tkinter(
        monkeypatch,
        selection=None,
        box=box,
        failure=RuntimeError("synthetic internal failure"),
    )

    with pytest.raises(native_picker.NativePickerError) as caught:
        native_picker.run_native_folder_picker()

    assert box["root"].destroyed is True
    assert "synthetic internal failure" not in str(caught.value)
