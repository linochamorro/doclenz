"""IMP17/CA-06 backend: `GET /api/v1/documents` acepta hasta 1000 por página."""

from __future__ import annotations

from conftest import F02ApiContext


def _get(context: F02ApiContext, **params: int) -> object:
    return context.client.get(
        "/api/v1/documents", headers=context.auth("admin-test"), params=params
    )


def test_documents_accepts_page_size_1000(f02_api: F02ApiContext) -> None:
    response = _get(f02_api, page_size=1000)

    assert response.status_code == 200, response.text
    assert response.json()["page_size"] == 1000


def test_documents_rejects_page_size_above_1000(f02_api: F02ApiContext) -> None:
    response = _get(f02_api, page_size=1001)

    assert response.status_code == 422, response.text


def test_documents_default_page_size_is_still_50(f02_api: F02ApiContext) -> None:
    response = _get(f02_api)

    assert response.status_code == 200, response.text
    assert response.json()["page_size"] == 50
