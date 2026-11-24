from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

from sqlalchemy import select

from app.adapters.db.models import Document, SystemSettings


def _admin_headers(f02_api) -> dict[str, str]:
    return f02_api.auth("admin-test")


def _user_headers(f02_api) -> dict[str, str]:
    return f02_api.auth("user-test")


def test_admin_reads_live_system_storage_metrics(f02_api) -> None:
    response = f02_api.client.get("/api/v1/settings/system", headers=_admin_headers(f02_api))

    assert response.status_code == 200
    body = response.json()
    assert body["quota_mb"] == 2048
    assert body["used_bytes"] == 0
    assert body["warning_active"] is False
    assert body["disk_free_bytes"] > body["reserve_bytes"]


def test_user_cannot_read_or_mutate_system_settings(f02_api) -> None:
    headers = _user_headers(f02_api)

    assert f02_api.client.get("/api/v1/settings/system", headers=headers).status_code == 403
    assert (
        f02_api.client.patch(
            "/api/v1/settings/system",
            headers=headers,
            json={"quota_mb": 4096},
        ).status_code
        == 403
    )
    assert f02_api.client.post("/api/v1/settings/backup", headers=headers).status_code == 403


def test_admin_patch_rejects_quota_below_minimum(f02_api) -> None:
    response = f02_api.client.patch(
        "/api/v1/settings/system",
        headers=_admin_headers(f02_api),
        json={"quota_mb": 511},
    )

    assert response.status_code == 422
    with f02_api.sessions() as session:
        quota_bytes = session.scalar(select(SystemSettings.quota_bytes))
    assert quota_bytes == 2048 * 1024**2


def test_admin_patch_updates_quota_and_valid_storage_path(f02_api) -> None:
    new_root = f02_api.storage_root.parent / "selected-storage"
    response = f02_api.client.patch(
        "/api/v1/settings/system",
        headers=_admin_headers(f02_api),
        json={"quota_mb": 1024, "storage_path": str(new_root)},
    )

    assert response.status_code == 200
    assert response.json()["quota_mb"] == 1024
    assert Path(response.json()["storage_path"]) == new_root
    assert new_root.is_dir()


def test_admin_patch_rejects_storage_root_traversal(f02_api) -> None:
    response = f02_api.client.patch(
        "/api/v1/settings/system",
        headers=_admin_headers(f02_api),
        json={"storage_path": "../outside"},
    )

    assert response.status_code == 422
    assert "outside" not in response.text


def test_storage_path_change_requires_existing_objects_to_be_present(f02_api) -> None:
    source = f02_api.storage_root / "document-1.pdf"
    source.parent.mkdir(parents=True, exist_ok=True)
    content = b"synthetic document"
    source.write_bytes(content)
    document = Document(
        id="document-1",
        profile_id="factura",
        uploaded_by="admin-test",
        title="Synthetic",
        original_filename="invoice.pdf",
        mime_type="application/pdf",
        detected_format="pdf",
        size_bytes=len(content),
        sha256=hashlib.sha256(content).hexdigest(),
        storage_rel_path="document-1.pdf",
    )
    with f02_api.sessions.begin() as session:
        session.add(document)

    new_root = f02_api.storage_root.parent / "uncopied-storage"
    response = f02_api.client.patch(
        "/api/v1/settings/system",
        headers=_admin_headers(f02_api),
        json={"storage_path": str(new_root)},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "STORAGE_PATH_CHANGE_REQUIRES_COPY"


def test_admin_backup_retains_sanitized_zip_with_verified_object_manifest(
    f02_api,
) -> None:
    content = b"synthetic document body"
    f02_api.storage_root.mkdir(parents=True, exist_ok=True)
    (f02_api.storage_root / "document-1.pdf").write_bytes(content)
    with f02_api.sessions.begin() as session:
        session.add(
            Document(
                id="document-1",
                profile_id="factura",
                uploaded_by="admin-test",
                title="Synthetic",
                original_filename="invoice.pdf",
                mime_type="application/pdf",
                detected_format="pdf",
                size_bytes=len(content),
                sha256=hashlib.sha256(content).hexdigest(),
                storage_rel_path="document-1.pdf",
            )
        )

    response = f02_api.client.post("/api/v1/settings/backup", headers=_admin_headers(f02_api))

    assert response.status_code == 200
    body = response.json()
    assert body["integrity_verified"] is True
    assert body["objects_checked"] == 1
    assert body["artifact_name"].endswith(".zip")
    assert str(f02_api.storage_root) not in response.text
    archive_path = f02_api.storage_root / ".backups" / body["artifact_name"]
    assert archive_path.is_file()
    with zipfile.ZipFile(archive_path) as archive:
        metadata = json.loads(archive.read("metadata.json"))
        manifest = json.loads(archive.read("manifest.json"))
    assert "password_hash" not in json.dumps(metadata)
    assert str(f02_api.storage_root) not in json.dumps(metadata)
    assert manifest["objects"] == [
        {
            "object_key": "document-1.pdf",
            "sha256": hashlib.sha256(content).hexdigest(),
            "size_bytes": len(content),
        }
    ]


def test_admin_backup_fails_when_object_integrity_is_broken(f02_api) -> None:
    f02_api.storage_root.mkdir(parents=True, exist_ok=True)
    (f02_api.storage_root / "document-1.pdf").write_bytes(b"tampered")
    with f02_api.sessions.begin() as session:
        session.add(
            Document(
                id="document-1",
                profile_id="factura",
                uploaded_by="admin-test",
                title="Synthetic",
                original_filename="invoice.pdf",
                mime_type="application/pdf",
                detected_format="pdf",
                size_bytes=9,
                sha256=hashlib.sha256(b"expected").hexdigest(),
                storage_rel_path="document-1.pdf",
            )
        )

    response = f02_api.client.post("/api/v1/settings/backup", headers=_admin_headers(f02_api))

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "BACKUP_INTEGRITY_FAILED"
    assert not (f02_api.storage_root / ".backups").exists()
