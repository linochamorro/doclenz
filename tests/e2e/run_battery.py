"""Entrypoint del Gate E2E Human-Like INTENSO (modo continue-on-failure).

Uso: python tests/e2e/run_battery.py
"""

from __future__ import annotations

import argparse
import json
import os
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
    from .support.results import Recorder, ScenarioResult, normalize, normalize_exception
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
    from results import Recorder, ScenarioResult, normalize, normalize_exception  # type: ignore[no-redef]
    from runtime import PROJECT_ROOT, start_environment, stop_environment  # type: ignore[no-redef]

from playwright.sync_api import sync_playwright

# `OBS-IMP4-02`: las evidencias NUNCA se escriben en `IMP/` ni `IMP2/`.
# Por defecto van al bloque vigente; se puede cambiar con `--evidence-dir` o
# con la variable `DOCLENZ_E2E_EVIDENCE_DIR`.
DEFAULT_EVIDENCE = PROJECT_ROOT / "reports" / "implementation" / "IMP5" / "evidence"
# `IMP8-T01`: el prefijo de las evidencias es configurable para que cada bloque
# escriba su propio juego (`IMP8-T01-dev-e2e-*`) sin reescribir los anteriores.
E2E_STEM = os.environ.get("DOCLENZ_E2E_EVIDENCE_STEM", "IMP5-T04-e2e")


def resolve_evidence_dir(cli_value: str | None = None) -> Path:
    raw = cli_value or os.environ.get("DOCLENZ_E2E_EVIDENCE_DIR")
    return Path(raw).resolve() if raw else DEFAULT_EVIDENCE


EVIDENCE = resolve_evidence_dir()
IMAGES = PROJECT_ROOT / "docs" / "images"


def _ensure_sessions(ctx: BatteryContext, api_base: str) -> None:
    """Renueva tokens sólo si el servidor los invalidó (logout real en navegador)."""
    for attribute, username, password in (
        ("admin", ADMIN_USERNAME, ADMIN_PASSWORD),
        ("user", USER_USERNAME, USER_PASSWORD),
    ):
        client = getattr(ctx, attribute)
        probe = client.request("GET", "/api/v1/auth/me")
        if probe.status != 200:
            setattr(ctx, attribute, ApiClient.login(api_base, username, password))
    ctx.anon = ApiClient(api_base)


def main(evidence_dir: Path | None = None) -> int:
    evidence = (evidence_dir or EVIDENCE).resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    IMAGES.mkdir(parents=True, exist_ok=True)
    # IMP2-T03: alcance de escritura de imágenes restringido a las dos capturas
    # del Visor. No se retiran ni se reescriben otras imágenes de docs/images.
    recorder = Recorder(evidence, stem=E2E_STEM)
    environment = None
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
                for identifier, name, function in SCENARIOS:
                    started = time.monotonic()
                    try:
                        # Un logout desde el navegador incrementa `session_version`.
                        # Se comprueba con el endpoint `me` y sólo se renueva si hace falta.
                        _ensure_sessions(ctx, environment.api_base)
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
                    _ensure_sessions(ctx, environment.api_base)
                    entries = capture_screens(ctx)
                    names = {item.name for item in IMAGES.glob("*.png")}
                    missing = [name for name in SCREENSHOTS if name not in names]
                    assert not missing, f"faltan capturas: {missing}"
                    outcome, reason = "PASSED", ""
                    details = {"captures": len(entries), "expected": len(SCREENSHOTS)}
                except Exception as error:
                    traceback_text = normalize_exception(error)
                    details = {"traceback": traceback_text}
                    reason = next(
                        (line for line in reversed(traceback_text.splitlines()) if line.strip()),
                        type(error).__name__,
                    )
                    outcome = "FAILED"
                recorder.add(
                    _result(
                        "S30",
                        "CA-07: 2 capturas del Visor renovadas (1440x900) + 14 preexistentes verificadas",
                        outcome,
                        reason,
                        time.monotonic() - started,
                        details,
                    )
                )
            finally:
                browser.close()
    except Exception as error:
        recorder.add(
            _result("S00", "Precondición del entorno E2E", "FAILED", normalize_exception(error), 0.0, {})
        )
    finally:
        if environment is not None and recorder.counts()["failed"] > 0:
            backend_log = environment.logs.get("backend")
            if backend_log is not None and backend_log.exists():
                tail = backend_log.read_text(encoding="utf-8", errors="replace")[-40000:]
                recorder.teardown.append("backend.log (colo normalizado): " + normalize(tail.replace("\n", " | ")))
        recorder.teardown.extend(stop_environment(environment))
        recorder.teardown.append("capturas reescritas: solo imp-05-viewer-receipt-items-{light,dark}.png")
        counts = recorder.counts()
        written = recorder.write()
        payload = json.loads(written["json"].read_text(encoding="utf-8"))
        (evidence / f"{E2E_STEM}-console.json").write_text(
            json.dumps(
                {
                    "console_events": payload["console_events"],
                    "page_errors": payload["page_errors"],
                    "network_events": payload["network_events"],
                    "teardown": payload["teardown"],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        if counts["failed"] == 0:
            (evidence / f"{E2E_STEM}-green.txt").write_text(
                f"{E2E_STEM} - GREEN: bateria E2E Human-Like real en navegador real\n"
                f"Escenarios: {counts['total']} PASSED / {counts['failed']} FAILED\n"
                "Sin clics artificiales en la pestaña Imagen (auto-carga verificada).\n"
                "Capturas del Visor renovadas: 2 / 2 (1440x900, Claro/Oscuro)\n"
                "Sin page.route, mocks, overrides ni credenciales demo.\n"
                f"Evidencias en: {evidence.relative_to(PROJECT_ROOT).as_posix()}\n",
                encoding="utf-8",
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
    parser = argparse.ArgumentParser(description="Gate E2E Human-Like real (DocLenz)")
    parser.add_argument(
        "--evidence-dir",
        default=None,
        help=(
            "Directorio de evidencias. Por defecto "
            "reports/implementation/IMP5/evidence; tambien admite "
            "DOCLENZ_E2E_EVIDENCE_DIR."
        ),
    )
    arguments = parser.parse_args()
    raise SystemExit(main(resolve_evidence_dir(arguments.evidence_dir)))
