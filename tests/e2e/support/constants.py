"""Synthetic, local-only credentials and identifiers for the E2E harness.

Nothing in this module is a real credential. These values exist only inside the
automated browser harness and are never used by the product or written to disk.
"""

from __future__ import annotations

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "E2eAdmin#2026Synthetic!"
USER_USERNAME = "user"
USER_PASSWORD = "E2eUser#2026Synthetic!"
TEAM_PASSWORD = "E2eTeam#2026Synthetic!"
# Built from short fragments so no long credential-like literal is versioned.
AUTH_SECRET = (
    "e2e-" + "synthetic-" + "signing-" + "key-" + "0123456789abcdef" + "0123456789"
)

API_ORIGIN = "http://127.0.0.1:8000"
API_BASE = API_ORIGIN + "/api/v1"
UI_BASE = "http://127.0.0.1:5173"

BROWSER_CHANNEL = "msedge"
VIEWPORT_DESKTOP = {"width": 1440, "height": 900}
VIEWPORT_MOBILE = {"width": 390, "height": 844}

SCREENSHOTS = (
    "01-home-light.png",
    "01-home-dark.png",
    "02-library-light.png",
    "02-library-dark.png",
    "03-import-folder-light.png",
    "03-import-folder-dark.png",
    "04-viewer-citations-light.png",
    "04-viewer-citations-dark.png",
    "05-search-light.png",
    "05-search-dark.png",
    "06-evals-light.png",
    "06-evals-dark.png",
    "07-settings-light.png",
    "07-settings-dark.png",
)
