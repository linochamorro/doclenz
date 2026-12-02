"""Evidence recorder with strict P4 normalization (host paths never persisted)."""

from __future__ import annotations

import json
import re
import traceback
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from .runtime import PROJECT_ROOT
except ImportError:  # direct execution of helper scripts
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from runtime import PROJECT_ROOT  # type: ignore[no-redef]

_WINDOWS_PATH = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/](?!/)[^\s\"']*")
_POSIX_HOST_PATH = re.compile(r"(?<![A-Za-z0-9_./-])/(?:Users|home|tmp|root|mnt|var|private)/[^\s\"']*")


def normalize(value: str) -> str:
    text = value.replace(str(PROJECT_ROOT), "<PROJECT_ROOT>")
    text = text.replace(str(PROJECT_ROOT).replace("\\", "/"), "<PROJECT_ROOT>")
    text = _WINDOWS_PATH.sub("<HOST_PATH>", text)
    text = _POSIX_HOST_PATH.sub("<HOST_PATH>", text)
    return text


def normalize_exception(error: BaseException) -> str:
    rendered = "".join(
        traceback.format_exception(type(error), error, error.__traceback__, limit=12)
    )
    return normalize(rendered)


@dataclass
class ScenarioResult:
    id: str
    name: str
    outcome: str
    reason: str = ""
    seconds: float = 0.0
    details: dict[str, Any] = field(default_factory=dict)


class Recorder:
    def __init__(self, evidence_dir: Path, stem: str = "IMP5-T04-e2e") -> None:
        self.evidence_dir = evidence_dir
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        self.stem = stem
        self.results: list[ScenarioResult] = []
        self.screenshots: list[dict[str, Any]] = []
        self.console_events: list[str] = []
        self.page_errors: list[str] = []
        self.network_events: list[str] = []
        self.teardown: list[str] = []
        self.started = datetime.now(timezone.utc)

    def add(self, result: ScenarioResult) -> None:
        result.reason = normalize(result.reason)
        self.results.append(result)

    def capture(self, entry: dict[str, Any]) -> None:
        self.screenshots.append(entry)

    def console(self, message: str) -> None:
        self.console_events.append(normalize(message))

    def pageerror(self, message: str) -> None:
        """Errores de ejecución no capturados por la app (`window.onerror`)."""
        self.page_errors.append(normalize(message))

    def network(self, message: str) -> None:
        self.network_events.append(normalize(message))

    def counts(self) -> dict[str, int]:
        passed = sum(1 for item in self.results if item.outcome == "PASSED")
        failed = len(self.results) - passed
        return {
            "total": len(self.results),
            "passed": passed,
            "failed": failed,
            "screenshots": len(self.screenshots),
        }

    def write(self) -> dict[str, Path]:
        counts = self.counts()
        payload = {
            "generated_at": self.started.isoformat(),
            "counts": counts,
            "scenarios": [asdict(item) for item in self.results],
            "screenshots": self.screenshots,
            "console_events": self.console_events,
            "page_errors": self.page_errors,
            "network_events": self.network_events,
            "teardown": self.teardown,
        }
        json_path = self.evidence_dir / f"{self.stem}-results.json"
        json_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
        )
        captured = sum(1 for item in self.screenshots if item.get("mode") == "captured")
        lines = [
            f"{self.stem} - Gate E2E Human-Like real: resultados por escenario",
            f"Escenarios: {counts['total']} · PASSED: {counts['passed']} · FAILED: {counts['failed']}",
            f"Capturas del Visor renovadas (CA-09): {captured} / 2",
            f"Capturas verificadas en total (2 renovadas + 14 preexistentes): {counts['screenshots']} / 16",
            "",
        ]
        for item in self.results:
            line = f"[{item.id}] {item.outcome} — {item.name} ({item.seconds:.2f}s)"
            if item.reason:
                line += "\n    motivo: " + item.reason.replace("\n", "\n    ")
            lines.append(line)
        lines += ["", "Teardown:", *(f"  - {item}" for item in self.teardown)]
        txt_path = self.evidence_dir / f"{self.stem}-results.txt"
        txt_path.write_text(normalize("\n".join(lines)) + "\n", encoding="utf-8")

        console_path = self.evidence_dir / f"{self.stem}-console.txt"
        console_lines = ["=== Consola del navegador (normalizada) ==="]
        console_lines += self.console_events or ["(sin eventos)"]
        console_lines += ["", "=== Errores de pagina (pageerror) ==="]
        console_lines += self.page_errors or ["(sin eventos)"]
        console_lines += ["", "=== Red inesperada (normalizada) ==="]
        console_lines += self.network_events or ["(sin eventos)"]
        console_path.write_text("\n".join(console_lines) + "\n", encoding="utf-8")
        return {"json": json_path, "txt": txt_path, "console": console_path}
