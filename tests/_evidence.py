"""Normalizador de evidencia: convierte rutas del host en marcadores P4=0.

Uso: ``python tests/_evidence.py <salida.txt> [prefijo]`` leyendo de stdin.
No se importa desde pruebas; es utilidad de captura de evidencia del Developer.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
VENV_ROOT = BACKEND_ROOT / ".venv"


def normalize(text: str) -> str:
    replacements = (
        (str(VENV_ROOT), "<VENV>"),
        (str(PROJECT_ROOT), "<PROJECT_ROOT>"),
        (str(VENV_ROOT).replace("\\", "/"), "<VENV>"),
        (str(PROJECT_ROOT).replace("\\", "/"), "<PROJECT_ROOT>"),
        (str(VENV_ROOT).replace("\\", "\\\\"), "<VENV>"),
        (str(PROJECT_ROOT).replace("\\", "\\\\"), "<PROJECT_ROOT>"),
    )
    for source, target in replacements:
        text = text.replace(source, target)
    # Rutas de Python del harness (fuera del proyecto) y unidades de Windows.
    text = re.sub(r"[A-Za-z]:[\\/][^\s'\"]*python[^\s'\"]*", "<VENV>/python", text)
    text = re.sub(r"[A-Za-z]:[\\/][^\s'\"]*opencode[^\s'\"]*", "<HARNESS>/opencode", text)
    text = re.sub(r"[A-Za-z]:[\\/](?:Users|home|tmp)[^\s'\"]*", "<HOST_PATH>", text)
    return text.encode("utf-8", "replace").decode("utf-8")


def main() -> int:
    target = Path(sys.argv[1])
    prefix = sys.argv[2] if len(sys.argv) > 2 else ""
    content = normalize(sys.stdin.read())
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as stream:
        if prefix:
            stream.write(prefix)
        stream.write(content)
        if not content.endswith("\n"):
            stream.write("\n")
    print(f"evidence written: {target.resolve().relative_to(PROJECT_ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
