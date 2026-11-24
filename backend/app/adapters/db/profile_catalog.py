"""Catálogo fijo de dos perfiles SUNAT y reconciliación de bases existentes.

La reasignación de documentos ocurre **antes** de borrar cualquier perfil, de
modo que no queden huérfanos y la operación sea idempotente.
"""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.adapters.db.models import Document, DocumentProfile, ProfileField
from app.domain.profiles import (
    BASE_PROFILES,
    LEGACY_PROFILE_MAPPING,
    RECEIPT_PROFILE_SLUGS,
)
from app.domain.profiles import (
    DocumentProfile as DomainProfile,
)


def _fields_for(profile: DomainProfile) -> list[ProfileField]:
    required = {key for rule in profile.rules for key in rule.fields}
    fields: list[ProfileField] = []
    for order, definition in enumerate(profile.fields):
        fields.append(
            ProfileField(
                id=str(uuid4()),
                key=definition.key,
                label_es=definition.label_es or definition.label,
                label_en=definition.label_en or definition.label,
                field_type=definition.field_type.value,
                required=definition.required,
                general_validator=definition.general_validator,
                profile_rule_json={"required_by_profile": definition.key in required},
                display_order=order,
            )
        )
    return fields


def reconcile_profile_catalog(session: Session) -> bool:
    """Deja exactamente ``boleta`` y ``factura``; devuelve si hubo cambios."""

    changed = False
    profiles = session.scalars(
        select(DocumentProfile).options(selectinload(DocumentProfile.fields))
    ).all()
    by_slug = {profile.slug: profile for profile in profiles}

    for profile in profiles:
        if profile.slug in RECEIPT_PROFILE_SLUGS:
            continue
        target_slug = LEGACY_PROFILE_MAPPING.get(profile.slug, "boleta")
        target = by_slug.get(target_slug)
        if target is None:
            definition = next(item for item in BASE_PROFILES if item.slug == target_slug)
            target = DocumentProfile(
                id=definition.slug,
                slug=definition.slug,
                name_es=definition.name_es,
                name_en=definition.name_en,
                is_system_default=True,
                fields=_fields_for(definition),
            )
            session.add(target)
            by_slug[target_slug] = target
            session.flush()
            changed = True
        reassigned = session.scalars(
            select(Document.id).where(Document.profile_id == profile.id)
        ).all()
        for document_id in reassigned:
            document = session.get(Document, document_id)
            if document is not None:
                document.profile_id = target.id
                changed = True
        session.flush()
        session.delete(profile)
        changed = True

    for definition in BASE_PROFILES:
        if definition.slug in by_slug:
            continue
        session.add(
            DocumentProfile(
                id=definition.slug,
                slug=definition.slug,
                name_es=definition.name_es,
                name_en=definition.name_en,
                is_system_default=True,
                fields=_fields_for(definition),
            )
        )
        changed = True

    if changed:
        session.flush()
    return changed


__all__ = ["reconcile_profile_catalog"]
