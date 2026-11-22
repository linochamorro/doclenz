"""Profile CRUD and profile-scoped document-field correction endpoints."""

from __future__ import annotations

import re
from datetime import date
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.adapters.db.models import (
    Document,
    DocumentFieldValue,
    User,
)
from app.adapters.db.models import (
    DocumentProfile as PersistedProfile,
)
from app.adapters.db.models import (
    ProfileField as PersistedField,
)
from app.core.dependencies import current_user, database_session, require_admin
from app.domain.profiles import BASE_PROFILES, FieldType, ProfileField, ProfileRule
from app.domain.validation import validate_profile_values
from app.modules.ingestion.schemas import DocumentDetailResponse
from app.modules.profiles.schemas import (
    DocumentFieldsPatch,
    ProfileCreate,
    ProfileFieldInput,
    ProfileFieldResponse,
    ProfileResponse,
    ProfileRuleInput,
    ProfileUpdate,
)

profiles_router = APIRouter(prefix="/profiles", tags=["profiles"])


def ensure_base_profiles(session: Session) -> None:
    """Insert missing built-in profiles and fields without overwriting user data."""
    existing = set(session.scalars(select(PersistedProfile.slug)).all())
    for profile in BASE_PROFILES:
        if profile.slug in existing:
            continue
        persisted = PersistedProfile(
            id=profile.slug,
            slug=profile.slug,
            name_es=profile.name_es,
            name_en=profile.name_en,
            is_system_default=True,
        )
        required_keys = {key for rule in profile.rules for key in rule.fields}
        for order, definition in enumerate(profile.fields):
            persisted.fields.append(
                PersistedField(
                    id=str(uuid4()),
                    key=definition.key,
                    label_es=definition.label_es or definition.label,
                    label_en=definition.label_en or definition.label,
                    field_type=definition.field_type.value,
                    required=definition.required,
                    general_validator=definition.general_validator,
                    profile_rule_json={"required_by_profile": definition.key in required_keys},
                    display_order=order,
                )
            )
        session.add(persisted)
    if len(existing) < len(BASE_PROFILES):
        session.commit()


def _profile_field_response(field: PersistedField) -> ProfileFieldResponse:
    metadata = field.profile_rule_json or {}
    return ProfileFieldResponse(
        key=field.key,
        label_es=field.label_es,
        label_en=field.label_en,
        field_type=field.field_type,
        required=field.required or bool(metadata.get("required_by_profile")),
        general_validator=field.general_validator,
        identity_doc_type=metadata.get("identity_doc_type"),
        allowed_values=list(metadata.get("allowed_values", [])),
    )


def _profile_response(profile: PersistedProfile) -> ProfileResponse:
    return ProfileResponse(
        id=profile.id,
        slug=profile.slug,
        name_es=profile.name_es,
        name_en=profile.name_en,
        description=profile.description,
        is_system_default=profile.is_system_default,
        fields=[_profile_field_response(field) for field in profile.fields],
    )


def _validated_fields(
    field_inputs: list[ProfileFieldInput],
    rules_payload: list[Any],
) -> tuple[list[PersistedField], set[str]]:
    keys = [field.key for field in field_inputs]
    if len(keys) != len(set(keys)):
        raise HTTPException(status_code=422, detail={"code": "DUPLICATE_PROFILE_FIELD"})
    available = set(keys)
    required_keys: set[str] = set()
    for rule in rules_payload:
        if rule.kind != "required_fields" or not set(rule.fields).issubset(available):
            raise HTTPException(status_code=422, detail={"code": "INVALID_PROFILE_RULE"})
        required_keys.update(rule.fields)
    fields = []
    for order, field in enumerate(field_inputs):
        try:
            FieldType(field.field_type)
        except ValueError as error:
            raise HTTPException(status_code=422, detail={"code": "INVALID_FIELD_TYPE"}) from error
        if field.field_type == "enum" and not field.allowed_values:
            raise HTTPException(status_code=422, detail={"code": "ENUM_VALUES_REQUIRED"})
        fields.append(
            PersistedField(
                id=str(uuid4()),
                key=field.key,
                label_es=field.label_es,
                label_en=field.label_en,
                field_type=field.field_type,
                required=field.required,
                general_validator=field.general_validator,
                profile_rule_json={
                    "required_by_profile": field.key in required_keys,
                    "identity_doc_type": field.identity_doc_type,
                    "allowed_values": field.allowed_values,
                },
                display_order=order,
            )
        )
    return fields, required_keys


def profile_definitions(profile: PersistedProfile) -> tuple[list[ProfileField], list[ProfileRule]]:
    field_defs: list[ProfileField] = []
    for field in profile.fields:
        metadata = field.profile_rule_json or {}
        field_defs.append(
            ProfileField(
                key=field.key,
                label=field.label_en,
                label_es=field.label_es,
                label_en=field.label_en,
                field_type=FieldType(field.field_type),
                required=field.required or bool(metadata.get("required_by_profile")),
                general_validator=field.general_validator,
                identity_doc_type=metadata.get("identity_doc_type"),
                allowed_values=tuple(metadata.get("allowed_values", [])),
            )
        )
    required = tuple(field.key for field in field_defs if field.required)
    rules = [ProfileRule("required_fields", required)] if required else []
    return field_defs, rules


def extract_profile_values(profile: PersistedProfile, text: str) -> dict[str, str]:
    """Extract simple label-prefixed lines without applying another profile's rules."""
    values: dict[str, str] = {}
    for field in profile.fields:
        labels = (field.label_es, field.label_en, field.key.replace("_", " "))
        for label in labels:
            match = re.search(rf"(?im)^\s*{re.escape(label)}\s*[:#-]\s*(.+?)\s*$", text)
            if match:
                values[field.key] = match.group(1).strip()
                break
    return values


def validation_by_key(
    profile: PersistedProfile, values: dict[str, Any]
) -> dict[str, tuple[str, ...]]:
    definitions, rules = profile_definitions(profile)
    errors = validate_profile_values(definitions, values, rules)
    for definition in definitions:
        value = values.get(definition.key)
        if (
            value is not None
            and definition.field_type is FieldType.TEXT
            and not isinstance(value, str)
        ):
            field_errors = list(errors.get(definition.key, ()))
            field_errors = [code for code in field_errors if code != "invalid_name"]
            field_errors.append("invalid_text")
            errors[definition.key] = tuple(dict.fromkeys(field_errors))
    return errors


@profiles_router.get("", response_model=list[ProfileResponse])
def list_profiles(
    _: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
) -> list[ProfileResponse]:
    ensure_base_profiles(session)
    profiles = session.scalars(
        select(PersistedProfile)
        .options(selectinload(PersistedProfile.fields))
        .order_by(PersistedProfile.name_es)
    ).all()
    return [_profile_response(profile) for profile in profiles]


@profiles_router.get("/{profile_id}", response_model=ProfileResponse)
def get_profile(
    profile_id: str,
    _: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
) -> ProfileResponse:
    ensure_base_profiles(session)
    profile = session.scalar(
        select(PersistedProfile)
        .options(selectinload(PersistedProfile.fields))
        .where((PersistedProfile.id == profile_id) | (PersistedProfile.slug == profile_id))
    )
    if profile is None:
        raise HTTPException(status_code=404, detail={"code": "PROFILE_NOT_FOUND"})
    return _profile_response(profile)


@profiles_router.post("", response_model=ProfileResponse, status_code=201)
def create_profile(
    payload: ProfileCreate,
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
) -> ProfileResponse:
    from app.domain.profiles import _slugify

    try:
        slug = _slugify(payload.name_en)
    except ValueError as error:
        raise HTTPException(status_code=422, detail={"code": "INVALID_PROFILE_NAME"}) from error
    fields, _required_keys = _validated_fields(payload.fields, payload.rules)
    profile = PersistedProfile(
        id=str(uuid4()),
        slug=slug,
        name_es=payload.name_es,
        name_en=payload.name_en,
        description=payload.description,
        is_system_default=False,
        fields=fields,
    )
    session.add(profile)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(status_code=409, detail={"code": "PROFILE_EXISTS"}) from error
    session.refresh(profile)
    return _profile_response(profile)


@profiles_router.patch("/{profile_id}", response_model=ProfileResponse)
def update_profile(
    profile_id: str,
    payload: ProfileUpdate,
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
) -> ProfileResponse:
    profile = session.scalar(
        select(PersistedProfile)
        .options(selectinload(PersistedProfile.fields))
        .where((PersistedProfile.id == profile_id) | (PersistedProfile.slug == profile_id))
    )
    if profile is None:
        raise HTTPException(status_code=404, detail={"code": "PROFILE_NOT_FOUND"})
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=422, detail={"code": "EMPTY_UPDATE"})
    if "fields" in updates and updates["fields"] is not None:
        field_inputs = [ProfileFieldInput.model_validate(item) for item in updates["fields"]]
        if payload.rules is None:
            required_keys = [
                field.key
                for field in profile.fields
                if field.required
                or bool((field.profile_rule_json or {}).get("required_by_profile"))
            ]
            rule_inputs = (
                [ProfileRuleInput(kind="required_fields", fields=required_keys)]
                if required_keys
                else []
            )
        else:
            rule_inputs = payload.rules
        profile.fields = _validated_fields(field_inputs, rule_inputs)[0]
    elif "rules" in updates and payload.rules is not None:
        field_inputs = [
            ProfileFieldInput(
                key=field.key,
                label_es=field.label_es,
                label_en=field.label_en,
                field_type=field.field_type,
                required=field.required,
                general_validator=field.general_validator,
                identity_doc_type=(field.profile_rule_json or {}).get("identity_doc_type"),
                allowed_values=(field.profile_rule_json or {}).get("allowed_values", []),
            )
            for field in profile.fields
        ]
        profile.fields = _validated_fields(field_inputs, payload.rules)[0]
    if updates.get("name_en") is not None and not profile.is_system_default:
        from app.domain.profiles import _slugify

        try:
            profile.slug = _slugify(updates["name_en"])
        except ValueError as error:
            raise HTTPException(status_code=422, detail={"code": "INVALID_PROFILE_NAME"}) from error
    for field in ("name_es", "name_en", "description"):
        if field in updates:
            setattr(profile, field, updates[field])
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(status_code=409, detail={"code": "PROFILE_EXISTS"}) from error
    session.refresh(profile)
    profile = session.scalar(
        select(PersistedProfile)
        .options(selectinload(PersistedProfile.fields))
        .where(PersistedProfile.id == profile.id)
    )
    assert profile is not None
    return _profile_response(profile)


@profiles_router.delete("/{profile_id}", status_code=204)
def delete_profile(
    profile_id: str,
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
) -> None:
    profile = session.scalar(
        select(PersistedProfile).where(
            (PersistedProfile.id == profile_id) | (PersistedProfile.slug == profile_id)
        )
    )
    if profile is None:
        raise HTTPException(status_code=404, detail={"code": "PROFILE_NOT_FOUND"})
    if profile.is_system_default:
        raise HTTPException(status_code=409, detail={"code": "SYSTEM_PROFILE_PROTECTED"})
    count = session.scalar(
        select(func.count()).select_from(Document).where(Document.profile_id == profile.id)
    )
    if count:
        raise HTTPException(status_code=409, detail={"code": "PROFILE_IN_USE"})
    session.delete(profile)
    session.commit()


def patch_document_fields(
    document_id: str,
    payload: DocumentFieldsPatch,
    user: User,
    session: Session,
) -> DocumentDetailResponse:
    document = session.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail={"code": "DOCUMENT_NOT_FOUND"})
    profile = session.scalar(
        select(PersistedProfile)
        .options(selectinload(PersistedProfile.fields))
        .where(PersistedProfile.id == document.profile_id)
    )
    if profile is None:
        raise HTTPException(status_code=409, detail={"code": "DOCUMENT_PROFILE_MISSING"})
    if payload.title is not None:
        document.title = payload.title.strip() or document.title
    if payload.document_date is not None:
        try:
            document.document_date = date.fromisoformat(payload.document_date)
        except ValueError as error:
            raise HTTPException(
                status_code=422, detail={"code": "INVALID_DOCUMENT_DATE"}
            ) from error
    persisted_values = session.scalars(
        select(DocumentFieldValue).where(DocumentFieldValue.document_id == document_id)
    ).all()
    by_key = {row.field_key: row for row in persisted_values}
    allowed = {field.key for field in profile.fields}
    if any(correction.key not in allowed for correction in payload.fields):
        raise HTTPException(status_code=422, detail={"code": "UNKNOWN_PROFILE_FIELD"})
    correction_keys = [correction.key for correction in payload.fields]
    if len(correction_keys) != len(set(correction_keys)):
        raise HTTPException(status_code=422, detail={"code": "DUPLICATE_FIELD_CORRECTION"})
    corrections = {correction.key: correction.corrected_value for correction in payload.fields}
    effective: dict[str, Any] = {}
    for field in profile.fields:
        row = by_key.get(field.key)
        effective[field.key] = (
            corrections[field.key]
            if field.key in corrections
            else (
                row.corrected_value
                if row and row.is_manually_edited
                else row.extracted_value
                if row
                else None
            )
        )
    errors = validation_by_key(profile, effective)
    for field in profile.fields:
        row = by_key.get(field.key)
        if row is None:
            row = DocumentFieldValue(id=str(uuid4()), document_id=document_id, field_key=field.key)
            session.add(row)
            by_key[field.key] = row
        if field.key in corrections:
            row.corrected_value = corrections[field.key]
            row.is_manually_edited = True
            row.updated_by = user.id
        row.validation_errors_json = list(errors.get(field.key, ()))
        row.validation_status = "invalid" if errors.get(field.key) else "valid"
    document.updated_at = func.now()
    session.commit()
    session.refresh(document)
    from app.modules.ingestion.routes import _detail

    return _detail(document, user, session)
