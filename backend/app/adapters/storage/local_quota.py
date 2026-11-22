from __future__ import annotations

import hashlib
import os
import re
import shutil
import stat
import threading
from collections.abc import Callable, Generator, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, cast
from uuid import uuid4

from app.ports import StoragePort, StoredObject

MIN_QUOTA_BYTES = 512 * 1024 * 1024
WARNING_RATIO = 0.85
RESERVE_BYTES = 2 * 1024**3
PROJECT_ROOT = Path(__file__).resolve().parents[4]

_KEY_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,254}$")
_RESERVED_WINDOWS_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{index}" for index in range(1, 10)),
    *(f"LPT{index}" for index in range(1, 10)),
}
_LOCKS_GUARD = threading.Lock()
_ROOT_LOCKS: dict[str, threading.RLock] = {}
_ROOT_UPLOAD_RESERVATIONS: dict[str, dict[str, int]] = {}
_ROOT_PENDING_DISK_BYTES: dict[str, dict[str, int]] = {}


class StoragePathError(ValueError):
    pass


class StorageQuotaExceeded(RuntimeError):
    pass


class StorageObjectTooLarge(RuntimeError):
    pass


class DiskReserveProtected(RuntimeError):
    pass


class StorageMetricsError(RuntimeError):
    pass


class _DiskUsage(Protocol):
    free: int


@dataclass(frozen=True)
class StorageMetrics:
    used_bytes: int
    quota_bytes: int
    usage_ratio: float
    warning_active: bool
    disk_free_bytes: int
    reserve_bytes: int


def _is_reparse_point(path: Path) -> bool:
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction and is_junction())


def _path_is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def _validate_storage_root(storage_path: str | Path, base_dir: Path) -> Path:
    supplied = Path(storage_path).expanduser()
    if ".." in supplied.parts:
        raise StoragePathError("La ruta de almacenamiento no puede contener traversal")
    candidate = supplied if supplied.is_absolute() else base_dir / supplied
    candidate = Path(os.path.abspath(candidate))
    if candidate.parent == candidate:
        raise StoragePathError("No se puede usar la raíz de un volumen como almacenamiento")

    protected_paths = [
        Path(value)
        for name in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)")
        if (value := os.environ.get(name))
    ]
    if os.name != "nt":
        protected_paths.extend(
            Path(os.sep) / component
            for component in ("etc", "usr", "var", "proc", "sys", "dev", "boot")
        )
    for protected in protected_paths:
        if not protected.is_absolute():
            continue
        normalized = Path(os.path.abspath(protected))
        if candidate == normalized or _path_is_within(candidate, normalized):
            raise StoragePathError("La ruta de almacenamiento apunta a un directorio protegido")

    for ancestor in reversed((candidate, *candidate.parents)):
        if ancestor.exists() and _is_reparse_point(ancestor):
            raise StoragePathError("La ruta de almacenamiento contiene un symlink o junction")
    try:
        candidate.mkdir(parents=True, exist_ok=True)
        for ancestor in reversed((candidate, *candidate.parents)):
            if ancestor.exists() and _is_reparse_point(ancestor):
                raise StoragePathError("La ruta de almacenamiento contiene un symlink o junction")
        canonical = candidate.resolve(strict=True)
        if canonical.parent == canonical:
            raise StoragePathError("No se puede usar la raíz de un volumen como almacenamiento")
        probe = canonical / f".doclenz-probe-{uuid4().hex}"
        flags = (
            os.O_CREAT
            | os.O_EXCL
            | os.O_WRONLY
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_BINARY", 0)
        )
        descriptor = os.open(probe, flags, 0o600)
        os.close(descriptor)
        probe.unlink()
    except StoragePathError:
        raise
    except OSError as error:
        raise StoragePathError("La ruta de almacenamiento no es accesible y escribible") from error
    return canonical


def _lock_for(root: Path) -> threading.RLock:
    key = os.path.normcase(str(root))
    with _LOCKS_GUARD:
        return _ROOT_LOCKS.setdefault(key, threading.RLock())


class LocalQuotaStorageAdapter(StoragePort):
    """Constrained local storage with in-process per-root quota serialization."""

    def __init__(
        self,
        storage_path: str | Path,
        *,
        quota_bytes: int,
        reserve_bytes: int = RESERVE_BYTES,
        disk_usage: Callable[[Path], object] | None = None,
        used_bytes_provider: Callable[[], int] | None = None,
        base_dir: Path = PROJECT_ROOT,
    ) -> None:
        if isinstance(quota_bytes, bool) or quota_bytes < MIN_QUOTA_BYTES:
            raise ValueError("La cuota debe ser de al menos 512 MiB")
        if isinstance(reserve_bytes, bool) or reserve_bytes < 0:
            raise ValueError("La reserva de disco no puede ser negativa")
        self.root = _validate_storage_root(storage_path, Path(base_dir))
        self.quota_bytes = quota_bytes
        self.reserve_bytes = reserve_bytes
        self._disk_usage = disk_usage or shutil.disk_usage
        self._used_bytes_provider = used_bytes_provider
        self._lock = _lock_for(self.root)
        self._root_key = os.path.normcase(str(self.root))

    def incoming_directory(self) -> Path:
        """Return the private transient directory, confined to the storage root."""
        with self._lock:
            self._verify_root()
            incoming = self.root / ".incoming"
            if _is_reparse_point(incoming):
                raise StoragePathError("El directorio de cargas temporales no puede ser un symlink")
            try:
                incoming.mkdir(mode=0o700, exist_ok=True)
                resolved = incoming.resolve(strict=True)
            except OSError as error:
                raise StoragePathError("No se pudo preparar el área local de cargas") from error
            if resolved.parent != self.root or _is_reparse_point(incoming):
                raise StoragePathError("El área de cargas queda fuera de la raíz de almacenamiento")
            return resolved

    def reserve_incoming_bytes(self, reservation_id: str, incoming_bytes: int) -> None:
        """Reserve quota and physical space before writing an incoming chunk."""
        if not reservation_id or isinstance(incoming_bytes, bool) or incoming_bytes < 0:
            raise ValueError("La reserva de carga no es válida")
        with self._lock:
            reservations = _ROOT_UPLOAD_RESERVATIONS.setdefault(self._root_key, {})
            pending_disk = _ROOT_PENDING_DISK_BYTES.setdefault(self._root_key, {})
            used = self._used_bytes()
            reserved = sum(reservations.values())
            if used + reserved + incoming_bytes > self.quota_bytes:
                raise StorageQuotaExceeded("La operación supera la cuota de almacenamiento")
            physical_pending = sum(pending_disk.values())
            if self._disk_free_bytes() - physical_pending - incoming_bytes < self.reserve_bytes:
                raise DiskReserveProtected("La operación protegería la reserva mínima de disco")
            reservations[reservation_id] = reservations.get(reservation_id, 0) + incoming_bytes
            pending_disk[reservation_id] = pending_disk.get(reservation_id, 0) + incoming_bytes

    def acknowledge_incoming_write(self, reservation_id: str, written_bytes: int) -> None:
        """Release physical-space reservation after a staged chunk is materialized."""
        if isinstance(written_bytes, bool) or written_bytes < 0:
            raise ValueError("El tamaño escrito no es válido")
        with self._lock:
            pending = _ROOT_PENDING_DISK_BYTES.get(self._root_key)
            if (
                pending is None
                or reservation_id not in pending
                or written_bytes > pending[reservation_id]
            ):
                raise ValueError("La escritura no coincide con la reserva física")
            remaining = pending[reservation_id] - written_bytes
            if remaining:
                pending[reservation_id] = remaining
            else:
                pending.pop(reservation_id)
            if not pending:
                _ROOT_PENDING_DISK_BYTES.pop(self._root_key, None)

    def release_incoming_reservation(self, reservation_id: str) -> None:
        with self._lock:
            reservations = _ROOT_UPLOAD_RESERVATIONS.get(self._root_key)
            if reservations is not None:
                reservations.pop(reservation_id, None)
                if not reservations:
                    _ROOT_UPLOAD_RESERVATIONS.pop(self._root_key, None)
            pending = _ROOT_PENDING_DISK_BYTES.get(self._root_key)
            if pending is not None:
                pending.pop(reservation_id, None)
                if not pending:
                    _ROOT_PENDING_DISK_BYTES.pop(self._root_key, None)

    def publish_incoming_file(
        self,
        staged_path: Path,
        object_key: str,
        *,
        expected_size: int,
        media_type: str,
        reservation_id: str,
    ) -> StoredObject:
        """Atomically promote a validated, already-accounted incoming file."""
        key = self._validate_object_key(object_key)
        incoming = self.incoming_directory()
        staged = Path(staged_path)
        if _is_reparse_point(staged):
            raise StoragePathError("La carga temporal no puede ser un symlink o junction")
        try:
            resolved = staged.resolve(strict=True)
            metadata = staged.stat(follow_symlinks=False)
        except OSError as error:
            raise StoragePathError("La carga temporal ya no está disponible") from error
        if resolved.parent != incoming or not stat.S_ISREG(metadata.st_mode):
            raise StoragePathError("La carga temporal queda fuera del área confinada")
        if (
            isinstance(expected_size, bool)
            or expected_size < 1
            or metadata.st_size != expected_size
        ):
            raise ValueError("El tamaño de la carga temporal no coincide")

        with self._lock:
            reservations = _ROOT_UPLOAD_RESERVATIONS.get(self._root_key, {})
            if reservation_id not in reservations or expected_size > reservations[reservation_id]:
                raise StorageQuotaExceeded("La carga no tiene una reserva de almacenamiento válida")
            other_reserved = sum(reservations.values()) - reservations[reservation_id]
            if self._used_bytes() + other_reserved + expected_size > self.quota_bytes:
                raise StorageQuotaExceeded("La operación supera la cuota de almacenamiento")
            pending_disk = sum(_ROOT_PENDING_DISK_BYTES.get(self._root_key, {}).values())
            if self._disk_free_bytes() - pending_disk < self.reserve_bytes:
                raise DiskReserveProtected("La operación protegería la reserva mínima de disco")
            final_path = self._object_path(key)
            if final_path.exists():
                raise FileExistsError("La clave de almacenamiento ya existe")
            linked = False
            try:
                os.link(staged, final_path)
                linked = True
                staged.unlink()
                reservations.pop(reservation_id, None)
                if not reservations:
                    _ROOT_UPLOAD_RESERVATIONS.pop(self._root_key, None)
            except Exception:
                if linked:
                    final_path.unlink(missing_ok=True)
                raise
            return StoredObject(
                object_key=key,
                size_bytes=expected_size,
                media_type=media_type,
            )

    def _verify_root(self) -> None:
        try:
            if _is_reparse_point(self.root) or self.root.resolve(strict=True) != self.root:
                raise StoragePathError("La raíz de almacenamiento cambió a un symlink o junction")
        except StoragePathError:
            raise
        except OSError as error:
            raise StoragePathError("La raíz de almacenamiento ya no es accesible") from error

    @staticmethod
    def _validate_object_key(object_key: str) -> str:
        if not isinstance(object_key, str) or not _KEY_PATTERN.fullmatch(object_key):
            raise StoragePathError("La clave de objeto no es válida")
        if ".." in object_key or object_key.endswith((".", " ")):
            raise StoragePathError("La clave de objeto no es válida")
        device_name = object_key.split(".", 1)[0].upper()
        if device_name in _RESERVED_WINDOWS_NAMES:
            raise StoragePathError("La clave de objeto no es válida")
        return object_key

    def _object_path(self, object_key: str, *, allow_missing: bool = True) -> Path:
        self._verify_root()
        key = self._validate_object_key(object_key)
        candidate = self.root / key
        if _is_reparse_point(candidate):
            raise StoragePathError("El objeto no puede ser un symlink o junction")
        if not allow_missing and not candidate.exists():
            raise FileNotFoundError("El objeto de almacenamiento no existe")
        try:
            resolved = candidate.resolve(strict=not allow_missing)
        except OSError as error:
            raise StoragePathError("No se pudo validar el objeto de almacenamiento") from error
        if resolved.parent != self.root:
            raise StoragePathError("El objeto queda fuera de la raíz configurada")
        if candidate.exists() and not stat.S_ISREG(candidate.stat(follow_symlinks=False).st_mode):
            raise StoragePathError("El objeto no es un archivo regular")
        return candidate

    def _used_bytes(self) -> int:
        if self._used_bytes_provider is not None:
            try:
                used = self._used_bytes_provider()
            except OSError as error:
                raise StorageMetricsError("No se pudo calcular el uso de almacenamiento") from error
            if isinstance(used, bool) or not isinstance(used, int) or used < 0:
                raise StorageMetricsError(
                    "El contador de almacenamiento devolvió un valor inválido"
                )
            return used

        total = 0
        self._verify_root()
        active_reservations = _ROOT_UPLOAD_RESERVATIONS.get(self._root_key, {})
        for directory, names, filenames in os.walk(self.root, followlinks=False):
            current = Path(directory)
            filtered_names: list[str] = []
            for name in names:
                entry = current / name
                if _is_reparse_point(entry):
                    raise StoragePathError(
                        "El árbol de almacenamiento contiene un symlink o junction"
                    )
                if current == self.root and name == ".backups":
                    continue
                filtered_names.append(name)
            names[:] = filtered_names
            for name in filenames:
                entry = current / name
                if current == self.root / ".incoming" and any(
                    name.startswith(f".doclenz-upload-{reservation_id}-")
                    for reservation_id in active_reservations
                ):
                    continue
                if name.startswith(".doclenz-write-") and name.endswith(".part"):
                    continue
                if name.startswith(".doclenz-probe-"):
                    continue
                if _is_reparse_point(entry):
                    raise StoragePathError(
                        "El árbol de almacenamiento contiene un symlink o junction"
                    )
                metadata = entry.stat(follow_symlinks=False)
                if not stat.S_ISREG(metadata.st_mode):
                    raise StoragePathError(
                        "El árbol de almacenamiento contiene un objeto no regular"
                    )
                total += metadata.st_size
        return total

    def _disk_free_bytes(self) -> int:
        self._verify_root()
        try:
            usage = self._disk_usage(self.root)
            free = cast(_DiskUsage, usage).free
        except (OSError, AttributeError, TypeError) as error:
            raise DiskReserveProtected("No se pudo medir el espacio libre del volumen") from error
        if isinstance(free, bool) or not isinstance(free, int) or free < 0:
            raise DiskReserveProtected("La medición de espacio libre no es válida")
        return free

    def check_disk_reserve(self, incoming_bytes: int) -> None:
        if incoming_bytes < 0:
            raise ValueError("El tamaño entrante no puede ser negativo")
        with self._lock:
            if self._disk_free_bytes() - incoming_bytes < self.reserve_bytes:
                raise DiskReserveProtected("La operación protegería la reserva mínima de disco")

    def verify_object(
        self, object_key: str, expected_sha256: str, expected_size: int
    ) -> tuple[str, int]:
        digest = hashlib.sha256()
        size = 0
        with self._lock:
            path = self._object_path(object_key, allow_missing=False)
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
            descriptor = os.open(path, flags)
            try:
                if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                    raise StoragePathError("El objeto no es un archivo regular")
                with os.fdopen(descriptor, "rb", closefd=False) as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        size += len(chunk)
                        digest.update(chunk)
            finally:
                os.close(descriptor)
        actual = digest.hexdigest()
        if size != expected_size or actual != expected_sha256:
            raise StoragePathError("La integridad del objeto no coincide con sus metadatos")
        return actual, size

    def _write_staged_file(self, temp_path: Path, content: bytes) -> None:
        flags = (
            os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        )
        descriptor = os.open(temp_path, flags, 0o600)
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise StoragePathError("El staging no es un archivo regular")
            offset = 0
            while offset < len(content):
                written = os.write(descriptor, content[offset : offset + 1024 * 1024])
                if written <= 0:
                    raise OSError("No se pudo completar la escritura del objeto")
                offset += written
        finally:
            os.close(descriptor)

    def store_stream(
        self,
        chunks: Iterable[bytes],
        media_type: str,
        object_key: str,
        *,
        max_bytes: int,
        validate_staged: Callable[[Path], None] | None = None,
    ) -> StoredObject:
        if isinstance(max_bytes, bool) or max_bytes < 1:
            raise ValueError("El límite de bytes debe ser positivo")
        key = self._validate_object_key(object_key)
        final_path = self._object_path(key)
        temp_path = self.root / f".doclenz-write-{uuid4().hex}.part"
        with self._lock:
            self._object_path(key)
            used = self._used_bytes()
            reserved_upload_bytes = sum(_ROOT_UPLOAD_RESERVATIONS.get(self._root_key, {}).values())
            if used >= self.quota_bytes:
                raise StorageQuotaExceeded("La cuota de almacenamiento está agotada")
            descriptor: int | None = None
            published = False
            size = 0
            try:
                flags = (
                    os.O_CREAT
                    | os.O_EXCL
                    | os.O_WRONLY
                    | getattr(os, "O_NOFOLLOW", 0)
                    | getattr(os, "O_BINARY", 0)
                )
                descriptor = os.open(temp_path, flags, 0o600)
                os.close(descriptor)
                descriptor = None
                for chunk in chunks:
                    if not isinstance(chunk, bytes):
                        raise TypeError("Cada segmento del objeto debe ser bytes")
                    if not chunk:
                        continue
                    size += len(chunk)
                    if size > max_bytes:
                        raise StorageObjectTooLarge("El objeto supera el límite permitido")
                    if used + reserved_upload_bytes + size > self.quota_bytes:
                        raise StorageQuotaExceeded("La operación supera la cuota de almacenamiento")
                    pending_disk = sum(_ROOT_PENDING_DISK_BYTES.get(self._root_key, {}).values())
                    if self._disk_free_bytes() - pending_disk - len(chunk) < self.reserve_bytes:
                        raise DiskReserveProtected(
                            "La operación protegería la reserva mínima de disco"
                        )
                    self._write_staged_file(temp_path, chunk)
                if size == 0:
                    raise ValueError("No se puede guardar un objeto vacío")
                descriptor = os.open(
                    temp_path,
                    os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0),
                )
                os.fsync(descriptor)
                os.close(descriptor)
                descriptor = None
                if validate_staged is not None:
                    validate_staged(temp_path)
                self._object_path(key)
                os.link(temp_path, final_path)
                published = True
                temp_path.unlink()
                stored_size = final_path.stat(follow_symlinks=False).st_size
                return StoredObject(
                    object_key=key,
                    size_bytes=stored_size,
                    media_type=media_type,
                )
            except Exception:
                if descriptor is not None:
                    os.close(descriptor)
                if published:
                    try:
                        self._object_path(key, allow_missing=False).unlink()
                    except (FileNotFoundError, OSError, StoragePathError):
                        pass
                raise
            finally:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass

    def store(self, content: bytes, media_type: str, object_key: str) -> StoredObject:
        if not isinstance(content, bytes):
            raise TypeError("El contenido debe ser bytes")
        return self.store_stream((content,), media_type, object_key, max_bytes=max(len(content), 1))

    def read(self, object_key: str) -> bytes:
        with self._lock:
            path = self._object_path(object_key, allow_missing=False)
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
            descriptor = os.open(path, flags)
            try:
                if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                    raise StoragePathError("El objeto no es un archivo regular")
                with os.fdopen(descriptor, "rb", closefd=False) as stream:
                    return stream.read()
            finally:
                os.close(descriptor)

    def iter_read(
        self, object_key: str, *, chunk_bytes: int = 1024 * 1024
    ) -> Generator[bytes, None, None]:
        if isinstance(chunk_bytes, bool) or chunk_bytes < 1:
            raise ValueError("El tamaño de bloque debe ser positivo")
        with self._lock:
            path = self._object_path(object_key, allow_missing=False)
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
            descriptor = os.open(path, flags)
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                os.close(descriptor)
                raise StoragePathError("El objeto no es un archivo regular")
        try:
            while chunk := os.read(descriptor, chunk_bytes):
                yield chunk
        finally:
            os.close(descriptor)

    def delete(self, object_key: str) -> bool:
        with self._lock:
            path = self._object_path(object_key)
            if not path.exists():
                return False
            metadata = path.stat(follow_symlinks=False)
            if not stat.S_ISREG(metadata.st_mode):
                raise StoragePathError("El objeto no es un archivo regular")
            path.unlink()
            return True

    def metrics(self) -> StorageMetrics:
        with self._lock:
            used = self._used_bytes()
            free = self._disk_free_bytes()
        ratio = used / self.quota_bytes
        return StorageMetrics(
            used_bytes=used,
            quota_bytes=self.quota_bytes,
            usage_ratio=ratio,
            warning_active=ratio >= WARNING_RATIO,
            disk_free_bytes=free,
            reserve_bytes=self.reserve_bytes,
        )
