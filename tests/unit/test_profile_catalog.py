"""Reconciliación del catálogo fijo sobre bases pobladas por fases anteriores."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.adapters.db.engine import make_session_factory
from app.adapters.db.models import (
    Base,
    Document,
    DocumentProfile,
    ProfileField,
    SystemSettings,
    User,
)
from app.adapters.db.profile_catalog import reconcile_profile_catalog


def _legacy_database() -> sessionmaker:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    sessions: sessionmaker = make_session_factory(engine)
    with sessions.begin() as session:
        session.add_all(
            [
                User(
                    id="admin",
                    username="admin",
                    display_name="Admin",
                    password_hash="x",
                    role="admin",
                    is_active=True,
                ),
                SystemSettings(id="default"),
            ]
        )
        for slug in ("general-note", "invoice-receipt", "legal-contract"):
            session.add(
                DocumentProfile(
                    id=slug,
                    slug=slug,
                    name_es=slug,
                    name_en=slug,
                    is_system_default=True,
                    fields=[
                        ProfileField(
                            id=f"{slug}-field",
                            profile_id=slug,
                            key="legacy",
                            label_es="Legacy",
                            label_en="Legacy",
                            field_type="text",
                        )
                    ],
                )
            )
        session.flush()
        session.add(
            Document(
                id=str(uuid4()),
                profile_id="invoice-receipt",
                uploaded_by="admin",
                title="Legacy",
                original_filename="legacy.pdf",
                mime_type="application/pdf",
                detected_format="pdf",
                size_bytes=1,
                sha256="0" * 64,
                storage_rel_path="legacy",
            )
        )
    return sessions


def test_reconciliation_reassigns_before_deleting_legacy_profiles() -> None:
    sessions = _legacy_database()

    with sessions.begin() as session:
        changed = reconcile_profile_catalog(session)

    assert changed is True
    with sessions() as session:
        slugs = set(session.scalars(select(DocumentProfile.slug)).all())
        document = session.scalar(select(Document))
        assert slugs == {"boleta", "factura"}
        assert document is not None
        assert document.profile_id == "factura"
        assert session.scalars(select(ProfileField)).all() != []


def test_reconciliation_is_idempotent() -> None:
    sessions = _legacy_database()

    with sessions.begin() as session:
        reconcile_profile_catalog(session)
    with sessions.begin() as session:
        changed = reconcile_profile_catalog(session)

    assert changed is False
    with sessions() as session:
        assert len(session.scalars(select(DocumentProfile)).all()) == 2
