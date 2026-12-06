"""
IMP13-T02 · Pase A — sonda visual reproducible (Playwright + Vite + API mockeada).

Captura el Visor en Claro/Oscuro a 1440x900 y 360x800, mide overflow horizontal
y errores de consola, y guarda PNG en reports/implementation/IMP13/evidence/.
Datos 100 % sintéticos; no usa backend ni rutas absolutas del host.
"""

from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "htt<PROJECT_ROOT>/"
EVIDENCE = Path(__file__).resolve().parent

SVG = """<svg xmlns="htt<PROJECT_ROOT>/" width="900" height="1200" viewBox="0 0 900 1200">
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
    route.fulfill(status=404, content_type="application/json", body='{"detail":"mock"}')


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
                page.goto(f"{BASE}/" + "documents/doc-1", wait_until="networkidle")
                page.get_by_role("heading", name="F001-00000123.pdf").wait_for()

                overflow = page.evaluate(
                    "Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)"
                    " - window.innerWidth"
                )
                cards = page.locator(".receipt-card").count()
                cells = page.locator(".receipt-cell").count()
                prefix = f"IMP13-T02-viewer-{theme}-{width}"
                page.screenshot(path=str(EVIDENCE / f"{prefix}.png"))
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                page.wait_for_timeout(150)
                page.screenshot(path=str(EVIDENCE / f"{prefix}-bottom.png"))
                page.evaluate("window.scrollTo(0, 0)")
                results.append(
                    f"{prefix}: overflow={overflow} cards={cards} cells={cells} "
                    f"theme={page.evaluate('document.documentElement.dataset.theme')}"
                )

                if width == 1440:
                    page.get_by_role("button", name="Editar", exact=True).click()
                    page.locator("#receipt-issuer_ruc").wait_for()
                    edit_overflow = page.evaluate(
                        "Math.max(document.documentElement.scrollWidth,"
                        " document.body.scrollWidth) - window.innerWidth"
                    )
                    edit_prefix = f"IMP13-T02-viewer-{theme}-{width}-edit"
                    page.screenshot(path=str(EVIDENCE / f"{edit_prefix}.png"))
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    page.wait_for_timeout(150)
                    page.screenshot(path=str(EVIDENCE / f"{edit_prefix}-bottom.png"))
                    page.evaluate("window.scrollTo(0, 0)")
                    results.append(
                        f"{edit_prefix}: overflow={edit_overflow} "
                        f"cards={page.locator('.receipt-card').count()} "
                        f"cells={page.locator('.receipt-cell').count()}"
                    )
                context.close()
        browser.close()

    report = [
        "IMP13-T02 · Pase A · sonda visual del Visor (Playwright + Vite + API mockeada)",
        *results,
        f"pageerrors={len(page_errors)} console.errors={len(console_errors)}",
        *(f"pageerror: {error}" for error in page_errors),
        *(f"console.error: {error}" for error in console_errors),
    ]
    (EVIDENCE / "IMP13-T02-ui-probe.txt").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))


if __name__ == "__main__":
    main()
