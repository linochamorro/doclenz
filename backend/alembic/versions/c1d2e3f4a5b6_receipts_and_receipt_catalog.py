"""receipts, receipt_items y catálogo fijo de dos perfiles SUNAT

Revision ID: c1d2e3f4a5b6
Revises: b19ac48ce6f2
Create Date: 2026-11-23

Idempotente: puede aplicarse dos veces sobre la misma base y sobre una base
poblada por F02..F05. Los documentos con perfiles heredados se reasignan antes
de eliminar esos perfiles, de modo que no quedan huérfanos.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import context, op

revision: str = "c1d2e3f4a5b6"
down_revision: str | Sequence[str] | None = "b19ac48ce6f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_PROFILES = (
    ("boleta", "Boleta de Venta", "Sales Receipt"),
    ("factura", "Factura", "Invoice"),
)
_FIELDS = (
    ("issuer_ruc", "RUC del emisor", "Issuer RUC", "identity_doc"),
    ("issuer_name", "Razón social del emisor", "Issuer name", "text"),
    ("issue_date", "Fecha de emisión", "Issue date", "date"),
    ("total_amount", "Total", "Total", "currency"),
)
_LEGACY_MAPPING = {
    "general-note": "boleta",
    "invoice-receipt": "factura",
    "utility-rent-receipt": "factura",
    "legal-contract": "boleta",
    "record-appointment": "boleta",
}


def _create_receipt_tables() -> None:
    offline = context.is_offline_mode()
    inspector = None if offline else sa.inspect(op.get_bind())
    if offline or not inspector.has_table("receipts"):
        op.create_table(
            "receipts",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("document_id", sa.String(length=36), nullable=False),
            sa.Column("receipt_type", sa.String(length=16), nullable=False),
            sa.Column("series", sa.String(length=16), nullable=True),
            sa.Column("correlative", sa.String(length=32), nullable=True),
            sa.Column("receipt_number", sa.String(length=64), nullable=True),
            sa.Column("issue_date", sa.Date(), nullable=True),
            sa.Column("issue_time", sa.String(length=16), nullable=True),
            sa.Column("due_date", sa.Date(), nullable=True),
            sa.Column("currency", sa.String(length=8), server_default="PEN", nullable=False),
            sa.Column("payment_method", sa.String(length=64), nullable=True),
            sa.Column("issuer_ruc", sa.String(length=16), nullable=True),
            sa.Column("issuer_name", sa.String(length=300), nullable=True),
            sa.Column("issuer_address", sa.Text(), nullable=True),
            sa.Column("customer_doc_type", sa.String(length=16), nullable=True),
            sa.Column("customer_doc_number", sa.String(length=32), nullable=True),
            sa.Column("customer_name", sa.String(length=300), nullable=True),
            sa.Column("customer_address", sa.Text(), nullable=True),
            sa.Column("subtotal", sa.Numeric(12, 2), nullable=True),
            sa.Column("tax_igv", sa.Numeric(12, 2), nullable=True),
            sa.Column("discount_amount", sa.Numeric(12, 2), nullable=True),
            sa.Column("other_charges", sa.Numeric(12, 2), nullable=True),
            sa.Column("total_amount", sa.Numeric(12, 2), nullable=True),
            sa.Column("extraction_confidence", sa.Float(), nullable=True),
            sa.Column(
                "is_manually_edited", sa.Boolean(), server_default=sa.false(), nullable=False
            ),
            sa.Column("validation_warnings_json", sa.JSON(), nullable=True),
            sa.Column("updated_by", sa.String(length=36), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("(CURRENT_TIMESTAMP)"),
                nullable=False,
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("(CURRENT_TIMESTAMP)"),
                nullable=False,
            ),
            sa.CheckConstraint("receipt_type IN ('boleta', 'factura')", name="ck_receipts_type"),
            sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["updated_by"], ["users.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("document_id"),
        )
        with op.batch_alter_table("receipts", schema=None) as batch_op:
            batch_op.create_index("ix_receipts_document_id", ["document_id"], unique=False)
            batch_op.create_index("ix_receipts_issuer_ruc", ["issuer_ruc"], unique=False)
            batch_op.create_index("ix_receipts_number", ["receipt_number"], unique=False)
            batch_op.create_index(
                "ix_receipts_type_date", ["receipt_type", "issue_date"], unique=False
            )
    if offline or not inspector.has_table("receipt_items"):
        op.create_table(
            "receipt_items",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("receipt_id", sa.String(length=36), nullable=False),
            sa.Column("line_number", sa.Integer(), nullable=False),
            sa.Column("quantity", sa.Numeric(12, 3), nullable=True),
            sa.Column("unit", sa.String(length=32), nullable=True),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("unit_price", sa.Numeric(12, 2), nullable=True),
            sa.Column("line_total", sa.Numeric(12, 2), nullable=True),
            sa.CheckConstraint("line_number >= 1", name="ck_receipt_items_line_number"),
            sa.CheckConstraint("length(description) > 0", name="ck_receipt_items_description"),
            sa.ForeignKeyConstraint(["receipt_id"], ["receipts.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("receipt_id", "line_number", name="uq_receipt_items_number"),
        )
        with op.batch_alter_table("receipt_items", schema=None) as batch_op:
            batch_op.create_index("ix_receipt_items_receipt_id", ["receipt_id"], unique=False)


def _reconcile_profiles() -> None:
    json_value = (
        "CAST(:rule_json AS json)"
        if op.get_bind().dialect.name == "postgresql"
        else ":rule_json"
    )
    for slug, name_es, name_en in _PROFILES:
        op.execute(
            sa.text(
                "INSERT INTO document_profiles "
                "(id, slug, name_es, name_en, is_system_default, created_at) "
                "VALUES (:slug, :slug, :name_es, :name_en, TRUE, CURRENT_TIMESTAMP) "
                "ON CONFLICT (id) DO NOTHING"
            ).bindparams(slug=slug, name_es=name_es, name_en=name_en)
        )
        for index, (key, label_es, label_en, field_type) in enumerate(_FIELDS):
            op.execute(
                sa.text(
                    "INSERT INTO profile_fields "
                    "(id, profile_id, key, label_es, label_en, field_type, required, "
                    "profile_rule_json, display_order) "
                    "SELECT :id, :slug, :key, :label_es, :label_en, :field_type, FALSE, "
                    f"{json_value}, "
                    ":display_order "
                    "WHERE NOT EXISTS (SELECT 1 FROM profile_fields "
                    "WHERE profile_id = :slug AND key = :key)"
                ).bindparams(
                    id=f"{slug}-{key}",
                    slug=slug,
                    key=key,
                    label_es=label_es,
                    label_en=label_en,
                    field_type=field_type,
                    rule_json='{"required_by_profile": false}',
                    display_order=index,
                )
            )

    for legacy, target in _LEGACY_MAPPING.items():
        op.execute(
            sa.text(
                "UPDATE documents SET profile_id = :target WHERE profile_id = :legacy"
            ).bindparams(target=target, legacy=legacy)
        )
    op.execute(
        sa.text(
            "UPDATE documents SET profile_id = 'boleta' "
            "WHERE profile_id NOT IN ('boleta', 'factura')"
        )
    )
    op.execute(
        sa.text(
            "DELETE FROM profile_fields WHERE profile_id NOT IN ('boleta', 'factura')"
        )
    )
    op.execute(
        sa.text("DELETE FROM document_profiles WHERE id NOT IN ('boleta', 'factura')")
    )


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        op.execute("PRAGMA foreign_keys=ON")
    _create_receipt_tables()
    _reconcile_profiles()


def downgrade() -> None:
    op.drop_table("receipt_items")
    op.drop_table("receipts")
    for slug, name_es, name_en in (
        ("general-note", "General / Nota / Apunte", "General / Note"),
        ("invoice-receipt", "Factura / Comprobante", "Invoice / Receipt"),
        ("utility-rent-receipt", "Recibo de servicio / Alquiler", "Utility / Rent receipt"),
        ("legal-contract", "Documento legal / Contrato", "Legal document / Contract"),
        ("record-appointment", "Historia / Registro / Cita", "Record / Appointment"),
    ):
        op.execute(
            sa.text(
                "INSERT INTO document_profiles "
                "(id, slug, name_es, name_en, is_system_default, created_at) "
                "VALUES (:slug, :slug, :name_es, :name_en, TRUE, CURRENT_TIMESTAMP) "
                "ON CONFLICT (id) DO NOTHING"
            ).bindparams(slug=slug, name_es=name_es, name_en=name_en)
        )
    op.execute(sa.text("UPDATE documents SET profile_id = 'general-note'"))
