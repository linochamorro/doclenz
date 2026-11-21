from __future__ import annotations

import pytest
from app.domain.profiles import (
    BASE_PROFILES,
    FieldType,
    ProfileField,
    create_custom_profile,
)
from app.domain.quota import (
    MAX_FILE_BYTES,
    MIN_QUOTA_BYTES,
    SYSTEM_FREE_RESERVE_BYTES,
    WARNING_THRESHOLD,
    assess_storage,
    validate_quota,
)
from app.domain.rbac import can_add_account, can_add_active_users, can_delete_document
from app.domain.validation import validate_profile_values


def test_base_catalog_contains_five_profiles() -> None:
    assert len(BASE_PROFILES) == 5


@pytest.mark.parametrize(
    "slug",
    [
        "general-note",
        "invoice-receipt",
        "utility-rent-receipt",
        "legal-contract",
        "record-appointment",
    ],
)
def test_base_catalog_has_approved_slugs(slug: str) -> None:
    assert slug in {profile.slug for profile in BASE_PROFILES}


def test_custom_profiles_are_unbounded_and_normalize_names() -> None:
    profiles = [
        create_custom_profile(f"My Category {index}", f"Mi categoría {index}")
        for index in range(100)
    ]

    assert len(profiles) == 100
    assert profiles[0].slug == "my-category-0"
    assert profiles[-1].slug == "my-category-99"


def test_profile_field_rejects_unknown_type() -> None:
    with pytest.raises(ValueError, match="field type"):
        ProfileField(key="amount", label="Amount", field_type="money")  # type: ignore[arg-type]


def test_custom_profile_rejects_duplicate_field_keys() -> None:
    fields = (
        ProfileField(key="date", label="Date", field_type=FieldType.DATE),
        ProfileField(key="date", label="Other date", field_type=FieldType.TEXT),
    )

    with pytest.raises(ValueError, match="duplicate"):
        create_custom_profile("Two Dates", "Dos fechas", fields=fields)


def test_profile_fields_support_bilingual_labels() -> None:
    field = ProfileField(
        key="invoice_number",
        label="Invoice number",
        field_type=FieldType.TEXT,
        label_es="Número de comprobante",
        label_en="Invoice number",
    )

    assert field.label_es == "Número de comprobante"
    assert field.label_en == "Invoice number"


def test_required_field_rejects_empty_value() -> None:
    field = ProfileField(key="title", label="Title", field_type=FieldType.TEXT, required=True)

    assert "required" in validate_profile_values((field,), {"title": ""})["title"]


@pytest.mark.parametrize("value", ["2026-11-21", "21/11/2026", "21-11-2026"])
def test_general_date_accepts_supported_formats(value: str) -> None:
    field = ProfileField(key="date", label="Date", field_type=FieldType.DATE)

    assert validate_profile_values((field,), {"date": value}) == {}


@pytest.mark.parametrize("value", ["2026-02-30", "yesterday", "21/13/2026"])
def test_general_date_rejects_invalid_calendar_date(value: str) -> None:
    field = ProfileField(key="date", label="Date", field_type=FieldType.DATE)

    assert "date" in validate_profile_values((field,), {"date": value})


@pytest.mark.parametrize("value", ["09:30", "23:59:59"])
def test_general_time_accepts_valid_24_hour_time(value: str) -> None:
    field = ProfileField(key="time", label="Time", field_type=FieldType.TIME)

    assert validate_profile_values((field,), {"time": value}) == {}


def test_general_time_rejects_invalid_hour() -> None:
    field = ProfileField(key="time", label="Time", field_type=FieldType.TIME)

    assert "time" in validate_profile_values((field,), {"time": "25:61"})


def test_general_name_rejects_blank_name() -> None:
    field = ProfileField(
        key="person", label="Person", field_type=FieldType.TEXT, general_validator="name"
    )

    assert "person" in validate_profile_values((field,), {"person": "   "})


def test_peruvian_dni_validator_requires_eight_digits() -> None:
    field = ProfileField(
        key="identity",
        label="DNI",
        field_type=FieldType.IDENTITY_DOC,
        identity_doc_type="dni_pe",
    )

    assert validate_profile_values((field,), {"identity": "12345678"}) == {}
    assert "identity" in validate_profile_values((field,), {"identity": "1234567A"})


def test_invoice_rules_do_not_leak_into_legal_profile() -> None:
    invoice = next(profile for profile in BASE_PROFILES if profile.slug == "invoice-receipt")
    legal = next(profile for profile in BASE_PROFILES if profile.slug == "legal-contract")
    values = {"currency": "PEN"}

    assert "supplier_tax_id" in validate_profile_values(invoice.fields, values, invoice.rules)
    assert validate_profile_values(legal.fields, values, legal.rules) == {}


def test_quota_rejects_below_512_mib() -> None:
    with pytest.raises(ValueError, match="minimum"):
        validate_quota(MIN_QUOTA_BYTES - 1)


def test_quota_accepts_minimum_512_mib() -> None:
    assert validate_quota(MIN_QUOTA_BYTES) == MIN_QUOTA_BYTES


def test_quota_rejects_boolean_as_integer() -> None:
    with pytest.raises(ValueError, match="integer"):
        validate_quota(True)


def test_quota_alert_threshold_is_85_percent() -> None:
    assert WARNING_THRESHOLD == 0.85
    decision = assess_storage(
        quota_bytes=MIN_QUOTA_BYTES,
        used_bytes=440_000_000,
        incoming_bytes=20_000_000,
        disk_free_bytes=5_000_000_000,
    )

    assert decision.warning is True


def test_quota_alert_is_false_immediately_below_85_percent() -> None:
    threshold = (MIN_QUOTA_BYTES * 85 + 99) // 100
    decision = assess_storage(
        quota_bytes=MIN_QUOTA_BYTES,
        used_bytes=threshold - 1,
        incoming_bytes=0,
        disk_free_bytes=5_000_000_000,
    )

    assert decision.warning is False


def test_quota_alert_is_true_at_85_percent() -> None:
    threshold = (MIN_QUOTA_BYTES * 85 + 99) // 100
    decision = assess_storage(
        quota_bytes=MIN_QUOTA_BYTES,
        used_bytes=threshold,
        incoming_bytes=0,
        disk_free_bytes=5_000_000_000,
    )

    assert decision.warning is True


def test_storage_allows_file_within_quota_and_disk_reserve() -> None:
    decision = assess_storage(
        quota_bytes=MIN_QUOTA_BYTES,
        used_bytes=0,
        incoming_bytes=MAX_FILE_BYTES,
        disk_free_bytes=SYSTEM_FREE_RESERVE_BYTES + MAX_FILE_BYTES,
    )

    assert decision.allowed is True
    assert decision.warning is False


def test_storage_accepts_exact_50_mib_file() -> None:
    decision = assess_storage(
        quota_bytes=MIN_QUOTA_BYTES,
        used_bytes=0,
        incoming_bytes=50 * 1024 * 1024,
        disk_free_bytes=SYSTEM_FREE_RESERVE_BYTES + 50 * 1024 * 1024,
    )

    assert decision.allowed is True


def test_storage_rejects_file_over_50_mib() -> None:
    decision = assess_storage(
        quota_bytes=MIN_QUOTA_BYTES,
        used_bytes=0,
        incoming_bytes=MAX_FILE_BYTES + 1,
        disk_free_bytes=5_000_000_000,
    )

    assert decision.allowed is False
    assert decision.reason == "FILE_TOO_LARGE"


def test_storage_rejects_exhausted_quota() -> None:
    decision = assess_storage(
        quota_bytes=MIN_QUOTA_BYTES,
        used_bytes=MIN_QUOTA_BYTES,
        incoming_bytes=1,
        disk_free_bytes=5_000_000_000,
    )

    assert decision.allowed is False
    assert decision.reason == "STORAGE_QUOTA_EXCEEDED"


def test_storage_preserves_two_gib_free_reserve() -> None:
    decision = assess_storage(
        quota_bytes=MIN_QUOTA_BYTES,
        used_bytes=0,
        incoming_bytes=1,
        disk_free_bytes=SYSTEM_FREE_RESERVE_BYTES,
    )

    assert decision.allowed is False
    assert decision.reason == "DISK_RESERVE_PROTECTED"


@pytest.mark.parametrize(
    ("used", "incoming", "free"),
    [(-1, 0, 5_000_000_000), (0, -1, 5_000_000_000), (0, 0, -1), (True, 0, 5_000_000_000)],
)
def test_storage_rejects_negative_or_boolean_measurements(
    used: int, incoming: int, free: int
) -> None:
    decision = assess_storage(
        quota_bytes=MIN_QUOTA_BYTES,
        used_bytes=used,
        incoming_bytes=incoming,
        disk_free_bytes=free,
    )

    assert decision.allowed is False
    assert decision.reason == "INVALID_STORAGE_MEASUREMENT"


def test_rbac_caps_active_accounts_at_four() -> None:
    assert can_add_active_users(3, requested=1) is True
    assert can_add_active_users(4, requested=1) is False
    assert can_add_active_users(1, requested=3) is True


def test_rbac_rejects_negative_or_invalid_account_counts() -> None:
    assert can_add_active_users(-1, requested=1) is False
    assert can_add_active_users(0, requested=1) is False
    assert can_add_active_users(2, requested=0) is False


def test_rbac_allows_exactly_one_bootstrap_admin() -> None:
    assert can_add_account("admin", active_admins=0, active_users=0) is True
    assert can_add_account("admin", active_admins=1, active_users=0) is False


def test_rbac_allows_maximum_three_users_and_no_fifth_account() -> None:
    assert can_add_account("user", active_admins=1, active_users=2) is True
    assert can_add_account("user", active_admins=1, active_users=3) is False
    assert can_add_account("user", active_admins=0, active_users=0) is False


def test_admin_can_delete_any_document() -> None:
    assert can_delete_document("admin", current_user_id="admin-1", uploaded_by="user-3") is True


def test_user_can_delete_own_document() -> None:
    assert can_delete_document("user", current_user_id="user-1", uploaded_by="user-1") is True


def test_user_cannot_delete_another_users_document() -> None:
    assert can_delete_document("user", current_user_id="user-1", uploaded_by="user-2") is False


def test_unknown_role_cannot_delete_documents() -> None:
    assert can_delete_document("guest", current_user_id="guest-1", uploaded_by="guest-1") is False
