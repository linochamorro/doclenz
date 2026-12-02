"""Pruebas permanentes del Gate E2E Human-Like (CA-09 / CA-10).

La batería real se ejecuta una sola vez por sesión y cada escenario se
notifica individualmente, en modo continue-on-failure (todos se ejecutan
aunque alguno falle).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_HERE / "support"))

from battery import SCENARIOS  # noqa: E402
from run_battery import E2E_STEM, EVIDENCE, main as run_battery  # noqa: E402

RESULT_FILE = EVIDENCE / f"{E2E_STEM}-results.json"


@pytest.fixture(scope="session")
def battery_results() -> dict[str, Any]:
    run_battery()
    assert RESULT_FILE.exists(), "la batería no produjo evidencia"
    return json.loads(RESULT_FILE.read_text(encoding="utf-8"))


@pytest.mark.parametrize("scenario_id", [item[0] for item in SCENARIOS] + ["S30"])
def test_e2e_scenario(battery_results: dict[str, Any], scenario_id: str) -> None:
    result = next(
        (item for item in battery_results["scenarios"] if item["id"] == scenario_id), None
    )
    assert result is not None, f"escenario {scenario_id} no ejecutado"
    assert result["outcome"] == "PASSED", f"{scenario_id}: {result['reason']}"


def test_e2e_screenshots(battery_results: dict[str, Any]) -> None:
    # CA-07: exactamente 2 capturas renovadas del Visor (Claro/Oscuro), 1440x900
    # y legibles; las otras 14 se verifican por existencia sin reescribirlas.
    captured = [item for item in battery_results["screenshots"] if item.get("mode") == "captured"]
    assert len(captured) == 2, captured
    assert {item["file"] for item in captured} == {
        "imp-05-viewer-receipt-items-light.png",
        "imp-05-viewer-receipt-items-dark.png",
    }
    assert all(item["width"] == 1440 and item["height"] == 900 for item in captured), captured
    assert all(item["bytes"] >= 2500 and item["readable"] for item in captured), captured
    assert battery_results["counts"]["screenshots"] == 16
