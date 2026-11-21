"""General and profile-scoped document field validation."""

import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from decimal import Decimal, InvalidOperation

from app.domain.profiles import FieldType, ProfileField, ProfileRule


def validate_profile_values(
    fields: Sequence[ProfileField],
    values: Mapping[str, object],
    rules: Sequence[ProfileRule] = (),
) -> dict[str, tuple[str, ...]]:
    errors: dict[str, list[str]] = {}

    def add_error(key: str, code: str) -> None:
        errors.setdefault(key, []).append(code)

    for field in fields:
        value = values.get(field.key)
        if value is None or (isinstance(value, str) and not value.strip()):
            if field.required:
                add_error(field.key, "required")
            if value is not None and field.general_validator == "name":
                add_error(field.key, "invalid_name")
            continue

        if field.field_type is FieldType.DATE:
            if not _is_date(value):
                add_error(field.key, "invalid_date")
        elif field.field_type is FieldType.TIME:
            if not _is_time(value):
                add_error(field.key, "invalid_time")
        elif field.field_type in (FieldType.NUMBER, FieldType.CURRENCY):
            if not _is_number(value):
                add_error(field.key, "invalid_number")
        elif field.field_type is FieldType.IDENTITY_DOC:
            if not _is_identity_doc(value, field.identity_doc_type):
                add_error(field.key, "invalid_identity_doc")
        elif field.field_type is FieldType.BOOLEAN and not isinstance(value, bool):
            if str(value).lower() not in {"true", "false"}:
                add_error(field.key, "invalid_boolean")
        elif field.field_type is FieldType.ENUM and str(value) not in field.allowed_values:
            add_error(field.key, "invalid_enum")

        if field.general_validator == "name" and not _is_name(value):
            add_error(field.key, "invalid_name")

    for rule in rules:
        if rule.kind == "required_fields":
            for key in rule.fields:
                value = values.get(key)
                if value is None or (isinstance(value, str) and not value.strip()):
                    add_error(key, "profile_required")

    return {key: tuple(codes) for key, codes in errors.items()}


def _is_date(value: object) -> bool:
    if not isinstance(value, str):
        return False
    for date_format in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            datetime.strptime(value, date_format)
            return True
        except ValueError:
            continue
    return False


def _is_time(value: object) -> bool:
    if not isinstance(value, str):
        return False
    return any(_matches_time(value, time_format) for time_format in ("%H:%M", "%H:%M:%S"))


def _matches_time(value: str, time_format: str) -> bool:
    try:
        datetime.strptime(value, time_format)
        return True
    except ValueError:
        return False


def _is_number(value: object) -> bool:
    if isinstance(value, bool):
        return False
    try:
        return Decimal(str(value)).is_finite()
    except (InvalidOperation, ValueError):
        return False


def _is_identity_doc(value: object, identity_doc_type: str | None) -> bool:
    if not isinstance(value, str):
        return False
    normalized = value.strip()
    if identity_doc_type == "dni_pe":
        return bool(re.fullmatch(r"\d{8}", normalized))
    if identity_doc_type == "ruc_pe":
        return bool(re.fullmatch(r"\d{11}", normalized))
    if identity_doc_type == "passport":
        return bool(re.fullmatch(r"[A-Za-z0-9]{6,12}", normalized))
    return bool(normalized)


def _is_name(value: object) -> bool:
    if not isinstance(value, str):
        return False
    normalized = value.strip()
    return bool(normalized) and any(character.isalpha() for character in normalized)
