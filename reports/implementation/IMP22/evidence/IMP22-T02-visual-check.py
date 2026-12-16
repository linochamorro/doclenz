"""IMP22-T02 Designer — revisión visual reproducible (manual, sin engine).

Sirve el build de `frontend/dist` con `vite preview`, intercepta las llamadas a
`api/v1/` con respuestas sintéticas (sin backend real ni datos de host) y mide
`/login` y la vista autenticada de Inicio en Claro/Oscuro, 1366x768, 1440x900
y 360x800. Guarda capturas `IMP22-T02-*.png` y `IMP22-T02-visual-metrics.json`
en esta misma carpeta de evidencias.
"""

from __future__ import annotations

import json
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

EVIDENCE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = Path(__file__).resolve().parents[4]
FRONTEND_DIR = PROJECT_ROOT / "frontend"
PORT = 4173
ORIGIN = f"http://127.0.0.1:{PORT}"

ADMIN = {
    "id": "u-sintetico-1",
    "username": "admin",
    "display_name": "Ana Admin",
    "role": "admin",
    "email": None,
    "is_active": True,
    "preferred_language": "es",
    "preferred_theme": "light",
}

PROFILES = {
    "items": [
        {
            "id": "boleta",
            "name": "Boleta",
            "description": None,
            "rules": [],
            "created_at": "2026-12-16T10:00:00Z",
            "updated_at": "2026-12-16T10:00:00Z",
        },
        {
            "id": "factura",
            "name": "Factura",
            "description": None,
            "rules": [],
            "created_at": "2026-12-16T10:00:00Z",
            "updated_at": "2026-12-16T10:00:00Z",
        },
    ],
    "total": 2,
}

SUMMARY = {
    "total_count": 4,
    "boleta_count": 3,
    "factura_count": 1,
    "totals_by_currency": [{"currency": "PEN", "total": "472.00"}],
    "recent": [
        {
            "id": "r-1",
            "document_id": "doc-sintetico-1",
            "receipt_type": "boleta",
            "receipt_number": "B001-00000123",
            "issuer_name": "Comercial Sintética S.A.C.",
            "issuer_ruc": "20123456789",
            "issue_date": "2026-12-15",
            "total_amount": "118.00",
            "currency": "PEN",
        },
        {
            "id": "r-2",
            "document_id": "doc-sintetico-2",
            "receipt_type": "factura",
            "receipt_number": "F001-00000456",
            "issuer_name": "Servicios de Prueba E.I.R.L.",
            "issuer_ruc": "20987654321",
            "issue_date": "2026-12-14",
            "total_amount": "354.00",
            "currency": "PEN",
        },
    ],
    "generated_at": "2026-12-16T10:00:00Z",
}

SCENARIOS = (
    ("login", "login", "light"),
    ("login", "login", "dark"),
    ("home", "", "light"),
    ("home", "", "dark"),
)
VIEWPORTS = (
    (1366, 768),
    (1440, 900),
    (360, 800),
)


def wait_port(timeout: float = 30.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.4)
            if sock.connect_ex(("127.0.0.1", PORT)) == 0:
                try:
                    with urllib.request.urlopen(ORIGIN, timeout=2) as response:
                        if response.status == 200:
                            return
                except Exception:
                    pass
        time.sleep(0.3)
    raise RuntimeError("vite preview no respondió a tiempo")


def route_api(route, page_kind: str) -> None:
    url = route.request.url
    if "api/v1/" not in url:
        route.continue_()
        return
    tail = url.split("api/v1/", 1)[1].split("?", 1)[0]
    if tail == "health":
        body = {
            "status": "ok",
            "db_backend": "sqlite",
            "llm_enabled": False,
            "version": "1.0.1",
        }
        route.fulfill(status=200, content_type="application/json", body=json.dumps(body))
        return
    if tail == "auth/me":
        if page_kind == "login":
            route.fulfill(
                status=401,
                content_type="application/json",
                body=json.dumps({"error": {"code": "unauthorized"}}),
            )
        else:
            route.fulfill(status=200, content_type="application/json", body=json.dumps(ADMIN))
        return
    if tail == "receipts/summary":
        route.fulfill(status=200, content_type="application/json", body=json.dumps(SUMMARY))
        return
    if tail == "profiles":
        route.fulfill(status=200, content_type="application/json", body=json.dumps(PROFILES))
        return
    route.fulfill(status=200, content_type="application/json", body="{}")


def lum(hex_color: str) -> float:
    channels = [int(hex_color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    values = [
        value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
        for value in channels
    ]
    return 0.2126 * values[0] + 0.7152 * values[1] + 0.0722 * values[2]


def rgb_parts(color: str) -> tuple[int, int, int]:
    match = re.match(r"rgba?\((\d+),\s*(\d+),\s*(\d+)", color)
    if not match:
        return (0, 0, 0)
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def to_hex(rgb: tuple[int, int, int]) -> str:
    return "#" + "".join(f"{value:02X}" for value in rgb)


def contrast(fg: str, bg: str) -> float:
    lighter, darker = sorted((lum(to_hex(rgb_parts(fg))), lum(to_hex(rgb_parts(bg)))), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


MEASURE_JS = """
() => {
  const doc = document.documentElement;
  const body = document.body;
  const footer = document.querySelector('.footer');
  const version = document.querySelector('[data-testid="footer-version"]');
  const versionStyle = getComputedStyle(version);
  const footerStyle = getComputedStyle(footer);
  const footerRect = footer.getBoundingClientRect();
  const versionRect = version.getBoundingClientRect();
  const languageRect = document.querySelector('.language-switch').getBoundingClientRect();
  return {
    innerHeight: window.innerHeight,
    innerWidth: window.innerWidth,
    scrollHeight: Math.max(doc.scrollHeight, body.scrollHeight),
    scrollWidth: Math.max(doc.scrollWidth, body.scrollWidth),
    clientWidth: doc.clientWidth,
    clientHeight: doc.clientHeight,
    footerHeight: Math.round(footerRect.height * 100) / 100,
    footerRectTop: Math.round(footerRect.top * 100) / 100,
    footerRectBottom: Math.round(footerRect.bottom * 100) / 100,
    versionText: version.textContent,
    versionAriaLabel: version.getAttribute('aria-label'),
    versionRectRight: Math.round(versionRect.right * 100) / 100,
    languageRectLeft: Math.round(languageRect.left * 100) / 100,
    languageRectRight: Math.round(languageRect.right * 100) / 100,
    versionColor: versionStyle.color,
    footerBackground: footerStyle.backgroundColor,
    versionFontSize: versionStyle.fontSize,
    versionOverflowWrap: versionStyle.overflowWrap,
    footerFlexWrap: footerStyle.flexWrap,
    footerJustify: footerStyle.justifyContent,
    theme: doc.getAttribute('data-theme'),
    lang: doc.getAttribute('lang'),
    title: document.querySelector('h1, h2')?.textContent ?? '',
    consoleErrors: [],
  };
}
"""


def main() -> int:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    preview = subprocess.Popen(
        [
            "cmd",
            "/c",
            "pnpm",
            "exec",
            "vite",
            "preview",
            "--host",
            "127.0.0.1",
            "--port",
            str(PORT),
            "--strictPort",
        ],
        cwd=str(FRONTEND_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    measurements: list[dict[str, Any]] = []
    console_errors: list[str] = []
    expected_console_noise: list[str] = []
    page_errors: list[str] = []
    try:
        wait_port()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True)
            try:
                for page_kind, route_path, theme in SCENARIOS:
                    for width, height in VIEWPORTS:
                        context = browser.new_context(
                            viewport={"width": width, "height": height},
                            device_scale_factor=1,
                        )
                        context.add_init_script(
                            "window.localStorage.setItem('doclenz.locale', 'es');"
                            f"window.localStorage.setItem('doclenz.theme', '{theme}');"
                        )
                        context.route(
                            "**/*",
                            lambda route, _request, kind=page_kind: route_api(route, kind),
                        )
                        page = context.new_page()
                        info = (page_kind, theme, width, height)

                        def on_console(message, context_info=info):
                            if message.type != "error":
                                return
                            entry = (
                                f"[{context_info[0]}/{context_info[1]}/"
                                f"{context_info[2]}x{context_info[3]}] {message.text}"
                            )
                            if (
                                "Failed to load resource" in message.text
                                and "401" in message.text
                            ):
                                expected_console_noise.append(entry)
                            else:
                                console_errors.append(entry)

                        page.on("console", on_console)
                        page.on("pageerror", lambda error, bucket=page_errors: bucket.append(str(error)))
                        url = f"{ORIGIN}/{route_path}"
                        page.goto(url, wait_until="networkidle")
                        page.wait_for_selector('[data-testid="footer-version"]')
                        if page_kind == "login":
                            page.wait_for_selector("#login-username")
                        else:
                            page.wait_for_selector(".view-header h1")
                        data = page.evaluate(MEASURE_JS)
                        data["contrastVersionOnFooter"] = round(
                            contrast(data["versionColor"], data["footerBackground"]), 2
                        )
                        filename = (
                            f"IMP22-T02-{page_kind}-{theme}-{width}x{height}.png"
                        )
                        page.screenshot(
                            path=str(EVIDENCE_DIR / filename),
                            full_page=True,
                            animations="disabled",
                        )
                        measurements.append(
                            {
                                "scenario": page_kind,
                                "route": "/" + route_path if route_path else "/",
                                "theme": theme,
                                "viewport": f"{width}x{height}",
                                "screenshot": filename,
                                "horizontalOverflowPx": data["scrollWidth"] - data["clientWidth"],
                                "fitsViewport": data["scrollHeight"] <= data["innerHeight"],
                                **{
                                    key: value
                                    for key, value in data.items()
                                    if key != "consoleErrors"
                                },
                            }
                        )
                        context.close()
            finally:
                browser.close()
    finally:
        subprocess.run(
            ["taskkill", "/PID", str(preview.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        try:
            preview.wait(timeout=8)
        except subprocess.TimeoutExpired:
            preview.kill()

    report = {
        "mode": "manual (impeccable engine 0.1.5 no disponible)",
        "synthetic_data": True,
        "build": "frontend/dist (vite preview)",
        "hallazgos": {
            "consoleErrors": len(console_errors),
            "consoleErrorSamples": console_errors[:20],
            "expectedAnonymous401ConsoleNoise": len(expected_console_noise),
            "expectedAnonymous401Samples": expected_console_noise[:8],
            "pageErrors": len(page_errors),
        },
        "mediciones": measurements,
    }
    (EVIDENCE_DIR / "IMP22-T02-visual-metrics.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    failed_fit = [
        item
        for item in measurements
        if item["scenario"] == "login"
        and item["viewport"] in ("1366x768", "1440x900")
        and not item["fitsViewport"]
    ]
    overflow = [item for item in measurements if item["horizontalOverflowPx"] != 0]
    print(
        json.dumps(
            {
                "scenarios": len(measurements),
                "loginNoScrollFailures": len(failed_fit),
                "horizontalOverflows": len(overflow),
                "consoleErrors": len(console_errors),
                "expectedAnonymous401ConsoleNoise": len(expected_console_noise),
                "pageErrors": len(page_errors),
            },
            ensure_ascii=False,
        )
    )
    return 0 if not failed_fit and not overflow and not console_errors and not page_errors else 1


if __name__ == "__main__":
    sys.exit(main())
