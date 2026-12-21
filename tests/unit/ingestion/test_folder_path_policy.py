from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
from app.modules.ingestion.folder_import import (
    BatchBudget,
    ImportLimitExceeded,
    ImportLimits,
    enumerate_candidates,
)
from app.modules.ingestion.path_policy import (
    FolderPathError,
    FolderPathPolicy,
    resolve_import_root,
)
from app.modules.ingestion.schemas import FolderImportReason, FolderImportResponse


def _policy(root: Path) -> FolderPathPolicy:
    return FolderPathPolicy(allowed_roots=(root.resolve(strict=True),))


def _make_directory_link(link: Path, target: Path) -> None:
    """Crea un symlink o, en Windows sin privilegios, una junction equivalente."""
    try:
        link.symlink_to(target, target_is_directory=True)
        return
    except OSError:
        pass
    if os.name == "nt":
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode == 0:
            return
    pytest.skip("no se pueden crear enlaces de directorio en este entorno")


def _remove_directory_link(link: Path) -> None:
    """Elimina el enlace sin tocar el directorio destino (symlink POSIX o junction)."""
    if link.is_symlink():
        link.unlink()
    elif link.is_junction():
        link.rmdir()


def _empty_response() -> FolderImportResponse:
    return FolderImportResponse(
        imported=0, total_found=0, imported_documents=[], skipped=[], failed=[]
    )


def _enumerate(root: Path, *, recursive: bool = False, limits: ImportLimits | None = None):
    response = _empty_response()
    candidates = list(
        enumerate_candidates(
            root=root,
            recursive=recursive,
            response=response,
            budget=BatchBudget(limits or ImportLimits()),
            limits=limits or ImportLimits(),
        )
    )
    return candidates, response


def test_canonical_folder_within_allowlist_is_accepted(tmp_path: Path) -> None:
    folder = tmp_path / "scan"
    folder.mkdir()

    resolved = resolve_import_root(str(folder), _policy(tmp_path))

    assert resolved == folder.resolve(strict=True)


def test_missing_folder_and_plain_file_are_rejected(tmp_path: Path) -> None:
    with pytest.raises(FolderPathError) as missing:
        resolve_import_root(str(tmp_path / "absent"), _policy(tmp_path))
    assert missing.value.code == "FOLDER_NOT_FOUND"

    plain_file = tmp_path / "plain.pdf"
    plain_file.write_bytes(b"x")
    with pytest.raises(FolderPathError) as plain:
        resolve_import_root(str(plain_file), _policy(tmp_path))
    assert plain.value.code == "NOT_A_DIRECTORY"


@pytest.mark.parametrize(
    "raw",
    [
        "\\\\" + "host" + "\\" + "share",
        "\\\\" + "?" + "\\" + "C:" + "\\" + "data",
        "\\\\" + "." + "\\" + "C:" + "\\" + "data",
        "C:relative",
        "C:" + "\\" + "data" + ":" + "stream",
    ],
)
def test_unsupported_path_forms_are_rejected(tmp_path: Path, raw: str) -> None:
    with pytest.raises(FolderPathError) as error:
        resolve_import_root(raw, _policy(tmp_path))

    assert error.value.code == "UNSUPPORTED_PATH_FORM"


def test_path_outside_allowlist_is_rejected(tmp_path: Path) -> None:
    other = tmp_path.parent / ("other-" + tmp_path.name)
    other.mkdir()
    try:
        with pytest.raises(FolderPathError) as error:
            resolve_import_root(str(other), _policy(tmp_path))
        assert error.value.code == "PATH_OUTSIDE_ALLOWED_ROOT"
    finally:
        other.rmdir()


def test_volume_root_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(FolderPathError) as error:
        resolve_import_root(str(Path(tmp_path.anchor)), _policy(tmp_path))

    assert error.value.code == "PROTECTED_PATH"


def test_external_symlink_and_intermediate_link_are_rejected(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    link = allowed / "escape"
    try:
        _make_directory_link(link, outside)
        with pytest.raises(FolderPathError) as direct:
            resolve_import_root(str(link), _policy(tmp_path))
        assert direct.value.code == "SYMLINK_ESCAPE"
        with pytest.raises(FolderPathError) as indirect:
            resolve_import_root(str(link / "nested"), _policy(tmp_path))
        assert indirect.value.code == "SYMLINK_ESCAPE"
    finally:
        if link.is_symlink():
            link.unlink()
        elif link.is_junction():
            link.rmdir()
        outside.rmdir()


def test_enumerator_skips_unsupported_extensions_and_counts_total(tmp_path: Path) -> None:
    root = tmp_path / "scan"
    root.mkdir()
    (root / "a.pdf").write_bytes(b"hello")
    (root / "b.pdf").write_bytes(b"not-a-real-pdf")
    (root / "c.exe").write_bytes(b"binary")

    candidates, response = _enumerate(root)

    assert [candidate.name for candidate in candidates] == ["a.pdf", "b.pdf"]
    assert response.total_found == 3
    assert [(item.name, item.reason) for item in response.skipped] == [
        ("c.exe", FolderImportReason.UNSUPPORTED_EXTENSION)
    ]


def test_non_recursive_ignores_subdirectories(tmp_path: Path) -> None:
    root = tmp_path / "scan"
    root.mkdir()
    (root / "top.pdf").write_bytes(b"top")
    nested = root / "nested"
    nested.mkdir()
    (nested / "deep.pdf").write_bytes(b"deep")

    candidates, response = _enumerate(root)

    assert [candidate.name for candidate in candidates] == ["top.pdf"]
    assert response.total_found == 1


def test_recursive_enforces_maximum_depth(tmp_path: Path) -> None:
    root = tmp_path / "scan"
    root.mkdir()
    current = root
    for level in range(1, 7):
        current = current / f"d{level}"
        current.mkdir()
        (current / f"file{level}.pdf").write_bytes(b"x")

    candidates, response = _enumerate(root, recursive=True, limits=ImportLimits(max_depth=5))

    assert [candidate.name for candidate in candidates] == [
        f"file{level}.pdf" for level in range(1, 6)
    ]
    assert ("d6", FolderImportReason.DEPTH_EXCEEDED) in [
        (item.name, item.reason) for item in response.skipped
    ]


def test_max_files_limit_stops_enumeration_cleanly(tmp_path: Path) -> None:
    root = tmp_path / "scan"
    root.mkdir()
    for index in range(4):
        (root / f"f{index}.pdf").write_bytes(b"x")

    candidates, response = _enumerate(root, limits=ImportLimits(max_files=2))

    assert [candidate.name for candidate in candidates] == ["f0.pdf", "f1.pdf"]
    assert [(item.name, item.reason) for item in response.failed] == [
        ("f2.pdf", FolderImportReason.TOO_MANY_FILES)
    ]


def test_batch_bytes_limit_stops_enumeration_cleanly(tmp_path: Path) -> None:
    root = tmp_path / "scan"
    root.mkdir()
    (root / "a.pdf").write_bytes(b"xxx")
    (root / "b.pdf").write_bytes(b"xxx")

    candidates, response = _enumerate(root, limits=ImportLimits(max_batch_bytes=4))

    assert [candidate.name for candidate in candidates] == ["a.pdf"]
    assert response.failed[0].reason == FolderImportReason.BATCH_TOO_LARGE


def test_internal_symlink_entry_is_allowed(tmp_path: Path) -> None:
    root = tmp_path / "scan"
    root.mkdir()
    real = root / "real"
    real.mkdir()
    (real / "real.pdf").write_bytes(b"x")
    link = root / "linked"
    try:
        _make_directory_link(link, real)
        candidates, response = _enumerate(root, recursive=True)
        assert "real.pdf" in [candidate.name for candidate in candidates]
        assert response.failed == []
    finally:
        _remove_directory_link(link)


def test_external_symlink_entry_is_failed(tmp_path: Path) -> None:
    root = tmp_path / "scan"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.pdf").write_bytes(b"x")
    link = root / "escape"
    try:
        _make_directory_link(link, outside)
        candidates, response = _enumerate(root, recursive=True)
        assert candidates == []
        assert response.failed[0].reason == FolderImportReason.SYMLINK_ESCAPE
    finally:
        _remove_directory_link(link)


def test_time_budget_is_enforced() -> None:
    moments = iter((0.0, 100.0))
    budget = BatchBudget(ImportLimits(batch_timeout_seconds=1.0), now=lambda: next(moments))

    with pytest.raises(ImportLimitExceeded) as error:
        budget.check_time()

    assert error.value.code == FolderImportReason.BATCH_TIME_BUDGET_EXCEEDED
