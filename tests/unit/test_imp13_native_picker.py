"""IMP13-T01 (CA-06): el selector nativo fuerza primer plano antes de abrir."""

from __future__ import annotations

import importlib
import sys
import types
from pathlib import Path
from typing import Any

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

native_picker = importlib.import_module("app.modules.system.native_picker")


class _ForegroundRoot:
    def __init__(self) -> None:
        self.calls: list[tuple[Any, ...]] = []
        self.destroyed = False

    def withdraw(self) -> None:
        self.calls.append(("withdraw",))

    def attributes(self, *arguments: Any) -> None:
        self.calls.append(("attributes", *arguments))

    def lift(self) -> None:
        self.calls.append(("lift",))

    def focus_force(self) -> None:
        self.calls.append(("focus_force",))

    def update(self) -> None:
        self.calls.append(("update",))

    def winfo_id(self) -> int:
        self.calls.append(("winfo_id",))
        return 4242

    def destroy(self) -> None:
        self.destroyed = True
        self.calls.append(("destroy",))


def _install_fake_tkinter(
    monkeypatch: pytest.MonkeyPatch,
    *,
    root: _ForegroundRoot,
    selection: str | None,
    box: dict[str, Any],
    failure: Exception | None = None,
) -> None:
    tkinter = types.ModuleType("tkinter")
    filedialog = types.ModuleType("tkinter.filedialog")

    def askdirectory(**kwargs: Any) -> str | None:
        box["dialog_kwargs"] = kwargs
        root.calls.append(("askdirectory",))
        if failure is not None:
            raise failure
        return selection

    filedialog.askdirectory = askdirectory
    tkinter.Tk = lambda: root
    tkinter.filedialog = filedialog
    monkeypatch.setitem(sys.modules, "tkinter", tkinter)
    monkeypatch.setitem(sys.modules, "tkinter.filedialog", filedialog)


def _install_fake_ctypes(monkeypatch: pytest.MonkeyPatch, *, failure: bool = False) -> list[int]:
    recorded: list[int] = []
    ctypes = types.ModuleType("ctypes")

    class _User32:
        def SetForegroundWindow(self, handle: int) -> int:
            if failure:
                raise OSError("synthetic foreground failure")
            recorded.append(handle)
            return 1

    class _Windll:
        user32 = _User32()

    ctypes.windll = _Windll()
    monkeypatch.setitem(sys.modules, "ctypes", ctypes)
    monkeypatch.setattr(native_picker.os, "name", "nt")
    return recorded


def test_picker_raises_and_focuses_the_hidden_root_before_askdirectory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _ForegroundRoot()
    box: dict[str, Any] = {}
    recorded = _install_fake_ctypes(monkeypatch)
    _install_fake_tkinter(monkeypatch, root=root, selection="chosen-folder", box=box)

    result = native_picker.run_native_folder_picker()

    assert result == "chosen-folder"
    assert ("withdraw",) in root.calls
    assert ("attributes", "-topmost", True) in root.calls
    assert ("lift",) in root.calls
    assert ("focus_force",) in root.calls
    assert ("update",) in root.calls
    assert ("askdirectory",) in root.calls
    assert root.calls.index(("update",)) < root.calls.index(("askdirectory",))
    assert recorded == [4242]
    assert root.destroyed is True


def test_picker_destroys_the_root_even_when_the_dialog_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _ForegroundRoot()
    box: dict[str, Any] = {}
    _install_fake_ctypes(monkeypatch)
    _install_fake_tkinter(
        monkeypatch,
        root=root,
        selection=None,
        box=box,
        failure=RuntimeError("synthetic internal failure"),
    )

    with pytest.raises(native_picker.NativePickerError) as caught:
        native_picker.run_native_folder_picker()

    assert root.destroyed is True
    assert "synthetic internal failure" not in str(caught.value)


def test_foreground_failure_is_contained_and_the_picker_still_returns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _ForegroundRoot()
    box: dict[str, Any] = {}
    _install_fake_ctypes(monkeypatch, failure=True)
    _install_fake_tkinter(monkeypatch, root=root, selection="still-usable", box=box)

    result = native_picker.run_native_folder_picker()

    assert result == "still-usable"
    assert root.destroyed is True
