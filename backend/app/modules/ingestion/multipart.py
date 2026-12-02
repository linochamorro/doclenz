from __future__ import annotations

import hashlib
from collections.abc import AsyncGenerator
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import BinaryIO, cast

from python_multipart.multipart import parse_options_header
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import FormData, Headers, UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.adapters.storage.local_quota import (
    LocalQuotaStorageAdapter,
)
from app.modules.ingestion.validation import MAX_DOCUMENT_BYTES


class FilePartTooLarge(MultiPartException):
    def __init__(self) -> None:
        super().__init__("FILE_TOO_LARGE")


class FileBatchTooLarge(MultiPartException):
    def __init__(self) -> None:
        super().__init__("BATCH_TOO_LARGE")


class ReservedUploadFile(UploadFile):
    def __init__(
        self,
        file: BinaryIO,
        *,
        size: int | None,
        filename: str | None,
        headers: Headers,
        storage: LocalQuotaStorageAdapter,
        reservation_id: str,
    ) -> None:
        super().__init__(file=file, size=size, filename=filename, headers=headers)
        self._storage = storage
        self._reservation_id = reservation_id

    async def write(self, data: bytes) -> None:
        await super().write(data)
        await run_in_threadpool(self.file.flush)
        self._storage.acknowledge_incoming_write(self._reservation_id, len(data))


class ConfinedMultiPartParser(MultiPartParser):
    """Parse one document into storage-root staging, never the OS temp directory."""

    _max_fields = 3
    _max_part_size = 16 * 1024

    def __init__(
        self,
        headers: Headers,
        stream: AsyncGenerator[bytes, None],
        *,
        storage: LocalQuotaStorageAdapter,
        staging_directory: Path,
        reservation_id: str,
        max_files: int = 1,
        max_total_bytes: int = MAX_DOCUMENT_BYTES,
    ) -> None:
        self._storage = storage
        self._staging_directory = staging_directory
        self._reservation_id = reservation_id
        self._current_file_bytes = 0
        self._total_file_bytes = 0
        self._max_total_bytes = max_total_bytes
        self._staged_paths: list[Path] = []
        self._multipart_files: list[UploadFile] = []
        self.digest = hashlib.sha256()
        super().__init__(
            headers,
            stream,
            max_files=max_files,
            max_fields=self._max_fields,
            max_part_size=self._max_part_size,
        )

    def on_part_begin(self) -> None:
        self._current_file_bytes = 0
        super().on_part_begin()

    def on_part_data(self, data: bytes, start: int, end: int) -> None:
        if self._current_part.file is not None:
            incoming = end - start
            next_size = self._current_file_bytes + incoming
            if next_size > MAX_DOCUMENT_BYTES:
                raise FilePartTooLarge()
            if self._total_file_bytes + incoming > self._max_total_bytes:
                raise FileBatchTooLarge()
            self._storage.reserve_incoming_bytes(self._reservation_id, incoming)
            self.digest.update(data[start:end])
            self._current_file_bytes = next_size
            self._total_file_bytes += incoming
        super().on_part_data(data, start, end)

    def on_headers_finished(self) -> None:
        if parse_options_header is None:
            raise MultiPartException("Multipart parser is unavailable")
        _, options = parse_options_header(self._current_part.content_disposition)
        try:
            field_name = self._decode(options[b"name"])
        except KeyError as error:
            raise MultiPartException('The Content-Disposition field "name" is required.') from error
        self._current_part.field_name = field_name
        if b"filename" in options:
            self._current_files += 1
            if self._current_files > self.max_files:
                raise MultiPartException("Too many uploaded files.")
            filename = self._decode(options[b"filename"])
            temporary = NamedTemporaryFile(
                mode="w+b",
                prefix=f".doclenz-upload-{self._reservation_id}-",
                suffix=".part",
                dir=self._staging_directory,
                delete=False,
            )
            staged_path = Path(temporary.name)
            self._staged_paths.append(staged_path)
            upload = ReservedUploadFile(
                file=cast(BinaryIO, temporary),
                size=0,
                filename=filename,
                headers=Headers(raw=self._current_part.item_headers),
                storage=self._storage,
                reservation_id=self._reservation_id,
            )
            self._multipart_files.append(upload)
            self._current_part.file = upload
            return

        self._current_fields += 1
        if self._current_fields > self._max_fields:
            raise MultiPartException("Too many form fields.")
        self._current_part.file = None

    def _decode(self, value: bytes) -> str:
        try:
            return value.decode(self._charset)
        except (UnicodeDecodeError, LookupError):
            return value.decode("latin-1")

    async def parse(self) -> FormData:
        try:
            return await super().parse()
        except BaseException:
            self.cleanup_staged_files()
            raise

    def cleanup_staged_files(self) -> None:
        for upload in self._multipart_files:
            upload.file.close()
        for path in self._staged_paths:
            path.unlink(missing_ok=True)

    def release_promoted_file(self, path: Path) -> None:
        self._staged_paths = [staged for staged in self._staged_paths if staged != path]

    @property
    def staged_files(self) -> tuple[Path, ...]:
        return tuple(self._staged_paths)
