"""Selector nativo de carpeta aislado del event loop (`CA-02`/`CA-06`).

El diálogo se ejecuta en un hilo del *threadpool* de Starlette; este módulo solo
contiene la pieza síncrona que crea, eleva al primer plano y destruye la raíz de
Tk. Cualquier fallo se convierte en ``NativePickerError`` con un mensaje fijo y
sin detalles internos.
"""

from __future__ import annotations

import os
import sys
from typing import Any

from app.core.config import Settings


class NativePickerError(RuntimeError):
    """Fallo controlado del diálogo nativo; nunca expone el error original."""

    def __init__(self) -> None:
        super().__init__("native folder picker unavailable")


def graphical_environment() -> bool:
    """Indica si el servidor tiene un escritorio donde abrir el diálogo."""

    if os.name == "nt":
        return True
    if sys.platform == "darwin":
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def native_picker_available(settings: Settings) -> bool:
    """Comprueba configuración, escritorio y disponibilidad de ``tkinter``."""

    if settings.disable_native_picker or not graphical_environment():
        return False
    try:
        import tkinter  # noqa: F401 -- comprobación explícita de disponibilidad
    except Exception:
        return False
    return True


def _set_foreground_window(root: Any) -> None:
    """Intenta ``SetForegroundWindow`` sobre el HWND de Tk en Windows.

    Cualquier ausencia de API o fallo del sistema operativo se ignora: el
    diálogo sigue siendo utilizable aunque Windows no permita robar el foco.
    """

    if os.name != "nt":
        return
    try:
        import ctypes

        windll = getattr(ctypes, "windll", None)
        user32 = getattr(windll, "user32", None)
        if user32 is None:
            return
        setter = getattr(user32, "SetForegroundWindow", None)
        if not callable(setter):
            return
        setter(int(root.winfo_id()))
    except Exception:
        return


def _raise_to_front(root: Any) -> None:
    """Eleva la raíz oculta de Tk sin permitir que un fallo aborte el diálogo."""

    try:
        root.attributes("-topmost", True)
    except Exception:
        pass
    for action in ("lift", "focus_force", "update"):
        try:
            getattr(root, action)()
        except Exception:
            continue
    _set_foreground_window(root)


def run_native_folder_picker() -> str | None:
    """Abre ``askdirectory`` al frente y garantiza ``destroy`` en ``finally``."""

    try:
        import tkinter
        from tkinter import filedialog
    except Exception as error:
        raise NativePickerError() from error

    root: Any | None = None
    try:
        root = tkinter.Tk()
        root.withdraw()
        _raise_to_front(root)
        selection = filedialog.askdirectory(
            parent=root,
            mustexist=True,
            title="DocLenz — Seleccionar carpeta",
        )
        return selection or None
    except Exception as error:
        raise NativePickerError() from error
    finally:
        if root is not None:
            try:
                root.destroy()
            except Exception:
                pass


__all__ = [
    "NativePickerError",
    "graphical_environment",
    "native_picker_available",
    "run_native_folder_picker",
]
