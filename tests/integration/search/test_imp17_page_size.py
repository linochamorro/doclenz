"""IMP17/CA-06 backend: `POST /api/v1/search` acepta hasta 1000 por página."""

from __future__ import annotations

from typing import Any

from conftest import F03ApiContext


def _post(context: F03ApiContext, **body: Any) -> Any:
    return context.client.post(
        "/api/v1/search", headers=context.auth(), json={"query": "Suiza", **body}
    )


def test_search_accepts_page_size_1000(f03_api: F03ApiContext) -> None:
    response = _post(f03_api, page_size=1000)

    assert response.status_code == 200, response.text
    assert response.json()["page_size"] == 1000
    assert response.json()["total"] >= 1


def test_search_rejects_page_size_above_1000(f03_api: F03ApiContext) -> None:
    response = _post(f03_api, page_size=1001)

    assert response.status_code == 422, response.text


def test_search_default_page_size_is_still_20(f03_api: F03ApiContext) -> None:
    response = _post(f03_api)

    assert response.status_code == 200, response.text
    assert response.json()["page_size"] == 20
