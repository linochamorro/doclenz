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
from run_battery import EVIDENCE, main as run_battery  # noqa: E402

RESULT_FILE = EVIDENCE / "F05-T02-e2e-results.json"


@pytest.fixture(scope="session")
def battery_results() -> dict[str, Any]:
    run_battery()
    assert RESULT_FILE.exists(), "la batería no produjo evidencia"
    return json.loads(RESULT_FILE.read_text(encoding="utf-8"))


@pytest.mark.parametrize("scenario_id", [item[0] for item in SCENARIOS] + ["S42"])
def test_e2e_scenario(battery_results: dict[str, Any], scenario_id: str) -> None:
    result = next(
        (item for item in battery_results["scenarios"] if item["id"] == scenario_id), None
    )
    assert result is not None, f"escenario {scenario_id} no ejecutado"
    assert result["outcome"] == "PASSED", f"{scenario_id}: {result['reason']}"


def test_e2e_screenshots(battery_results: dict[str, Any]) -> None:
    assert battery_results["counts"]["screenshots"] == 14
