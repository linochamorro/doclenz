"""IMP13-T01 (CA-07): allowlist de carpetas de usuario y registro del selector."""

from __future__ import annotations

import os
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest
from app.modules.ingestion import path_policy
from app.modules.ingestion.path_policy import (
    FolderPathError,
    default_folder_policy,
    picked_roots,
    register_picked_root,
    reset_picked_roots,
    resolve_import_root,
)


@pytest.fixture(autouse=True)
def _clean_registry() -> Iterator[None]:
    reset_picked_roots()
    yield
    reset_picked_roots()


def _make_directory_link(link: Path, target: Path) -> None:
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


def _isolate_home(monkeypatch: pytest.MonkeyPatch, home: Path) -> None:
    home.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(path_policy, "_user_home", lambda: home)
    monkeypatch.delenv("DOCLENZ_IMPORT_ALLOWED_ROOTS", raising=False)
    for name in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        monkeypatch.delenv(name, raising=False)


def test_default_policy_adds_existing_user_folders(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    home = tmp_path / "home"
    desktop = home / "Desktop"
    documents = home / "Documents"
    escritorio = home / "Escritorio"
    downloads = home / "Downloads"
    for folder in (desktop, documents, escritorio):
        folder.mkdir(parents=True)
    onedrive = tmp_path / "OneDrive"
    onedrive.mkdir()
    _isolate_home(monkeypatch, home)
    monkeypatch.setenv("OneDrive", str(onedrive))

    policy = default_folder_policy()
    roots = set(policy.allowed_roots)

    assert home.resolve(strict=True) in roots
    assert desktop.resolve(strict=True) in roots
    assert documents.resolve(strict=True) in roots
    assert escritorio.resolve(strict=True) in roots
    assert onedrive.resolve(strict=True) in roots
    assert downloads not in roots


def test_picked_folder_is_authorized_and_then_usable(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    home = tmp_path / "home"
    _isolate_home(monkeypatch, home)
    chosen = tmp_path / "chosen"
    chosen.mkdir()

    resolved = register_picked_root(str(chosen))

    assert resolved == chosen.resolve(strict=True)
    assert picked_roots() == (resolved,)
    policy = default_folder_policy()
    assert policy.contains(resolved)
    assert resolve_import_root(str(chosen), policy) == resolved


def test_picked_root_registry_is_bounded(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    home = tmp_path / "home"
    _isolate_home(monkeypatch, home)
    folders = []
    for index in range(40):
        folder = tmp_path / f"picked-{index:02d}"
        folder.mkdir()
        folders.append(folder)
        register_picked_root(str(folder))

    registered = picked_roots()
    assert len(registered) == 32
    assert folders[0].resolve(strict=True) not in registered
    assert folders[-1].resolve(strict=True) in registered


def test_register_rejects_volume_roots_protected_unc_and_links(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    home = tmp_path / "home"
    _isolate_home(monkeypatch, home)

    with pytest.raises(FolderPathError) as volume:
        register_picked_root(str(Path(tmp_path.anchor)))
    assert volume.value.code == "PROTECTED_PATH"

    protected = tmp_path / "windows"
    protected.mkdir()
    monkeypatch.setenv("SystemRoot", str(protected))
    with pytest.raises(FolderPathError) as system_root:
        register_picked_root(str(protected))
    assert system_root.value.code == "PROTECTED_PATH"
    monkeypatch.delenv("SystemRoot", raising=False)

    with pytest.raises(FolderPathError) as unc:
        register_picked_root("\\\\" + "server" + "\\" + "share")
    assert unc.value.code == "UNSUPPORTED_PATH_FORM"

    plain_file = tmp_path / "plain.pdf"
    plain_file.write_bytes(b"x")
    with pytest.raises(FolderPathError) as not_a_directory:
        register_picked_root(str(plain_file))
    assert not_a_directory.value.code == "NOT_A_DIRECTORY"

    outside = tmp_path / "outside"
    outside.mkdir()
    link = tmp_path / "link"
    try:
        _make_directory_link(link, outside)
        with pytest.raises(FolderPathError) as symlink:
            register_picked_root(str(link))
        assert symlink.value.code == "SYMLINK_ESCAPE"
        assert picked_roots() == ()
    finally:
        if link.is_symlink():
            link.unlink()
        elif link.is_junction():
            link.rmdir()


def test_reset_clears_the_registry(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    home = tmp_path / "home"
    _isolate_home(monkeypatch, home)
    chosen = tmp_path / "chosen"
    chosen.mkdir()
    register_picked_root(str(chosen))

    reset_picked_roots()

    assert picked_roots() == ()
