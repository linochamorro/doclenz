"""IMP13-T01 (CA-07): pick-folder autoriza solo carpetas seguras y usables."""

from __future__ import annotations

import shutil
from pathlib import Path
from uuid import uuid4

import pymupdf
import pytest
from app.modules.ingestion.path_policy import picked_roots, reset_picked_roots
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def _clean_registry():
    reset_picked_roots()
    yield
    reset_picked_roots()


def _local_client(api) -> TestClient:
    return TestClient(api.client.app, client=("127.0.0.1", 50000))


def _pdf() -> bytes:
    document = pymupdf.open()
    document.new_page()
    payload = document.tobytes()
    document.close()
    return payload


def _pick(api, selected: str):
    from app.modules.system import routes as system_routes

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(system_routes, "_native_picker_available", lambda _settings: True)
        patch.setattr(system_routes, "run_native_folder_picker", lambda: selected)
        with _local_client(api) as client:
            return client.post(
                "/api/v1/system/pick-folder", headers=api.auth("admin-test")
            )


def test_selected_folder_outside_the_default_policy_becomes_usable(f02_api) -> None:
    picked = f02_api.folder_root.parent.parent / f"picked-{uuid4().hex}"
    picked.mkdir()
    (picked / "factura.pdf").write_bytes(_pdf())
    try:
        response = _pick(f02_api, str(picked))

        assert response.status_code == 200, response.text
        assert response.json()["folder_path"] == str(picked)
        assert picked.resolve(strict=True) in picked_roots()
        preview = f02_api.client.post(
            "/api/v1/documents/import-folder/preview",
            headers=f02_api.auth("admin-test"),
            json={"folder_path": str(picked)},
        )
        assert preview.status_code == 200, preview.text
        assert preview.json()["supported_count"] == 1
        assert preview.json()["files"] == ["factura.pdf"]
    finally:
        shutil.rmtree(picked, ignore_errors=True)


def test_picker_never_registers_volume_roots_or_protected_directories(
    f02_api, tmp_path
) -> None:
    volume = _pick(f02_api, str(Path(tmp_path.anchor)))

    protected = tmp_path / "windows"
    protected.mkdir()
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("SystemRoot", str(protected))
        system_root = _pick(f02_api, str(protected))

    unc = _pick(f02_api, "\\\\" + "server" + "\\" + "share")

    assert volume.status_code == 200
    assert volume.json()["folder_path"] is None
    assert system_root.status_code == 200
    assert system_root.json()["folder_path"] is None
    assert unc.status_code == 200
    assert unc.json()["folder_path"] is None
    assert picked_roots() == ()
