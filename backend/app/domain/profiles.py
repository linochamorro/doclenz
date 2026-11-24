"""Document profile value objects and built-in profiles."""

import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum


class FieldType(StrEnum):
    TEXT = "text"
    DATE = "date"
    TIME = "time"
    NUMBER = "number"
    CURRENCY = "currency"
    IDENTITY_DOC = "identity_doc"
    BOOLEAN = "boolean"
    ENUM = "enum"


@dataclass(frozen=True, slots=True)
class ProfileField:
    key: str
    label: str
    field_type: FieldType
    label_es: str | None = None
    label_en: str | None = None
    required: bool = False
    general_validator: str | None = None
    identity_doc_type: str | None = None
    allowed_values: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.key.strip() or not self.label.strip():
            raise ValueError("field key and label must be non-empty")
        object.__setattr__(self, "label_es", (self.label_es or self.label).strip())
        object.__setattr__(self, "label_en", (self.label_en or self.label).strip())
        try:
            object.__setattr__(self, "field_type", FieldType(self.field_type))
        except ValueError as exc:
            raise ValueError("unsupported field type") from exc


@dataclass(frozen=True, slots=True)
class ProfileRule:
    kind: str
    fields: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class DocumentProfile:
    slug: str
    name_es: str
    name_en: str
    fields: tuple[ProfileField, ...] = ()
    rules: tuple[ProfileRule, ...] = ()
    is_system_default: bool = False


_RECEIPT_FIELDS = (
    ProfileField(
        "issuer_ruc",
        "Issuer RUC",
        FieldType.IDENTITY_DOC,
        label_es="RUC del emisor",
        label_en="Issuer RUC",
    ),
    ProfileField(
        "issuer_name",
        "Issuer",
        FieldType.TEXT,
        label_es="Razón social del emisor",
        label_en="Issuer name",
    ),
    ProfileField(
        "issue_date",
        "Issue date",
        FieldType.DATE,
        label_es="Fecha de emisión",
        label_en="Issue date",
    ),
    ProfileField("total_amount", "Total", FieldType.CURRENCY, label_es="Total", label_en="Total"),
)
BASE_PROFILES: tuple[DocumentProfile, ...] = (
    DocumentProfile(
        "boleta",
        "Boleta de Venta",
        "Sales Receipt",
        _RECEIPT_FIELDS,
        (ProfileRule("required_fields", ("issue_date", "total_amount")),),
        is_system_default=True,
    ),
    DocumentProfile(
        "factura",
        "Factura",
        "Invoice",
        _RECEIPT_FIELDS,
        (ProfileRule("required_fields", ("issuer_ruc", "issue_date", "total_amount")),),
        is_system_default=True,
    ),
)

RECEIPT_PROFILE_SLUGS: tuple[str, ...] = tuple(profile.slug for profile in BASE_PROFILES)
LEGACY_PROFILE_SLUGS: tuple[str, ...] = (
    "general-note",
    "invoice-receipt",
    "utility-rent-receipt",
    "legal-contract",
    "record-appointment",
)
LEGACY_PROFILE_MAPPING: dict[str, str] = {
    "general-note": "boleta",
    "invoice-receipt": "factura",
    "utility-rent-receipt": "factura",
    "legal-contract": "boleta",
    "record-appointment": "boleta",
}


def _slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_value).strip("-")
    if not slug:
        raise ValueError("profile name must produce a non-empty slug")
    return slug


def create_custom_profile(
    name_en: str,
    name_es: str,
    *,
    fields: tuple[ProfileField, ...] = (),
    rules: tuple[ProfileRule, ...] = (),
) -> DocumentProfile:
    if not name_en.strip() or not name_es.strip():
        raise ValueError("profile names must be non-empty")
    field_keys = [field.key for field in fields]
    if len(field_keys) != len(set(field_keys)):
        raise ValueError("duplicate field key")
    available = set(field_keys)
    for rule in rules:
        if rule.kind != "required_fields":
            raise ValueError("unsupported profile rule")
        if not set(rule.fields).issubset(available):
            raise ValueError("profile rule references an unknown field")
    return DocumentProfile(
        slug=_slugify(name_en),
        name_es=name_es.strip(),
        name_en=name_en.strip(),
        fields=tuple(fields),
        rules=tuple(rules),
    )
