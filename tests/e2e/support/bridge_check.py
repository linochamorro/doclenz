"""Permanent regression probe: the documented UI origin must reach the real API.

Directly runnable so the RED state can be captured before the minimal Vite proxy
fix and the GREEN state afterwards.
"""

from __future__ import annotations

import sys
from pathlib import Path

try:
    from .runtime import PROJECT_ROOT, UI_ORIGIN, start_environment, stop_environment
except ImportError:  # direct execution
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from runtime import PROJECT_ROOT, UI_ORIGIN, start_environment, stop_environment  # type: ignore[no-redef]

from playwright.sync_api import sync_playwright


def check() -> tuple[bool, str]:
    environment = None
    try:
        environment = start_environment()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True)
            try:
                page = browser.new_page()
                page.goto(UI_ORIGIN + "/login", wait_until="domcontentloaded")
                result = page.evaluate(
                    """async () => {
                        try {
                            const response = await fetch('/api/v1/health');
                            const type = response.headers.get('content-type') || '';
                            const text = await response.text();
                            return {status: response.status, type, body: text.slice(0, 160)};
                        } catch (error) { return {error: String(error)}; }
                    }"""
                )
            finally:
                browser.close()
        ok = (
            result.get("status") == 200
            and "application/json" in result.get("type", "")
            and '"status":"ok"' in result.get("body", "").replace(" ", "")
        )
        return ok, str(result)
    finally:
        stop_environment(environment)


def main() -> int:
    ok, detail = check()
    print("UI->API bridge:", "GREEN" if ok else "RED")
    print("response:", detail.replace(str(PROJECT_ROOT), "<PROJECT_ROOT>"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
