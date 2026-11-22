from __future__ import annotations

from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

ProfileName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
FieldKey = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=100, pattern=r"^[a-zA-Z][a-zA-Z0-9_-]*$"
    ),
]
FieldLabel = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class StrictSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProfileFieldInput(StrictSchema):
    key: FieldKey
    label_es: FieldLabel
    label_en: FieldLabel
    field_type: str = Field(pattern="^(text|date|time|number|currency|identity_doc|boolean|enum)$")
    required: bool = False
    general_validator: str | None = Field(default=None, pattern="^(name)?$")
    identity_doc_type: str | None = Field(default=None, max_length=32)
    allowed_values: list[str] = Field(default_factory=list, max_length=100)


class ProfileRuleInput(StrictSchema):
    kind: str = Field(pattern="^required_fields$")
    fields: list[FieldKey] = Field(min_length=1, max_length=100)


class ProfileCreate(StrictSchema):
    name_es: ProfileName
    name_en: ProfileName
    description: str | None = Field(default=None, max_length=2000)
    fields: list[ProfileFieldInput] = Field(default_factory=list, max_length=100)
    rules: list[ProfileRuleInput] = Field(default_factory=list, max_length=100)


class ProfileUpdate(StrictSchema):
    name_es: ProfileName | None = None
    name_en: ProfileName | None = None
    description: str | None = Field(default=None, max_length=2000)
    fields: list[ProfileFieldInput] | None = Field(default=None, max_length=100)
    rules: list[ProfileRuleInput] | None = Field(default=None, max_length=100)


class ProfileFieldResponse(BaseModel):
    key: str
    label_es: str
    label_en: str
    field_type: str
    required: bool
    general_validator: str | None
    identity_doc_type: str | None = None
    allowed_values: list[str] = Field(default_factory=list)


class ProfileResponse(BaseModel):
    id: str
    slug: str
    name_es: str
    name_en: str
    description: str | None
    is_system_default: bool
    fields: list[ProfileFieldResponse]


class FieldCorrection(StrictSchema):
    key: FieldKey
    corrected_value: Any = None


class DocumentFieldsPatch(StrictSchema):
    fields: list[FieldCorrection] = Field(min_length=1, max_length=100)
    title: str | None = Field(default=None, max_length=300)
    document_date: str | None = Field(default=None, max_length=10)
