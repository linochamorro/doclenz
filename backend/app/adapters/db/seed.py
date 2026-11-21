"""Idempotent local demo seed for the first admin, user and base profiles."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.db.models import (
    DocumentProfile as PersistedProfile,
)
from app.adapters.db.models import (
    ProfileField as PersistedField,
)
from app.adapters.db.models import (
    SystemSettings,
    User,
)
from app.domain.profiles import BASE_PROFILES


def seed_database(
    sessions: sessionmaker[Session],
    admin_password_hash: str,
    user_password_hash: str,
) -> None:
    if not admin_password_hash.strip() or not user_password_hash.strip():
        raise ValueError("seed password hashes must be supplied by the caller")

    with sessions.begin() as session:
        dialect_name = session.bind.dialect.name if session.bind else "sqlite"
        insert = pg_insert if dialect_name == "postgresql" else sqlite_insert
        session.execute(
            insert(SystemSettings)
            .values(id="default", storage_path="data/documents", quota_bytes=2 * 1024**3)
            .on_conflict_do_nothing(index_elements=[SystemSettings.id])
        )
        admin_exists = session.scalar(select(User.id).where(User.username == "admin"))
        if admin_exists is None:
            session.execute(
                insert(User)
                .values(
                    id="admin",
                    username="admin",
                    display_name="Administrator",
                    password_hash=admin_password_hash,
                    role="admin",
                    is_active=True,
                    preferred_language="es",
                    preferred_theme="light",
                )
                .on_conflict_do_nothing(index_elements=[User.username])
            )
        user_exists = session.scalar(select(User.id).where(User.username == "user"))
        if user_exists is None:
            session.execute(
                insert(User)
                .values(
                    id="user",
                    username="user",
                    display_name="User",
                    password_hash=user_password_hash,
                    role="user",
                    is_active=True,
                    preferred_language="es",
                    preferred_theme="light",
                )
                .on_conflict_do_nothing(index_elements=[User.username])
            )

        existing_slugs = {slug for (slug,) in session.query(PersistedProfile.slug).all()}
        for profile in BASE_PROFILES:
            if profile.slug in existing_slugs:
                continue
            persisted = PersistedProfile(
                id=profile.slug,
                slug=profile.slug,
                name_es=profile.name_es,
                name_en=profile.name_en,
                is_system_default=True,
            )
            for order, field in enumerate(profile.fields):
                persisted.fields.append(
                    PersistedField(
                        id=str(uuid4()),
                        key=field.key,
                        label_es=field.label_es or field.label,
                        label_en=field.label_en or field.label,
                        field_type=field.field_type.value,
                        required=field.required,
                        general_validator=field.general_validator,
                        profile_rule_json={"required_by_profile": True}
                        if any(field.key in rule.fields for rule in profile.rules)
                        else None,
                        display_order=order,
                    )
                )
            session.add(persisted)
