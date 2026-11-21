"""add per-user auth session version

Revision ID: b19ac48ce6f2
Revises: a7ef2dbdf480
Create Date: 2026-11-21

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b19ac48ce6f2"
down_revision: str | Sequence[str] | None = "a7ef2dbdf480"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("session_version", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("users", "session_version")
