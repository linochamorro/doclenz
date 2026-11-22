"""Entrypoint del Gate E2E Human-Like INTENSO (modo continue-on-failure).

Uso: python tests/e2e/run_battery.py
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

try:
    from .support.api import ApiClient
    from .battery import SCENARIOS, BatteryContext, _prepare_import_folders, capture_screens
    from .support.constants import (
        ADMIN_PASSWORD,
        ADMIN_USERNAME,
        BROWSER_CHANNEL,
        SCREENSHOTS,
        TEAM_PASSWORD,
        USER_PASSWORD,
        USER_USERNAME,
    )
    from .support.results import Recorder, ScenarioResult, normalize_exception
    from .support.runtime import PROJECT_ROOT, start_environment, stop_environment
except ImportError:  # direct execution
    _here = Path(__file__).resolve().parent
    sys.path.insert(0, str(_here))
    sys.path.insert(0, str(_here / "support"))
    from api import ApiClient  # type: ignore[no-redef]
    from battery import (  # type: ignore[no-redef]
        SCENARIOS,
        BatteryContext,
        _prepare_import_folders,
        capture_screens,
    )
    from constants import (  # type: ignore[no-redef]
        ADMIN_PASSWORD,
        ADMIN_USERNAME,
        BROWSER_CHANNEL,
        SCREENSHOTS,
        TEAM_PASSWORD,
        USER_PASSWORD,
        USER_USERNAME,
    )
    from results import Recorder, ScenarioResult, normalize_exception  # type: ignore[no-redef]
    from runtime import PROJECT_ROOT, start_environment, stop_environment  # type: ignore[no-redef]

from playwright.sync_api import sync_playwright

EVIDENCE = PROJECT_ROOT / "reports" / "implementation" / "F05" / "evidence"
IMAGES = PROJECT_ROOT / "docs" / "images"


def main() -> int:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    IMAGES.mkdir(parents=True, exist_ok=True)
    recorder = Recorder(EVIDENCE)
    environment = None
    context = None
    try:
        environment = start_environment()
        admin = ApiClient.login(environment.api_base, ADMIN_USERNAME, ADMIN_PASSWORD)
        user = ApiClient.login(environment.api_base, USER_USERNAME, USER_PASSWORD)
        anon = ApiClient(environment.api_base)
        profiles = admin.request("GET", "/api/v1/profiles")
        if profiles.status != 200:
            raise RuntimeError(f"cannot load profiles: {profiles.status} {profiles.text()[:200]}")
        profile_id = profiles.json()[0]["id"]

        _prepare_import_folders(environment)

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True)
            ctx = BatteryContext(
                env=environment,
                browser=browser,
                recorder=recorder,
                images_dir=IMAGES,
                admin=admin,
                user=user,
                anon=anon,
                profile_id=profile_id,
            )
            try:
                inactive = admin.request(
                    "POST",
                    "/api/v1/users",
                    json_body={
                        "username": "inactivo-e2e",
                        "display_name": "Cuenta inactiva E2E",
                        "password": TEAM_PASSWORD,
                    },
                )
                if inactive.status != 201:
                    raise RuntimeError(
                        "no se pudo crear la cuenta inactiva: "
                        + str(inactive.status)
                        + " "
                        + inactive.text()[:200]
                    )
                ctx.created["inactive_user"] = {
                    "id": inactive.json()["id"],
                    "username": "inactivo-e2e",
                }
                for identifier, name, function in SCENARIOS:
                    started = time.monotonic()
                    try:
                        details = function(ctx)
                        outcome, reason = "PASSED", ""
                    except Exception as error:  # continue-on-failure, sin omitir escenarios
                        details, outcome = {}, "FAILED"
                        details["traceback"] = normalize_exception(error)
                        reason = next(
                            (line for line in reversed(details["traceback"].splitlines()) if line.strip()),
                            type(error).__name__,
                        )
                        print(f"[{identifier}] FAILED: {reason[:180]}", flush=True)
                    recorder.add(
                        _result(identifier, name, outcome, reason, time.monotonic() - started, details)
                    )
                started = time.monotonic()
                try:
                    capture_screens(ctx)
                    names = {item.name for item in IMAGES.glob("*.png")}
                    missing = [name for name in SCREENSHOTS if name not in names]
                    assert not missing, f"faltan capturas: {missing}"
                    outcome, reason, details = "PASSED", "", {"captures": len(SCREENSHOTS)}
                except Exception as error:
                    traceback_text = normalize_exception(error)
                    details = {"traceback": traceback_text}
                    reason = next(
                        (line for line in reversed(traceback_text.splitlines()) if line.strip()),
                        type(error).__name__,
                    )
                    outcome = "FAILED"
                recorder.add(
                    _result("S42", "CA-10: 14 capturas reales legibles Claro/Oscuro", outcome, reason, time.monotonic() - started, details)
                )
            finally:
                browser.close()
    except Exception as error:
        recorder.add(
            _result("S00", "Precondición del entorno E2E", "FAILED", normalize_exception(error), 0.0, {})
        )
    finally:
        recorder.teardown = stop_environment(environment)
        counts = recorder.counts()
        written = recorder.write()
        benchmark = {
            "source": "E2E Human-Like battery (mediciones reales, sin extrapolar)",
            "scenario_seconds": {
                item.id: round(item.seconds, 3) for item in recorder.results if item.seconds
            },
            "fixture_bytes": {
                name: size
                for name, size in (
                    (path.name, path.stat().st_size)
                    for path in (IMAGES.glob("*.png"))
                )
            },
            "counts": counts,
        }
        (EVIDENCE / "F05-T02-benchmark-input.json").write_text(
            json.dumps(benchmark, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(json.dumps({"counts": counts, "evidence": {k: v.name for k, v in written.items()}}, ensure_ascii=False))
    return 0 if recorder.counts()["failed"] == 0 else 1


def _result(identifier, name, outcome, reason, seconds, details):
    return ScenarioResult(
        id=identifier,
        name=name,
        outcome=outcome,
        reason=reason,
        seconds=round(seconds, 3),
        details={key: (value if isinstance(value, (str, int, float, bool, type(None))) else str(value)) for key, value in details.items()},
    )


if __name__ == "__main__":
    raise SystemExit(main())
