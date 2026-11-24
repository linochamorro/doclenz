"""Catálogo fijo de dos perfiles: solo lectura y corrección de campos heredados."""

from __future__ import annotations

from conftest import StaticOcrAdapter


def _headers(api, user_id: str = "admin-test") -> dict[str, str]:
    return api.auth(user_id)


def _payload() -> dict[str, object]:
    return {
        "name_en": "Clinic Record",
        "name_es": "Registro clínico",
        "fields": [],
    }


def test_profiles_get_returns_exactly_two_read_only_slugs(f02_api) -> None:
    response = f02_api.client.get("/api/v1/profiles", headers=_headers(f02_api))

    assert response.status_code == 200
    assert {item["slug"] for item in response.json()} == {"boleta", "factura"}
    assert all(item["is_system_default"] for item in response.json())


def test_user_can_read_the_same_fixed_catalog(f02_api) -> None:
    response = f02_api.client.get("/api/v1/profiles", headers=_headers(f02_api, "user-test"))

    assert response.status_code == 200
    assert {item["slug"] for item in response.json()} == {"boleta", "factura"}


def test_admin_cannot_create_update_or_delete_profiles(f02_api) -> None:
    created = f02_api.client.post(
        "/api/v1/profiles", headers=_headers(f02_api), json=_payload()
    )
    assert created.status_code == 403
    assert created.json()["error"]["code"] == "PROFILE_MUTATION_DISABLED"

    patched = f02_api.client.patch(
        "/api/v1/profiles/factura", headers=_headers(f02_api), json={}
    )
    deleted = f02_api.client.delete(
        "/api/v1/profiles/factura", headers=_headers(f02_api)
    )
    for response in (patched, deleted):
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "PROFILE_MUTATION_DISABLED"


def test_user_cannot_mutate_profiles(f02_api) -> None:
    headers = _headers(f02_api, "user-test")
    assert f02_api.client.post("/api/v1/profiles", headers=headers, json=_payload()).status_code == 403
    assert f02_api.client.patch("/api/v1/profiles/boleta", headers=headers, json={}).status_code == 403
    assert f02_api.client.delete("/api/v1/profiles/boleta", headers=headers).status_code == 403
    assert {item["slug"] for item in f02_api.client.get("/api/v1/profiles", headers=headers).json()} == {
        "boleta",
        "factura",
    }


def test_field_corrections_record_actor_and_revalidate(f02_api) -> None:
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter()
    created = f02_api.client.post(
        "/api/v1/documents",
        headers=_headers(f02_api),
        data={"title": "Comprobante"},
        files={"file": ("factura.pdf", _pdf_bytes(), "application/pdf")},
    )
    assert created.status_code == 201
    document_id = created.json()["id"]

    patched = f02_api.client.patch(
        f"/api/v1/documents/{document_id}/fields",
        headers=_headers(f02_api),
        json={
            "fields": [
                {
                    "key": "issuer_ruc",
                    "corrected_value": "20123456786",
                }
            ]
        },
    )

    assert patched.status_code == 200, patched.text
    value = next(item for item in patched.json()["fields"] if item["key"] == "issuer_ruc")
    assert value["corrected_value"] == "20123456786"
    assert value["is_manually_edited"] is True


def test_field_patch_rejects_unknown_key_and_invalid_date(f02_api) -> None:
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter()
    created = f02_api.client.post(
        "/api/v1/documents",
        headers=_headers(f02_api),
        files={"file": ("factura.pdf", _pdf_bytes(), "application/pdf")},
    )
    assert created.status_code == 201
    url = f"/api/v1/documents/{created.json()['id']}/fields"

    unknown = f02_api.client.patch(
        url,
        headers=_headers(f02_api),
        json={"fields": [{"key": "no-existe", "corrected_value": "x"}]},
    )
    assert unknown.status_code == 422
    assert unknown.json()["error"]["code"] == "UNKNOWN_PROFILE_FIELD"

    invalid_date = f02_api.client.patch(
        url, headers=_headers(f02_api), json={"document_date": "no-es-fecha"}
    )
    assert invalid_date.status_code == 422


def _pdf_bytes() -> bytes:
    import pymupdf

    document = pymupdf.open()
    document.new_page()
    payload = document.tobytes()
    document.close()
    return payload
