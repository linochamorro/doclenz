"""
IMP13-T02 · Pase B — sonda visual reproducible (Playwright + Vite + API mockeada).

Regenera la captura dañada del Visor en Oscuro 1440 edición y añade capturas de
Respaldo/Recuperación en Claro/Oscuro a 1440 y 360. Mide overflow y consola.
Datos 100 % sintéticos; no usa backend ni rutas absolutas del host.
"""

from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5173"
EVIDENCE = Path(__file__).resolve().parent
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="900" height="1200" viewBox="0 0 900 1200">
<rect width="900" height="1200" fill="#ffffff"/>
<rect x="40" y="40" width="820" height="1120" fill="none" stroke="#334155" stroke-width="2"/>
<text x="70" y="110" font-family="Arial" font-size="34" fill="#0f172a">FACTURA ELECTRÓNICA</text>
<text x="70" y="150" font-family="Arial" font-size="20" fill="#334155">F001-00000123</text>
<text x="70" y="210" font-family="Arial" font-size="18" fill="#0f172a">Nexo Sintético S.A.C. · RUC 20123456789</text>
<text x="70" y="245" font-family="Arial" font-size="16" fill="#475569">Av. Los Próceres de la Independencia 1234, Lima</text>
<text x="70" y="300" font-family="Arial" font-size="16" fill="#0f172a">Cliente: Cliente Sintético · DNI 12345678</text>
<line x1="70" y1="340" x2="830" y2="340" stroke="#cbd5e1"/>
<text x="70" y="390" font-family="Arial" font-size="16" fill="#0f172a">Cant.  Descripción                                   V. Unit.     Total</text>
<text x="70" y="430" font-family="Arial" font-size="15" fill="#334155">1      Servicio de mantenimiento preventivo          100.00      100.00</text>
<text x="70" y="470" font-family="Arial" font-size="15" fill="#334155">       de equipos de cómputo (incluye repuestos)</text>
<line x1="70" y1="510" x2="830" y2="510" stroke="#cbd5e1"/>
<text x="600" y="560" font-family="Arial" font-size="16" fill="#0f172a">Subtotal      100.00</text>
<text x="600" y="595" font-family="Arial" font-size="16" fill="#0f172a">IGV (18.00)    18.00</text>
<text x="600" y="630" font-family="Arial" font-size="18" fill="#0f172a">Total         118.00</text>
</svg>"""

RECEIPT = {
    "receipt_type": "factura",
    "series": "F001",
    "correlative": "00000123",
    "receipt_number": "F001-00000123",
    "issue_date": "2026-12-01",
    "issue_time": "10:30",
    "due_date": None,
    "currency": "PEN",
    "payment_method": "Contado",
    "issuer_ruc": "20123456789",
    "issuer_name": "Nexo Sintético S.A.C.",
    "issuer_address": (
        "Av. Los Próceres de la Independencia 1234, Urbanización Santa Beatriz, Lima"
    ),
    "customer_doc_type": "DNI",
    "customer_doc_number": "12345678",
    "customer_name": "Cliente Sintético",
    "customer_address": "Jr. Las Begonias 456, Interior 12B, Distrito de San Isidro, Lima 15046",
    "subtotal": "100.00",
    "tax_igv": "18.00",
    "discount_amount": "0.00",
    "other_charges": "0.00",
    "total_amount": "118.00",
    "validation_warnings_json": [],
    "is_manually_edited": False,
    "items": [
        {
            "line_number": 1,
            "quantity": "1",
            "unit": "UND",
            "description": (
                "Servicio de mantenimiento preventivo de equipos de cómputo, "
                "incluye repuestos"
            ),
            "unit_price": "100.00",
            "line_total": "100.00",
        }
    ],
}

DETAIL = {
    "id": "doc-1",
    "title": "F001-00000123.pdf",
    "original_filename": "F001-00000123.pdf",
    "mime_type": "application/pdf",
    "document_date": "2026-12-01",
    "status": "ready",
    "page_count": 1,
    "uploaded_by": "u-admin",
    "created_at": "2026-12-01T10:00:00Z",
    "review_status": "confirmed",
    "pages": [{"page_number": 1, "text": "Página sintética.", "image_url": None}],
    "chunks": [],
    "fields": [],
    "receipt": RECEIPT,
}

USER = {"id": "u-admin", "username": "lino", "role": "admin", "is_active": True}

SETTINGS = {
    "storage_path": "data/documents",
    "quota_mb": 1024,
    "semantic_enabled": False,
    "llm_enabled": False,
    "llm_provider": "disabled",
    "used_bytes": 0,
    "quota_bytes": 1073741824,
    "usage_ratio": 0.0,
    "warning_active": False,
    "disk_free_bytes": 2147483648,
}

QUOTA = {
    "used_bytes": 0,
    "quota_bytes": 1073741824,
    "used_mb": 0,
    "quota_mb": 1024,
    "usage_ratio": 0.0,
    "alert_threshold": 0.85,
    "blocked": False,
}

BACKUPS = {
    "backups": [
        {
            "filename": "doclenz-backup-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.zip",
            "created_at": "2026-12-06T10:00:00+00:00",
            "size_bytes": 5242880,
        },
        {
            "filename": "doclenz-backup-bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb.zip",
            "created_at": "2026-12-05T09:30:00+00:00",
            "size_bytes": 4194304,
        },
        {
            "filename": "doclenz-backup-cccccccccccccccccccccccccccccccc.zip",
            "created_at": "2026-12-04T18:15:00+00:00",
            "size_bytes": 3145728,
        },
    ]
}


def handle_api(route) -> None:
    url = route.request.url
    if url.endswith("/" + "auth/me"):
        route.fulfill(status=200, content_type="application/json", body=json.dumps(USER))
        return
    if "/" + "documents/doc-1/preview" in url:
        route.fulfill(status=200, content_type="image/svg+xml", body=SVG)
        return
    if url.rstrip("/").endswith("/" + "documents/doc-1"):
        route.fulfill(status=200, content_type="application/json", body=json.dumps(DETAIL))
        return
    if url.rstrip("/").endswith("/" + "settings/system"):
        route.fulfill(status=200, content_type="application/json", body=json.dumps(SETTINGS))
        return
    if url.rstrip("/").endswith("/" + "settings/quota"):
        route.fulfill(status=200, content_type="application/json", body=json.dumps(QUOTA))
        return
    if url.rstrip("/").endswith("/" + "settings/backups"):
        route.fulfill(status=200, content_type="application/json", body=json.dumps(BACKUPS))
        return
    route.fulfill(status=404, content_type="application/json", body='{"detail":"mock"}')


def overflow(page) -> int:
    return page.evaluate(
        "Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)"
        " - window.innerWidth"
    )


def main() -> None:
    results: list[str] = []
    page_errors: list[str] = []
    console_errors: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for theme in ("light", "dark"):
            for width, height in ((1440, 900), (360, 800)):
                context = browser.new_context(viewport={"width": width, "height": height})
                context.add_init_script(
                    f"localStorage.setItem('doclenz.theme', '{theme}');"
                    "localStorage.setItem('doclenz.locale', 'es');"
                )
                page = context.new_page()
                page.on("pageerror", lambda error: page_errors.append(str(error)))
                page.on(
                    "console",
                    lambda message: console_errors.append(message.text)
                    if message.type == "error"
                    else None,
                )
                page.route("**/api/v1/**", handle_api)
                page.goto(f"{BASE}/" + "settings", wait_until="networkidle")
                page.get_by_role("tab", name="Sistema").click()
                page.get_by_role("heading", name="Respaldo", exact=True).wait_for()

                page.locator("#settings-backup-heading").scroll_into_view_if_needed()
                page.wait_for_timeout(150)
                backup_prefix = f"IMP13-T02-settings-backup-{theme}-{width}"
                backup_overflow = overflow(page)
                page.screenshot(path=str(EVIDENCE / f"{backup_prefix}.png"))

                page.locator("#settings-restore-heading").scroll_into_view_if_needed()
                page.wait_for_timeout(150)
                restore_prefix = f"IMP13-T02-settings-restore-{theme}-{width}"
                restore_overflow = overflow(page)
                page.screenshot(path=str(EVIDENCE / f"{restore_prefix}.png"))

                results.append(
                    f"{backup_prefix}: overflow={backup_overflow} "
                    f"rows={page.locator('.backup-row').count()}"
                )
                results.append(
                    f"{restore_prefix}: overflow={restore_overflow} "
                    f"restoreSection={page.locator('[data-testid=settings-restore-section]').count()}"
                )
                context.close()

        # Regenera la captura dañada del Visor Oscuro 1440 en edición.
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        context.add_init_script(
            "localStorage.setItem('doclenz.theme', 'dark');"
            "localStorage.setItem('doclenz.locale', 'es');"
        )
        page = context.new_page()
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        page.on(
            "console",
            lambda message: console_errors.append(message.text)
            if message.type == "error"
            else None,
        )
        page.route("**/api/v1/**", handle_api)
        page.goto(f"{BASE}/" + "documents/doc-1", wait_until="networkidle")
        page.get_by_role("heading", name="F001-00000123.pdf").wait_for()
        page.get_by_role("button", name="Editar", exact=True).click()
        page.locator("#receipt-issuer_ruc").wait_for()
        page.evaluate("window.scrollTo(0, 0)")
        viewer_path = EVIDENCE / "IMP13-T02-viewer-dark-1440-edit.png"
        page.screenshot(path=str(viewer_path))
        viewer_overflow = overflow(page)
        context.close()
        browser.close()

    signature_ok = viewer_path.read_bytes()[:8] == PNG_SIGNATURE
    results.append(
        f"IMP13-T02-viewer-dark-1440-edit: overflow={viewer_overflow} "
        f"png_signature={'OK' if signature_ok else 'BAD'}"
    )

    report = [
        "IMP13-T02 · Pase B · sonda visual Respaldo/Recuperación (Playwright + Vite + API mockeada)",
        *results,
        f"pageerrors={len(page_errors)} console.errors={len(console_errors)}",
        *(f"pageerror: {error}" for error in page_errors),
        *(f"console.error: {error}" for error in console_errors),
    ]
    (EVIDENCE / "IMP13-T02-paseb-ui-probe.txt").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))
    if not signature_ok:
        raise SystemExit("La captura regenerada no es un PNG válido")


if __name__ == "__main__":
    main()
