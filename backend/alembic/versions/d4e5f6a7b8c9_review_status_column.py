"""review_status en documents

Revision ID: d4e5f6a7b8c9
Revises: c1d2e3f4a5b6
Create Date: 2026-11-26

Añade la columna ``review_status`` (``String(16)``, no nula,
``server_default="confirmed"``, CHECK ``draft`` | ``confirmed``) a
``documents``, compatible con SQLite (batch) y PostgreSQL.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d4e5f6a7b8c9"
down_revision: str | Sequence[str] | None = "c1d2e3f4a5b6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_CHECK_NAME = "ck_documents_review_status"
_CHECK_SQL = "review_status IN ('draft', 'confirmed')"


def _base_columns() -> list[sa.Column]:
    """Columnas de ``documents`` sin ``review_status`` (nuevas instancias).

    Incluye ``server_default`` para que la recreación de tabla en batch
    (SQLite) conserve los valores por defecto de la base de datos.
    """
    return [
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("profile_id", sa.String(length=36), nullable=False),
        sa.Column("uploaded_by", sa.String(length=36), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("original_filename", sa.String(length=512), nullable=False),
        sa.Column("mime_type", sa.String(length=160), nullable=False),
        sa.Column("detected_format", sa.String(length=32), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("storage_rel_path", sa.String(length=1024), nullable=False),
        sa.Column("document_date", sa.Date(), nullable=True),
        sa.Column(
            "ocr_status",
            sa.String(length=16),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("ocr_engine", sa.String(length=80), nullable=True),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
        ),
    ]


def _review_status_column() -> sa.Column:
    return sa.Column(
        "review_status",
        sa.String(length=16),
        nullable=False,
        server_default="confirmed",
    )


# Espejo de la tabla antes de esta revisión (sin review_status).
_DOCUMENTS_BEFORE = sa.Table("documents", sa.MetaData(), *_base_columns())

# Espejo de la tabla después de esta revisión (con review_status + CHECK).
_DOCUMENTS_AFTER = sa.Table(
    "documents",
    sa.MetaData(),
    *_base_columns(),
    _review_status_column(),
    sa.CheckConstraint(_CHECK_SQL, name=_CHECK_NAME),
)


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.add_column("documents", _review_status_column())
        op.create_check_constraint(_CHECK_NAME, "documents", _CHECK_SQL)
    else:
        with op.batch_alter_table(
            "documents", schema=None, copy_from=_DOCUMENTS_BEFORE
        ) as batch_op:
            batch_op.add_column(_review_status_column())
            batch_op.create_check_constraint(_CHECK_NAME, _CHECK_SQL)
            batch_op.create_index(
                "ix_documents_profile_date",
                ["profile_id", "document_date"],
                unique=False,
            )
            batch_op.create_index(
                batch_op.f("ix_documents_uploaded_by"),
                ["uploaded_by"],
                unique=False,
            )


def downgrade() -> None:
    """Downgrade schema."""
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.drop_constraint(_CHECK_NAME, "documents", type_="check")
        op.drop_column("documents", "review_status")
    else:
        with op.batch_alter_table(
            "documents", schema=None, copy_from=_DOCUMENTS_AFTER
        ) as batch_op:
            batch_op.drop_constraint(_CHECK_NAME, type_="check")
            batch_op.drop_column("review_status")
            batch_op.create_index(
                "ix_documents_profile_date",
                ["profile_id", "document_date"],
                unique=False,
            )
            batch_op.create_index(
                batch_op.f("ix_documents_uploaded_by"),
                ["uploaded_by"],
                unique=False,
            )
