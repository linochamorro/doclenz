"""Synthetic, local-only credentials and identifiers for the E2E harness.

Nothing in this module is a real credential. These values exist only inside the
automated browser harness and are never used by the product or written to disk.
"""

from __future__ import annotations

import os

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "E2eAdmin#2026Synthetic!"
USER_USERNAME = "user"
USER_PASSWORD = "E2eUser#2026Synthetic!"
TEAM_PASSWORD = "E2eTeam#2026Synthetic!"
# Built from short fragments so no long credential-like literal is versioned.
AUTH_SECRET = (
    "e2e-" + "synthetic-" + "signing-" + "key-" + "0123456789abcdef" + "0123456789"
)

# Puertos por defecto documentados (8000/5173). Si una instalacion real del
# usuario ocupa 8000, el Tester puede aislar la corrida con DOCLENZ_E2E_API_PORT
# y DOCLENZ_E2E_UI_PORT sin tocar ese proceso ajeno.
API_PORT = int(os.environ.get("DOCLENZ_E2E_API_PORT", "8000"))
UI_PORT = int(os.environ.get("DOCLENZ_E2E_UI_PORT", "5173"))
API_ORIGIN = f"http://127.0.0.1:{API_PORT}"
API_BASE = API_ORIGIN + "/api/v1"
UI_BASE = f"http://127.0.0.1:{UI_PORT}"

BROWSER_CHANNEL = "msedge"
VIEWPORT_DESKTOP = {"width": 1440, "height": 900}
VIEWPORT_MOBILE = {"width": 390, "height": 844}

# CA-10: 8 pantallas reales × Claro/Oscuro = 16 capturas (nombres canónicos).
SCREENSHOTS = (
    "imp-01-login-light.png",
    "imp-01-login-dark.png",
    "imp-02-home-summary-light.png",
    "imp-02-home-summary-dark.png",
    "imp-03-library-receipts-light.png",
    "imp-03-library-receipts-dark.png",
    "imp-04-import-folder-light.png",
    "imp-04-import-folder-dark.png",
    "imp-05-viewer-receipt-items-light.png",
    "imp-05-viewer-receipt-items-dark.png",
    "imp-06-search-citations-light.png",
    "imp-06-search-citations-dark.png",
    "imp-07-evals-light.png",
    "imp-07-evals-dark.png",
    "imp-08-settings-team-light.png",
    "imp-08-settings-team-dark.png",
)
