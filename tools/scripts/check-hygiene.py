"""Check repository content and the Git index for public-hygiene violations."""

# ruff: noqa: N999 -- el nombre del script es una ruta operativa contractual.

from __future__ import annotations

import os
import re
import subprocess
from collections.abc import Iterable, Sequence
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    ".tmp",
    "__pycache__",
    "dist",
    "node_modules",
    ".local",
    "temporary",
}
SKIP_SUFFIXES = {".db", ".sqlite", ".sqlite3", ".pdf", ".png", ".jpg", ".jpeg", ".gif", ".webp"}
SAFE_SYNTHETIC_SNIPPETS: dict[str, tuple[str, ...]] = {
    # Exact upstream code examples only; other paths in these files remain scanned.
    ".agents/skills/ui-ux-pro-max/data/stacks/avalonia.csv": (
        '@""C:' + chr(92) + "Users" + chr(92) + "data" + chr(92) + 'config.json""',
        '"C:' + "/" + 'images/logo.png"',
        chr(47) + "Styles/ButtonStyles.axaml",
        chr(47) + "Assets/tray.ico",
    ),
    ".agents/skills/ui-ux-pro-max/data/stacks/javafx.csv": (
        'file:' + "/" + "Users/me/Desktop/logo.png",
        chr(47) + "views/main.fxml",
        chr(47) + "images/logo.png",
        chr(47) + "views/admin.fxml",
        chr(47) + "css/huge-custom-theme.css",
        chr(47) + "css/app.css",
    ),
    ".agents/skills/ui-ux-pro-max/data/stacks/uno.csv": (
        '"C:' + "/" + 'data"',
    ),
    ".agents/skills/ui-ux-pro-max/data/stacks/wpf.csv": (
        '"C:' + chr(92) + "Resources" + chr(92) + 'icon.png"',
    ),
    # Exact upstream routes/system paths and shebang examples; no file-wide exemptions.
    ".agents/skills/impeccable/scripts/impeccable": (
        "2>" + chr(47) + "dev/null",
        "#!" + chr(47) + "bin/sh",
    ),
    ".agents/skills/ui-ux-pro-max/data/stacks/angular.csv": (
        "navigateByUrl('" + chr(47) + "home')",
    ),
    ".agents/skills/ui-ux-pro-max/data/stacks/flutter.csv": (
        "Navigator.pushNamed(context '" + chr(47) + "home')",
    ),
    ".agents/skills/ui-ux-pro-max/data/stacks/nuxtjs.csv": (
        "clearError({ redirect: '" + chr(47) + "home' })",
    ),
    ".agents/skills/ui-ux-pro-max/data/stacks/laravel.csv": (
        chr(47) + "css/app.css",
        chr(47) + "users/update",
    ),
    ".agents/skills/ui-ux-pro-max/data/stacks/nextjs.csv": (
        chr(47) + "about/page.tsx",
    ),
    ".agents/skills/ui-ux-pro-max/data/stacks/shadcn.csv": (
        chr(47) + "components/ui",
        chr(47) + "components/ui/button",
    ),
    ".agents/skills/ui-ux-pro-max/scripts/core.py": (
        "#!" + chr(47) + "usr/bin/env python3",
    ),
    ".agents/skills/ui-ux-pro-max/scripts/design_system.py": (
        "#!" + chr(47) + "usr/bin/env python3",
        chr(47) + "path/to/project",
    ),
    "frontend/index.html": (
        chr(47) + "src/main.tsx",
    ),
    ".agents/skills/ui-ux-pro-max/scripts/reasoning_contract.py": (
        "#!" + chr(47) + "usr/bin/env python3",
    ),
    ".agents/skills/ui-ux-pro-max/scripts/search.py": (
        "#!" + chr(47) + "usr/bin/env python3",
    ),
    ".agents/skills/ui-ux-pro-max/scripts/validate_data.py": (
        "#!" + chr(47) + "usr/bin/env python3",
        chr(47) + "google/fonts",
    ),
    "tests/unit/test_check_hygiene.py": (
        "2>" + chr(47) + "dev/null",
        "navigateByUrl('" + chr(47) + "home')",
        "Navigator.pushNamed(context '" + chr(47) + "home')",
        "clearError({ redirect: '" + chr(47) + "home' })",
        "#!" + chr(47) + "usr/bin/env python3",
    ),

}

_WINDOWS_PATH = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/](?!/)")
_POSIX_ROOT_PATH = re.compile(
    r"(?<![A-Za-z0-9:./_\\+\-])"
    + chr(47)
    + r"(?![./])(?:[A-Za-z0-9_-]+"
    + chr(47)
    + r"){1,}[A-Za-z0-9_.-]+(?:"
    + chr(47)
    + r"[A-Za-z0-9_.-]+)*"
)
_URL = re.compile(r"\b[A-Za-z][A-Za-z0-9+.-]*://[^\s\"'<>]+")
_API_ROUTE = re.compile(r"(?<![A-Za-z0-9_])/api(?:/v[0-9]+)?(?:/[A-Za-z0-9_.~-]+)*")
_UNC_PATH = re.compile(r"(?<!\S)(?:\\\\|//)[A-Za-z0-9_.-]+[\\/][A-Za-z0-9_.-]+")
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(?:[A-Z0-9]+[_-])?(?:api[_-]?key|access[_-]?token|client[_-]?secret|password|secret|token)"
    r"\b\s*[:=]\s*['\"]?([A-Za-z0-9_./+=-]{20,})"
)
_AWS_KEY = re.compile(r"\bAKIA[A-Z0-9]{16}\b")
_PRIVATE_KEY = re.compile(r"\x2d{5}BEGIN (?:(?:RSA|EC|OPENSSH) )?PRIVATE KEY\x2d{5}")
_UNSAFE_PARTS = {
    ".local",
    ".venv",
    ".tmp",
    "node_modules",
    "temporary",
}


def _normalized_path(path: str | Path) -> str:
    normalized = str(path).replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized


def is_forbidden_git_path(path: str) -> bool:
    """Return whether a path must never be present in the Git index."""
    normalized = _normalized_path(path)
    lower = normalized.lower()
    parts = set(lower.split("/"))
    name = lower.rsplit("/", 1)[-1]

    if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
        return True
    if lower == "data" or lower.startswith("data/"):
        return True
    if parts.intersection(_UNSAFE_PARTS):
        return True
    if name.endswith((".db", ".sqlite", ".sqlite3", ".sqlite-wal", ".sqlite-shm")):
        return True
    return bool(name.endswith((".pem", ".key", ".p12", ".pfx")) or name in {"id_rsa", "id_ed25519"})


def find_forbidden_git_paths(paths: Iterable[str]) -> list[str]:
    """Return prohibited paths from a list of Git-index entries."""
    return sorted(path for path in paths if is_forbidden_git_path(path))


def _content_for_scan(content: str, relative_path: str) -> str:
    normalized = _normalized_path(relative_path)
    if normalized == "docs/architecture/openapi-v1.json":
        # OpenAPI uses local JSON Pointer references, not filesystem paths.
        content = content.replace("#" + chr(47) + "components" + chr(47) + "schemas" + chr(47), "[OpenAPI schema reference]")
    for snippet in SAFE_SYNTHETIC_SNIPPETS.get(normalized, ()):
        content = content.replace(snippet, "[documented synthetic example]")
    return content


def find_content_issues(content: str, relative_path: str) -> list[str]:
    """Return P4 or secret findings without exposing matched values."""
    scanned = _content_for_scan(content, relative_path)
    issues: list[str] = []
    vite_marker = "/" + "@fs" + "/"
    vite_path = re.escape(vite_marker) + r"(?:[A-Za-z]:[\\/]|(?:Users|home|tmp|private|root|mnt)/)"
    if re.search(vite_path, scanned):
        issues.append("Vite filesystem path")
    posix_text = _URL.sub("", scanned)
    posix_text = re.sub(r"<[A-Z_]+>/", "", posix_text)
    posix_text = _API_ROUTE.sub("", posix_text)
    if (
        _WINDOWS_PATH.search(scanned)
        or _POSIX_ROOT_PATH.search(posix_text)
        or _UNC_PATH.search(scanned)
    ):
        issues.append("host path")
    if (
        _SECRET_ASSIGNMENT.search(scanned)
        or _AWS_KEY.search(scanned)
        or _PRIVATE_KEY.search(scanned)
    ):
        issues.append("secret pattern")
    return issues


def _iter_source_files(root: Path) -> Iterable[Path]:
    for current, directories, filenames in os.walk(root):
        current_path = Path(current)
        relative_dir = current_path.relative_to(root)
        directories[:] = [
            directory
            for directory in directories
            if directory not in SKIP_DIRS
            and not (not relative_dir.parts and directory == "data")
        ]
        for filename in filenames:
            candidate = current_path / filename
            if candidate.is_symlink() or candidate.suffix.lower() in SKIP_SUFFIXES:
                continue
            if (
                candidate.name == ".env"
                or (candidate.name.startswith(".env.") and candidate.name != ".env.example")
            ):
                continue
            yield candidate


def _read_text_file(path: Path) -> str | None:
    try:
        raw = path.read_bytes()
        if b"\x00" in raw:
            return None
        return raw.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def scan_repository(root: Path) -> list[str]:
    """Scan text files and indexed Git paths; all returned locations are relative."""
    findings: list[str] = []
    for path in _iter_source_files(root):
        relative = path.relative_to(root).as_posix()
        content = _read_text_file(path)
        if content is None:
            continue
        findings.extend(f"{relative}: {issue}" for issue in find_content_issues(content, relative))

    result = subprocess.run(
        ["git", "ls-files", "--cached", "-z"],
        cwd=root,
        check=False,
        capture_output=True,
    )
    if result.returncode != 0:
        findings.append("Git index: unable to inspect cached paths")
    else:
        indexed = result.stdout.decode("utf-8", errors="replace").split("\0")
        forbidden_paths = find_forbidden_git_paths(filter(None, indexed))
        findings.extend(f"Git index: prohibited path {path}" for path in forbidden_paths)
    return sorted(set(findings))


def main(arguments: Sequence[str] | None = None) -> int:
    del arguments
    findings = scan_repository(PROJECT_ROOT)
    if findings:
        for finding in findings:
            print(f"FAIL: {finding}")
        print(f"check-hygiene: {len(findings)} findings")
        return 1
    print("check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
