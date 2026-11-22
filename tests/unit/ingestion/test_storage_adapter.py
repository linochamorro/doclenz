from __future__ import annotations

import threading
from pathlib import Path

import pytest

from app.adapters.storage.local_quota import (
    MIN_QUOTA_BYTES,
    RESERVE_BYTES,
    DiskReserveProtected,
    LocalQuotaStorageAdapter,
    StoragePathError,
    StorageQuotaExceeded,
)


def _disk_usage(free_bytes: int):
    return lambda _: type("Usage", (), {"free": free_bytes})()


def test_store_read_delete_are_confined_and_round_trip(storage_root: Path) -> None:
    storage = LocalQuotaStorageAdapter(storage_root, quota_bytes=MIN_QUOTA_BYTES)

    stored = storage.store(b"document", "text/plain", "object-1.txt")

    assert stored.object_key == "object-1.txt"
    assert stored.size_bytes == 8
    assert storage.read("object-1.txt") == b"document"
    assert storage.delete("object-1.txt") is True
    assert storage.delete("object-1.txt") is False
    assert list(storage_root.iterdir()) == []


@pytest.mark.parametrize(
    "object_key",
    [
        "../outside.txt",
        "nested/file.txt",
        "..",
        ".",
        "C:" + chr(92) + "outside.txt",
        chr(92) * 2 + "server" + chr(92) + "share" + chr(92) + "x",
    ],
)
def test_rejects_unsafe_object_keys(storage_root: Path, object_key: str) -> None:
    storage = LocalQuotaStorageAdapter(storage_root, quota_bytes=MIN_QUOTA_BYTES)

    with pytest.raises(StoragePathError):
        storage.store(b"x", "text/plain", object_key)


def test_rejects_object_symlink_escape(storage_root: Path) -> None:
    storage = LocalQuotaStorageAdapter(storage_root, quota_bytes=MIN_QUOTA_BYTES)
    outside = storage_root.parent / f"outside-{storage_root.name}"
    outside.mkdir()
    link = storage_root / "linked.txt"
    try:
        try:
            link.symlink_to(outside / "payload.txt")
        except OSError as error:
            pytest.skip(
                f"El sistema no permite crear symlinks en este entorno: {type(error).__name__}"
            )
        with pytest.raises(StoragePathError):
            storage.read("linked.txt")
        with pytest.raises(StoragePathError):
            storage.delete("linked.txt")
        assert list(outside.iterdir()) == []
    finally:
        if link.is_symlink():
            link.unlink()
        outside.rmdir()


def test_rejects_symlink_as_configured_root(storage_root: Path) -> None:
    target = storage_root.parent / f"root-target-{storage_root.name}"
    target.mkdir()
    root_link = storage_root.parent / f"root-link-{storage_root.name}"
    try:
        try:
            root_link.symlink_to(target, target_is_directory=True)
        except OSError as error:
            pytest.skip(
                f"El sistema no permite crear symlinks en este entorno: {type(error).__name__}"
            )
        with pytest.raises(StoragePathError):
            LocalQuotaStorageAdapter(root_link, quota_bytes=MIN_QUOTA_BYTES)
    finally:
        if root_link.is_symlink():
            root_link.unlink()
        target.rmdir()


def test_quota_minimum_is_enforced(storage_root: Path) -> None:
    with pytest.raises(ValueError):
        LocalQuotaStorageAdapter(storage_root, quota_bytes=MIN_QUOTA_BYTES - 1)


def test_warning_activates_at_exactly_85_percent(storage_root: Path) -> None:
    quota = MIN_QUOTA_BYTES
    warning_threshold = (quota * 85 + 99) // 100
    base_usage = warning_threshold - 1

    def used_bytes() -> int:
        return base_usage + sum(path.stat().st_size for path in storage_root.iterdir())

    storage = LocalQuotaStorageAdapter(
        storage_root,
        quota_bytes=quota,
        reserve_bytes=0,
        used_bytes_provider=used_bytes,
    )
    assert storage.metrics().warning_active is False
    storage.store(b"x", "text/plain", "threshold.txt")
    assert storage.metrics().warning_active is True
    assert storage.metrics().usage_ratio == pytest.approx(0.85)


def test_quota_rejects_write_that_would_exceed_100_percent(storage_root: Path) -> None:
    storage = LocalQuotaStorageAdapter(
        storage_root,
        quota_bytes=MIN_QUOTA_BYTES,
        reserve_bytes=0,
        used_bytes_provider=lambda: MIN_QUOTA_BYTES,
    )

    with pytest.raises(StorageQuotaExceeded):
        storage.store(b"y", "text/plain", "overflow.txt")


def test_exact_100_percent_is_full_but_does_not_overflow(storage_root: Path) -> None:
    storage = LocalQuotaStorageAdapter(
        storage_root,
        quota_bytes=MIN_QUOTA_BYTES,
        reserve_bytes=0,
        used_bytes_provider=lambda: MIN_QUOTA_BYTES,
    )

    assert storage.metrics().usage_ratio == 1
    with pytest.raises(StorageQuotaExceeded):
        storage.store(b"", "text/plain", "empty.txt")


def test_disk_reserve_is_checked_against_target_volume(storage_root: Path) -> None:
    storage = LocalQuotaStorageAdapter(
        storage_root,
        quota_bytes=MIN_QUOTA_BYTES,
        reserve_bytes=RESERVE_BYTES,
        disk_usage=_disk_usage(RESERVE_BYTES + 1),
    )

    with pytest.raises(DiskReserveProtected):
        storage.store(b"x" * 2, "text/plain", "too-large-for-reserve.txt")


def test_space_measurement_errors_fail_closed(storage_root: Path) -> None:
    def fail(_path: Path):
        raise OSError("measurement unavailable")

    storage = LocalQuotaStorageAdapter(
        storage_root,
        quota_bytes=MIN_QUOTA_BYTES,
        reserve_bytes=RESERVE_BYTES,
        disk_usage=fail,
    )

    with pytest.raises(DiskReserveProtected):
        storage.store(b"x", "text/plain", "blocked.txt")


def test_concurrent_stores_do_not_overbook_shared_quota(storage_root: Path) -> None:
    barrier = threading.Barrier(3)
    outcomes: list[str] = []

    def used_bytes() -> int:
        return MIN_QUOTA_BYTES - 6 + sum(path.stat().st_size for path in storage_root.iterdir())

    storages = [
        LocalQuotaStorageAdapter(
            storage_root,
            quota_bytes=MIN_QUOTA_BYTES,
            reserve_bytes=0,
            used_bytes_provider=used_bytes,
        ),
        LocalQuotaStorageAdapter(
            storage_root,
            quota_bytes=MIN_QUOTA_BYTES,
            reserve_bytes=0,
            used_bytes_provider=used_bytes,
        ),
    ]

    def store(index: int) -> None:
        barrier.wait()
        try:
            storages[index].store(b"x" * 6, "text/plain", f"object-{index}.txt")
            outcomes.append("stored")
        except StorageQuotaExceeded:
            outcomes.append("quota")

    workers = [threading.Thread(target=store, args=(index,)) for index in range(2)]
    for worker in workers:
        worker.start()
    barrier.wait()
    for worker in workers:
        worker.join()

    assert sorted(outcomes) == ["quota", "stored"]
    assert sum(path.stat().st_size for path in storage_root.iterdir()) == 6


def test_failed_write_removes_partial_and_releases_quota(storage_root: Path, monkeypatch) -> None:
    storage = LocalQuotaStorageAdapter(
        storage_root,
        quota_bytes=MIN_QUOTA_BYTES,
        reserve_bytes=0,
    )

    def fail_after_temp_is_created(_temp_path: Path, _content: bytes) -> None:
        _temp_path.write_bytes(b"partial")
        raise OSError("simulated write failure")

    monkeypatch.setattr(storage, "_write_staged_file", fail_after_temp_is_created)
    with pytest.raises(OSError):
        storage.store(b"x" * 10, "text/plain", "failed.txt")

    assert list(storage_root.iterdir()) == []


def test_iter_read_does_not_hold_quota_lock_while_consumer_is_paused(
    storage_root: Path,
) -> None:
    storage = LocalQuotaStorageAdapter(
        storage_root,
        quota_bytes=MIN_QUOTA_BYTES,
        reserve_bytes=0,
    )
    storage.store(b"first-second", "text/plain", "slow-download.txt")
    iterator = storage.iter_read("slow-download.txt", chunk_bytes=5)
    assert next(iterator) == b"first"

    metrics_completed = threading.Event()
    worker = threading.Thread(target=lambda: (storage.metrics(), metrics_completed.set()))
    worker.start()
    try:
        assert metrics_completed.wait(timeout=2)
    finally:
        worker.join(timeout=2)
        iterator.close()

    assert not worker.is_alive()


def test_incoming_reservations_account_for_pending_bytes_and_release(
    storage_root: Path,
) -> None:
    storage = LocalQuotaStorageAdapter(
        storage_root,
        quota_bytes=MIN_QUOTA_BYTES,
        reserve_bytes=0,
        used_bytes_provider=lambda: MIN_QUOTA_BYTES - 5,
    )
    storage.reserve_incoming_bytes("first-upload", 3)
    with pytest.raises(StorageQuotaExceeded):
        storage.reserve_incoming_bytes("second-upload", 3)
    storage.release_incoming_reservation("first-upload")
    storage.reserve_incoming_bytes("second-upload", 5)
    storage.release_incoming_reservation("second-upload")


def test_incoming_physical_reservations_cover_bytes_before_write_materializes(
    storage_root: Path,
) -> None:
    import threading

    from app.adapters.storage.local_quota import DiskReserveProtected

    reserved_for_first_write = threading.Event()
    allow_first_write_to_finish = threading.Event()
    storage = LocalQuotaStorageAdapter(
        storage_root,
        quota_bytes=MIN_QUOTA_BYTES,
        reserve_bytes=3,
        disk_usage=lambda _path: type("Usage", (), {"free": 10})(),
    )
    first_error: list[BaseException] = []

    def delayed_first_write() -> None:
        try:
            storage.reserve_incoming_bytes("first-physical", 7)
            reserved_for_first_write.set()
            assert allow_first_write_to_finish.wait(timeout=2)
            storage.acknowledge_incoming_write("first-physical", 7)
        except Exception as error:  # noqa: BLE001 - propagate worker failure to the test thread
            first_error.append(error)

    worker = threading.Thread(target=delayed_first_write)
    worker.start()
    try:
        assert reserved_for_first_write.wait(timeout=2)
        with pytest.raises(DiskReserveProtected):
            storage.reserve_incoming_bytes("second-physical", 1)
    finally:
        allow_first_write_to_finish.set()
        worker.join(timeout=2)
        storage.release_incoming_reservation("first-physical")
        storage.release_incoming_reservation("second-physical")

    assert not worker.is_alive()
    assert first_error == []
    assert storage_root.joinpath(".incoming").exists() is False


def test_publish_incoming_upload_promotes_reserved_file_without_double_counting(
    storage_root: Path,
) -> None:
    from tempfile import NamedTemporaryFile

    storage = LocalQuotaStorageAdapter(
        storage_root,
        quota_bytes=MIN_QUOTA_BYTES,
        reserve_bytes=0,
    )
    reservation_id = "unit-upload-token"
    staging_directory = storage.incoming_directory()
    storage.reserve_incoming_bytes(reservation_id, 5)
    staged_path: Path | None = None
    try:
        with NamedTemporaryFile(
            mode="w+b",
            prefix=f".doclenz-upload-{reservation_id}-",
            suffix=".part",
            dir=staging_directory,
            delete=False,
        ) as staged:
            staged.write(b"hello")
            staged_path = Path(staged.name)
        stored = storage.publish_incoming_file(
            staged_path,
            "incoming-object.txt",
            expected_size=5,
            media_type="text/plain",
            reservation_id=reservation_id,
        )
    finally:
        storage.release_incoming_reservation(reservation_id)
        if staged_path is not None:
            staged_path.unlink(missing_ok=True)

    assert stored.size_bytes == 5
    assert storage.read(stored.object_key) == b"hello"
    assert storage.metrics().used_bytes == 5


def test_metrics_fail_closed_when_directory_contains_symlink(
    storage_root: Path, monkeypatch
) -> None:
    storage = LocalQuotaStorageAdapter(storage_root, quota_bytes=MIN_QUOTA_BYTES)
    from app.adapters.storage import local_quota

    original_is_reparse_point = local_quota._is_reparse_point

    def simulated_reparse_point(path: Path) -> bool:
        return path.name == "linked-dir" or original_is_reparse_point(path)

    (storage_root / "linked-dir").mkdir()
    monkeypatch.setattr(local_quota, "_is_reparse_point", simulated_reparse_point)
    with pytest.raises(StoragePathError):
        storage.metrics()
