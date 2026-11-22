from __future__ import annotations

from app.adapters.db.models import DocumentFieldValue


def _headers(api, user_id: str = "admin-test") -> dict[str, str]:
    return api.auth(user_id)


def _profile_payload(name: str = "Clinic Record") -> dict[str, object]:
    return {
        "name_en": name,
        "name_es": "Registro clínico",
        "fields": [
            {
                "key": "visit_date",
                "label_es": "Fecha de visita",
                "label_en": "Visit date",
                "field_type": "date",
            },
            {
                "key": "patient",
                "label_es": "Paciente",
                "label_en": "Patient",
                "field_type": "text",
                "general_validator": "name",
            },
        ],
        "rules": [{"kind": "required_fields", "fields": ["visit_date"]}],
    }


def test_profiles_get_initial_five_and_admin_can_create_unlimited(f02_api) -> None:
    response = f02_api.client.get("/api/v1/profiles", headers=_headers(f02_api))
    assert response.status_code == 200
    assert {item["slug"] for item in response.json()} >= {
        "general-note",
        "invoice-receipt",
        "utility-rent-receipt",
        "legal-contract",
        "record-appointment",
    }

    for index in range(7):
        created = f02_api.client.post(
            "/api/v1/profiles",
            headers=_headers(f02_api),
            json=_profile_payload(f"Clinic Record {index}"),
        )
        assert created.status_code == 201
    assert len(f02_api.client.get("/api/v1/profiles", headers=_headers(f02_api)).json()) == 13


def test_user_can_read_but_cannot_mutate_profile(f02_api) -> None:
    read = f02_api.client.get("/api/v1/profiles", headers=_headers(f02_api, "user-test"))
    assert read.status_code == 200
    assert {item["slug"] for item in read.json()} >= {
        "general-note",
        "invoice-receipt",
        "utility-rent-receipt",
        "legal-contract",
        "record-appointment",
    }

    created = f02_api.client.post(
        "/api/v1/profiles", headers=_headers(f02_api, "user-test"), json=_profile_payload()
    )
    assert created.status_code == 403
    existing = read.json()[0]["id"]
    patched = f02_api.client.patch(
        f"/api/v1/profiles/{existing}",
        headers=_headers(f02_api, "user-test"),
        json={"name_es": "No autorizado"},
    )
    assert patched.status_code == 403
    deleted = f02_api.client.delete(
        f"/api/v1/profiles/{existing}", headers=_headers(f02_api, "user-test")
    )
    assert deleted.status_code == 403


def test_profile_update_and_delete_in_use_conflict(f02_api) -> None:
    created = f02_api.client.post(
        "/api/v1/profiles", headers=_headers(f02_api), json=_profile_payload("Legal file")
    )
    assert created.status_code == 201
    profile_id = created.json()["id"]

    patched = f02_api.client.patch(
        f"/api/v1/profiles/{profile_id}",
        headers=_headers(f02_api),
        json={"name_es": "Expediente legal"},
    )
    assert patched.status_code == 200
    assert patched.json()["name_es"] == "Expediente legal"

    import io

    import pymupdf

    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_text((60, 80), "Visit date: 2026-11-20")
    payload = pdf.tobytes()
    pdf.close()
    upload = f02_api.client.post(
        "/api/v1/documents",
        headers=_headers(f02_api),
        data={"profile_id": profile_id},
        files={"file": ("record.pdf", io.BytesIO(payload), "application/pdf")},
    )
    assert upload.status_code == 201

    deleted = f02_api.client.delete(f"/api/v1/profiles/{profile_id}", headers=_headers(f02_api))
    assert deleted.status_code == 409
    assert deleted.json()["error"]["code"] == "PROFILE_IN_USE"


def test_field_corrections_revalidate_and_record_actor(f02_api) -> None:
    created = f02_api.client.post(
        "/api/v1/profiles", headers=_headers(f02_api), json=_profile_payload("Medical note")
    )
    assert created.status_code == 201
    profile_id = created.json()["id"]

    import io

    import pymupdf

    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_text((60, 80), "Visit date: invalid\nPatient: 123")
    payload = pdf.tobytes()
    pdf.close()
    upload = f02_api.client.post(
        "/api/v1/documents",
        headers=_headers(f02_api),
        data={"profile_id": profile_id},
        files={"file": ("record.pdf", io.BytesIO(payload), "application/pdf")},
    )
    assert upload.status_code == 201
    document_id = upload.json()["id"]
    assert upload.json()["fields"]

    corrected = f02_api.client.patch(
        f"/api/v1/documents/{document_id}/fields",
        headers=_headers(f02_api, "user-test"),
        json={
            "fields": [
                {"key": "visit_date", "corrected_value": "2026-11-20"},
                {"key": "patient", "corrected_value": "María Pérez"},
            ],
            "title": "Corrected record",
        },
    )
    assert corrected.status_code == 200
    body = corrected.json()
    assert body["title"] == "Corrected record"
    assert all(item["validation_status"] == "valid" for item in body["fields"])

    with f02_api.sessions() as session:
        values = session.query(DocumentFieldValue).filter_by(document_id=document_id).all()
        assert {value.updated_by for value in values} == {"user-test"}
        assert all(value.is_manually_edited for value in values)
        assert all(value.updated_at is not None for value in values)


def test_profile_scoped_validation_does_not_leak_invoice_rules(f02_api) -> None:
    invoice = f02_api.client.get("/api/v1/profiles/invoice-receipt", headers=_headers(f02_api))
    assert invoice.status_code == 200
    invoice_fields = {field["key"] for field in invoice.json()["fields"]}
    assert {"supplier_tax_id", "issue_date", "total"}.issubset(invoice_fields)

    general = f02_api.client.get("/api/v1/profiles/general-note", headers=_headers(f02_api))
    assert general.status_code == 200
    general_fields = {field["key"] for field in general.json()["fields"]}
    assert "supplier_tax_id" not in general_fields


def test_profile_validation_rejects_duplicate_and_unknown_rules(f02_api) -> None:
    duplicate = _profile_payload("Duplicate fields")
    duplicate["fields"] = [duplicate["fields"][0], duplicate["fields"][0]]
    response = f02_api.client.post("/api/v1/profiles", headers=_headers(f02_api), json=duplicate)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "DUPLICATE_PROFILE_FIELD"

    unknown_rule = _profile_payload("Unknown required field")
    unknown_rule["rules"] = [{"kind": "required_fields", "fields": ["missing"]}]
    response = f02_api.client.post("/api/v1/profiles", headers=_headers(f02_api), json=unknown_rule)
    assert response.status_code == 422


def test_profile_not_found_and_default_delete_protection(f02_api) -> None:
    missing = f02_api.client.get("/api/v1/profiles/unknown", headers=_headers(f02_api))
    assert missing.status_code == 404
    default = f02_api.client.delete("/api/v1/profiles/general-note", headers=_headers(f02_api))
    assert default.status_code == 409
    assert default.json()["error"]["code"] == "SYSTEM_PROFILE_PROTECTED"


def test_unused_custom_profile_can_be_deleted(f02_api) -> None:
    response = f02_api.client.post(
        "/api/v1/profiles", headers=_headers(f02_api), json=_profile_payload("Unused profile")
    )
    assert response.status_code == 201
    deleted = f02_api.client.delete(
        f"/api/v1/profiles/{response.json()['id']}", headers=_headers(f02_api)
    )
    assert deleted.status_code == 204


def test_document_field_patch_rejects_unknown_key_and_invalid_date(f02_api) -> None:
    import io

    import pymupdf

    created = f02_api.client.post(
        "/api/v1/profiles", headers=_headers(f02_api), json=_profile_payload("Patch validation")
    )
    assert created.status_code == 201
    pdf = pymupdf.open()
    pdf.new_page()
    content = pdf.tobytes()
    pdf.close()
    upload = f02_api.client.post(
        "/api/v1/documents",
        headers=_headers(f02_api),
        data={"profile_id": created.json()["id"]},
        files={"file": ("record.pdf", io.BytesIO(content), "application/pdf")},
    )
    document_id = upload.json()["id"]

    unknown = f02_api.client.patch(
        f"/api/v1/documents/{document_id}/fields",
        headers=_headers(f02_api),
        json={"fields": [{"key": "not_a_profile_field", "corrected_value": "x"}]},
    )
    assert unknown.status_code == 422
    invalid_date = f02_api.client.patch(
        f"/api/v1/documents/{document_id}/fields",
        headers=_headers(f02_api),
        json={
            "fields": [{"key": "patient", "corrected_value": "María"}],
            "document_date": "not-a-date",
        },
    )
    assert invalid_date.status_code == 422


def test_upload_extracts_only_fields_declared_by_selected_profile(f02_api) -> None:
    import io

    import pymupdf

    profile = f02_api.client.post(
        "/api/v1/profiles", headers=_headers(f02_api), json=_profile_payload("Scoped extraction")
    ).json()
    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_text((60, 80), "Visit date: 2026-11-20\nProveedor: Suiza Labs")
    content = pdf.tobytes()
    pdf.close()
    upload = f02_api.client.post(
        "/api/v1/documents",
        headers=_headers(f02_api),
        data={"profile_id": profile["id"]},
        files={"file": ("record.pdf", io.BytesIO(content), "application/pdf")},
    )
    assert upload.status_code == 201
    values = {item["key"]: item["extracted_value"] for item in upload.json()["fields"]}
    assert values == {"visit_date": "2026-11-20", "patient": None}
    assert "supplier_tax_id" not in values


def test_builtin_profile_rename_keeps_stable_system_slug(f02_api) -> None:
    before = f02_api.client.get("/api/v1/profiles/general-note", headers=_headers(f02_api)).json()
    updated = f02_api.client.patch(
        "/api/v1/profiles/general-note",
        headers=_headers(f02_api),
        json={"name_es": "Apunte personal", "name_en": "Personal note"},
    )
    assert updated.status_code == 200
    assert updated.json()["name_en"] == "Personal note"
    assert updated.json()["slug"] == before["slug"] == "general-note"
    assert updated.json()["id"] == before["id"] == "general-note"


def test_profile_rules_update_rejects_unknown_field_reference(f02_api) -> None:
    response = f02_api.client.post(
        "/api/v1/profiles", headers=_headers(f02_api), json=_profile_payload("Rules update")
    )
    profile_id = response.json()["id"]
    updated = f02_api.client.patch(
        f"/api/v1/profiles/{profile_id}",
        headers=_headers(f02_api),
        json={"rules": [{"kind": "required_fields", "fields": ["missing"]}]},
    )
    assert updated.status_code == 422
    assert updated.json()["error"]["code"] == "INVALID_PROFILE_RULE"


def test_document_field_correction_enforces_declared_field_type(f02_api) -> None:
    import io

    import pymupdf

    response = f02_api.client.post(
        "/api/v1/profiles", headers=_headers(f02_api), json=_profile_payload("Type checking")
    )
    profile_id = response.json()["id"]
    pdf = pymupdf.open()
    pdf.new_page()
    content = pdf.tobytes()
    pdf.close()
    upload = f02_api.client.post(
        "/api/v1/documents",
        headers=_headers(f02_api),
        data={"profile_id": profile_id},
        files={"file": ("record.pdf", io.BytesIO(content), "application/pdf")},
    )
    result = f02_api.client.patch(
        f"/api/v1/documents/{upload.json()['id']}/fields",
        headers=_headers(f02_api),
        json={"fields": [{"key": "patient", "corrected_value": {"unexpected": True}}]},
    )
    assert result.status_code == 200
    field = next(item for item in result.json()["fields"] if item["key"] == "patient")
    assert field["validation_status"] == "invalid"
    assert "invalid_text" in field["validation_errors"]
