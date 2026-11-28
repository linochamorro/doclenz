"""Perfiles fijos de solo lectura y corrección de campos heredados.

El catálogo contiene exactamente ``boleta`` y ``factura``; la creación,
edición y borrado de perfiles están deshabilitados (PRE-05).
"""

from __future__ import annotations

import re
from datetime import date
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.adapters.db.models import (
    Document,
    DocumentFieldValue,
    User,
)
from app.adapters.db.models import (
    DocumentProfile as PersistedProfile,
)
from app.adapters.db.profile_catalog import reconcile_profile_catalog
from app.core.config import Settings
from app.core.dependencies import (
    current_user,
    database_session,
    request_settings,
    require_cookie_write_origin,
)
from app.domain.profiles import FieldType, ProfileField, ProfileRule
from app.domain.validation import validate_profile_values
from app.modules.ingestion.schemas import DocumentDetailResponse
from app.modules.profiles.schemas import (
    DocumentFieldsPatch,
    ProfileFieldResponse,
    ProfileResponse,
)

profiles_router = APIRouter(prefix="/profiles", tags=["profiles"])


def ensure_base_profiles(session: Session) -> None:
    """Garantiza el catálogo fijo de dos perfiles, reasignando documentos legacy."""

    if reconcile_profile_catalog(session):
        session.commit()


def _profile_field_response(field: Any) -> ProfileFieldResponse:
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
    """Extracción heredada por etiquetas, conservada para campos históricos."""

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


def _profile_mutation_disabled() -> HTTPException:
    return HTTPException(status_code=403, detail={"code": "PROFILE_MUTATION_DISABLED"})


@profiles_router.post("", status_code=403, include_in_schema=False)
def create_profile_disabled(
    request: Request,
    _: Annotated[User, Depends(current_user)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> None:
    require_cookie_write_origin(request, app_settings)
    raise _profile_mutation_disabled()


@profiles_router.patch("/{profile_id}", status_code=403, include_in_schema=False)
def update_profile_disabled(
    profile_id: str,
    request: Request,
    _: Annotated[User, Depends(current_user)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> None:
    del profile_id
    require_cookie_write_origin(request, app_settings)
    raise _profile_mutation_disabled()


@profiles_router.delete("/{profile_id}", status_code=403, include_in_schema=False)
def delete_profile_disabled(
    profile_id: str,
    request: Request,
    _: Annotated[User, Depends(current_user)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> None:
    del profile_id
    require_cookie_write_origin(request, app_settings)
    raise _profile_mutation_disabled()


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
