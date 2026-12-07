"""Evidence capture for IMP14-T02 (Designer).

Runs against `vite preview` with every `/api/v1/*` request fulfilled by
synthetic fixtures. No backend, database or real receipt is touched.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from playwright.sync_api import Route, sync_playwright

OUT = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:4173"

USER = {
    "id": "u-admin-sintetico",
    "username": "admin",
    "display_name": "Admin Sintético",
    "email": None,
    "role": "admin",
    "is_active": True,
    "preferred_language": "es",
    "preferred_theme": "light",
}

METRICS = {
    "ocr_cer": 0.0312,
    "ocr_wer": 0.084,
    "extraction_accuracy": 0.921,
    "recall_at_k": 0.87,
    "mrr": 0.64,
    "citation_accuracy": 0.95,
}


def run(run_id: str, created_at: str, status: str = "completed") -> dict[str, Any]:
    return {
        "id": run_id,
        "status": status,
        "created_at": created_at,
        "started_at": created_at,
        "finished_at": created_at,
        "summary": METRICS,
    }


RUNS = [
    run("20261207-02", "2026-12-07T15:04:00Z"),
    run("20261207-01", "2026-12-07T09:12:00Z"),
    run("f47ac10b-58cc-4372-a567-0e02b2c3d479", "2026-12-06T18:45:00Z"),
]

SETTINGS = {
    "storage_path": "data/documents",
    "quota_mb": 1024,
    "llm_enabled": False,
    "llm_provider": None,
}

QUOTA = {
    "used_bytes": 0,
    "quota_bytes": 1024 * 1024 * 1024,
    "used_mb": 0,
    "quota_mb": 1024,
    "usage_ratio": 0,
    "alert_threshold": 0.85,
    "blocked": False,
}

BACKUPS = {
    "backups": [
        {
            "filename": "doclenz-backup-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.zip",
            "created_at": "2026-12-06T10:00:00+00:00",
            "size_bytes": 2048,
        }
    ]
}


def fulfill(route: Route, payload: Any, status: int = 200) -> None:
    route.fulfill(
        status=status,
        content_type="application/json",
        body=json.dumps(payload),
    )


def handle_api(route: Route) -> None:
    url = route.request.url
    if "/api/v1/auth/me" in url:
        fulfill(route, USER)
    elif "/api/v1/evals/runs/" in url:
        fulfill(route, RUNS[0])
    elif url.endswith("/api/v1/evals/runs"):
        fulfill(route, {"items": RUNS, "total": len(RUNS)})
    elif url.endswith("/api/v1/settings/system"):
        fulfill(route, SETTINGS)
    elif url.endswith("/api/v1/settings/quota"):
        fulfill(route, QUOTA)
    elif url.endswith("/api/v1/settings/backups"):
        fulfill(route, BACKUPS)
    else:
        fulfill(route, {"detail": "NOT_MOCKED"}, status=404)


def capture_evals(page: Any, theme: str, width: int, height: int) -> None:
    page.set_viewport_size({"width": width, "height": height})
    page.goto(f"{BASE}/evals", wait_until="domcontentloaded")
    page.wait_for_selector(".evals-intro", timeout=20_000)
    page.wait_for_selector(".evals-metric-group", timeout=20_000)
    page.wait_for_selector(".evals-run-id", timeout=20_000)
    page.screenshot(
        path=str(OUT / f"IMP14-T02-evals-{theme}-{width}.png"),
        full_page=True,
    )


def capture_restore(page: Any, theme: str, width: int, height: int) -> None:
    page.set_viewport_size({"width": width, "height": height})
    page.goto(f"{BASE}/settings", wait_until="domcontentloaded")
    page.get_by_role("tab", name="Sistema").click()
    page.wait_for_selector("#settings-restore-backup", timeout=20_000)
    page.select_option("#settings-restore-backup", index=1)
    page.get_by_role("button", name="Restaurar", exact=True).click()
    page.wait_for_selector('[data-testid="restore-overwrite-warning"]', timeout=20_000)
    page.wait_for_timeout(250)
    page.screenshot(path=str(OUT / f"IMP14-T02-restore-dialog-{theme}-{width}.png"))


def main() -> None:
    console_errors: list[str] = []
    page_errors: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for theme in ("light", "dark"):
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            context.add_init_script(
                "window.localStorage.setItem('doclenz.locale', 'es');"
                f"window.localStorage.setItem('doclenz.theme', '{theme}');"
            )
            page = context.new_page()
            page.route("**/api/v1/**", handle_api)
            page.on(
                "console",
                lambda message: console_errors.append(message.text)
                if message.type == "error" and "Failed to load resource" not in message.text
                else None,
            )
            page.on("pageerror", lambda error: page_errors.append(str(error)))

            for width, height in ((1440, 900), (360, 800)):
                capture_evals(page, theme, width, height)
                capture_restore(page, theme, width, height)
            context.close()
        browser.close()

    summary = {
        "console_errors": console_errors,
        "page_errors": page_errors,
        "screenshots": sorted(path.name for path in OUT.glob("IMP14-T02-*.png")),
    }
    (OUT / "IMP14-T02-capture-summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False))
    if console_errors or page_errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
