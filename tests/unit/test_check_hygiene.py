from __future__ import annotations

import importlib.util
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "scripts" / "check-hygiene.py"
_SPEC = importlib.util.spec_from_file_location("check_hygiene", _SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
_HYGIENE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_HYGIENE)
find_content_issues = _HYGIENE.find_content_issues
is_forbidden_git_path = _HYGIENE.is_forbidden_git_path
_PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_detects_windows_absolute_host_path() -> None:
    path = "C:" + chr(92) + "Users" + chr(92) + "person" + chr(92) + "note.txt"
    text = "diagnostic path: " + path

    assert any(
        "host path" in issue
        for issue in find_content_issues(text, "sample.md")
    )


def test_detects_posix_absolute_host_path() -> None:
    text = "diagnostic path: " + "/" + "Users/person/note.txt"

    assert any("host path" in issue for issue in find_content_issues(text, "sample.md"))


def test_detects_posix_absolute_path_under_unlisted_root() -> None:
    path = chr(47) + "srv" + chr(47) + "doclenz" + chr(47) + "private.txt"
    text = "diagnostic path: " + path

    assert any(
        "host path" in issue
        for issue in find_content_issues(text, "sample.md")
    )


def test_detects_posix_absolute_path_under_custom_mount_root() -> None:
    path = chr(47) + "custom_mount" + chr(47) + "private" + chr(47) + "doc.txt"
    text = "diagnostic path: " + path

    assert any("host path" in issue for issue in find_content_issues(text, "sample.md"))


def test_detects_vite_fs_path() -> None:
    text = (
        "served asset: "
        + "/"
        + "@fs"
        + "/"
        + "C:"
        + chr(92)
        + "workspace"
        + chr(92)
        + "src"
        + chr(92)
        + "App.tsx"
    )

    assert any("Vite filesystem" in issue for issue in find_content_issues(text, "sample.md"))


def test_detects_secret_assignment() -> None:
    token = "sk" + "-" + ("A" * 32)
    text = "OPENAI_API_KEY=" + token

    assert any("secret" in issue for issue in find_content_issues(text, "sample.env"))


def test_detects_private_key_material() -> None:
    marker = "-----" + "BEGIN " + "PRIVATE KEY" + "-----"

    assert any("secret" in issue for issue in find_content_issues(marker, "key.txt"))


def test_identifies_prohibited_git_paths_and_keeps_template_allowed() -> None:
    assert is_forbidden_git_path(".env")
    assert is_forbidden_git_path(".env.local")
    assert is_forbidden_git_path("backend/.venv/pyvenv.cfg")
    assert is_forbidden_git_path("backend/.tmp/tool-cache.txt")
    assert is_forbidden_git_path("data/documents/example.pdf")
    assert not is_forbidden_git_path(
        ".agents/skills/ui-ux-pro-max/data/stacks/example.csv"
    )
    assert not is_forbidden_git_path(".env.example")


def test_dot_tmp_directory_is_ignored_by_git() -> None:
    gitignore = (_PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")

    assert ".tmp/" in gitignore


def test_urls_and_api_routes_are_not_host_paths() -> None:
    text = "Docs: https://example.test/api/v1/health; route /api/v1/health"

    assert find_content_issues(text, "sample.md") == []


def test_exact_upstream_route_and_system_path_examples_are_allowed() -> None:
    examples = {
        ".agents/skills/impeccable/scripts/impeccable": "2>/dev/null",
        ".agents/skills/ui-ux-pro-max/data/stacks/angular.csv": "navigateByUrl('/home')",
        ".agents/skills/ui-ux-pro-max/data/stacks/flutter.csv": (
            "Navigator.pushNamed(context '/home')"
        ),
        ".agents/skills/ui-ux-pro-max/data/stacks/nuxtjs.csv": "clearError({ redirect: '/home' })",
        ".agents/skills/ui-ux-pro-max/scripts/core.py": "#!/usr/bin/env python3",
        ".agents/skills/ui-ux-pro-max/scripts/design_system.py": "#!/usr/bin/env python3",
        ".agents/skills/ui-ux-pro-max/scripts/reasoning_contract.py": "#!/usr/bin/env python3",
        ".agents/skills/ui-ux-pro-max/scripts/search.py": "#!/usr/bin/env python3",
        ".agents/skills/ui-ux-pro-max/scripts/validate_data.py": "#!/usr/bin/env python3",
    }

    for path, snippet in examples.items():
        assert find_content_issues(snippet, path) == []


def test_relative_parent_path_to_etc_is_not_absolute_host_path() -> None:
    text = 'The slug cannot leave its parent: "../../etc".'

    assert find_content_issues(text, ".agents/skills/ui-ux-pro-max/scripts/design_system.py") == []


def test_allows_only_exact_upstream_synthetic_path_snippets() -> None:
    exact_sample = (
        "@"
        + '""'
        + "C:"
        + chr(92)
        + 'Users'
        + chr(92)
        + 'data'
        + chr(92)
        + 'config.json'
        + '""'
    )
    line = '"' + exact_sample + '"'

    assert find_content_issues(line, ".agents/skills/ui-ux-pro-max/data/stacks/avalonia.csv") == []
    unexpected = "D:" + chr(92) + "Users" + chr(92) + "person" + chr(92) + "private.txt"
    assert any(
        "host path" in issue
        for issue in find_content_issues(
            line + ";" + unexpected,
            ".agents/skills/ui-ux-pro-max/data/stacks/avalonia.csv",
        )
    )


def test_openapi_json_pointer_is_not_a_host_path() -> None:
    pointer = "#" + chr(47) + "components" + chr(47) + "schemas" + chr(47) + "Example"
    assert (
        find_content_issues(
            '{"$ref": ' + repr(pointer) + "}",
            "docs/architecture/openapi-v1.json",
        )
        == []
    )

