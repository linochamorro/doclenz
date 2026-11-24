"""Thin, dependency-free HTTP client that always talks to the real backend.

There are no mocks, no ``page.route`` and no rate-limit overrides: every call is a
genuine request to the live Uvicorn process started by the harness.
"""

from __future__ import annotations

import json as json_module
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any
from uuid import uuid4


@dataclass
class ApiResponse:
    status: int
    headers: dict[str, str]
    body: bytes

    def json(self) -> Any:
        return json_module.loads(self.body.decode("utf-8"))

    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")

    def header(self, name: str) -> str:
        wanted = name.casefold()
        for key, value in self.headers.items():
            if key.casefold() == wanted:
                return value
        return ""

    @property
    def code(self) -> str | None:
        try:
            payload = self.json()
        except Exception:
            return None
        if isinstance(payload, dict):
            error = payload.get("error")
            if isinstance(error, dict):
                code = error.get("code")
                return str(code) if isinstance(code, str) else None
            detail = payload.get("detail")
            if isinstance(detail, dict):
                code = detail.get("code")
                return str(code) if isinstance(code, str) else None
        return None


class ApiClient:
    def __init__(self, base_url: str, token: str | None = None, timeout: int = 180) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    @classmethod
    def login(cls, base_url: str, username: str, password: str) -> "ApiClient":
        probe = cls(base_url)
        # SQLite local puede devolver 500 transitorio («database is locked») bajo
        # contención de escrituras. Se reintenta contra el servidor real, sin
        # mocks ni cambios de estado simulados.
        for attempt in range(3):
            response = probe.request(
                "POST",
                "/api/v1/auth/login",
                json_body={"username": username, "password": password},
            )
            if response.status == 200:
                token = response.json()["access_token"]
                return cls(base_url, token=token)
            if response.status == 500 and attempt < 2:
                time.sleep(0.4 * (attempt + 1))
                continue
            raise AssertionError(f"login failed for synthetic account: HTTP {response.status}")
        raise AssertionError("login failed for synthetic account")

    def request(
        self,
        method: str,
        path: str,
        *,
        json_body: Any = None,
        form: dict[str, str] | None = None,
        files: list[tuple[str, str, bytes, str]] | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> ApiResponse:
        headers: dict[str, str] = dict(extra_headers or {})
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        body: bytes | None = None
        if json_body is not None:
            headers["Content-Type"] = "application/json"
            body = json_module.dumps(json_body, ensure_ascii=False).encode("utf-8")
        elif files:
            boundary = "----doclenz-e2e-" + uuid4().hex
            chunks: list[bytes] = []
            for key, value in (form or {}).items():
                chunks.append(
                    f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n'
                    .encode("utf-8")
                    + str(value).encode("utf-8")
                    + b"\r\n"
                )
            for field, filename, content, media_type in files:
                chunks.append(
                    (
                        f"--{boundary}\r\n"
                        f'Content-Disposition: form-data; name="{field}"; '
                        f'filename="{filename}"\r\n'
                        f"Content-Type: {media_type}\r\n\r\n"
                    ).encode("utf-8")
                    + content
                    + b"\r\n"
                )
            chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
            body = b"".join(chunks)
            headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        elif form is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            from urllib.parse import urlencode

            body = urlencode(form).encode("utf-8")

        request = urllib.request.Request(
            self.base_url + path, data=body, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return ApiResponse(response.status, dict(response.headers.items()), response.read())
        except urllib.error.HTTPError as error:
            return ApiResponse(error.code, dict(error.headers.items()), error.read())


def expect(response: ApiResponse, status: int, code: str | None = None) -> ApiResponse:
    detail = ""
    if response.body:
        detail = response.text()[:300]
    if response.status != status:
        raise AssertionError(
            f"expected HTTP {status}, got {response.status}"
            + (f" ({response.code})" if response.code else "")
            + f"; body={detail!r}"
        )
    if code is not None and response.code != code:
        raise AssertionError(f"expected error code {code!r}, got {response.code!r}; body={detail!r}")
    return response
