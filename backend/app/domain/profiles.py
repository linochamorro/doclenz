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


_INVOICE_FIELDS = (
    ProfileField(
        "supplier_name",
        "Supplier",
        FieldType.TEXT,
        label_es="Proveedor",
        label_en="Supplier",
        general_validator="name",
    ),
    ProfileField(
        "supplier_tax_id",
        "Tax identity",
        FieldType.IDENTITY_DOC,
        label_es="Documento de identidad fiscal",
        label_en="Tax identity",
    ),
    ProfileField(
        "issue_date",
        "Issue date",
        FieldType.DATE,
        label_es="Fecha de emisión",
        label_en="Issue date",
    ),
    ProfileField("total", "Total", FieldType.CURRENCY, label_es="Total", label_en="Total"),
)
BASE_PROFILES: tuple[DocumentProfile, ...] = (
    DocumentProfile(
        "general-note",
        "General / Nota / Apunte",
        "General / Note",
        (ProfileField("title", "Title", FieldType.TEXT, label_es="Título", label_en="Title"),),
        is_system_default=True,
    ),
    DocumentProfile(
        "invoice-receipt",
        "Factura / Comprobante",
        "Invoice / Receipt",
        _INVOICE_FIELDS,
        (ProfileRule("required_fields", ("supplier_tax_id", "issue_date", "total")),),
        True,
    ),
    DocumentProfile(
        "utility-rent-receipt",
        "Recibo de servicio / Alquiler",
        "Utility / Rent receipt",
        (
            ProfileField(
                "provider", "Provider", FieldType.TEXT, label_es="Proveedor", label_en="Provider"
            ),
            ProfileField("period", "Period", FieldType.DATE, label_es="Periodo", label_en="Period"),
            ProfileField("total", "Total", FieldType.CURRENCY, label_es="Total", label_en="Total"),
        ),
        is_system_default=True,
    ),
    DocumentProfile(
        "legal-contract",
        "Documento legal / Contrato",
        "Legal document / Contract",
        (
            ProfileField("title", "Title", FieldType.TEXT, label_es="Título", label_en="Title"),
            ProfileField(
                "effective_date",
                "Effective date",
                FieldType.DATE,
                label_es="Fecha de vigencia",
                label_en="Effective date",
            ),
            ProfileField(
                "parties", "Parties", FieldType.TEXT, label_es="Partes", label_en="Parties"
            ),
        ),
        is_system_default=True,
    ),
    DocumentProfile(
        "record-appointment",
        "Historia / Registro / Cita",
        "Record / Appointment",
        (
            ProfileField(
                "person",
                "Person",
                FieldType.TEXT,
                label_es="Persona",
                label_en="Person",
                general_validator="name",
            ),
            ProfileField("date", "Date", FieldType.DATE, label_es="Fecha", label_en="Date"),
            ProfileField("time", "Time", FieldType.TIME, label_es="Hora", label_en="Time"),
            ProfileField("notes", "Notes", FieldType.TEXT, label_es="Notas", label_en="Notes"),
        ),
        is_system_default=True,
    ),
)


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
