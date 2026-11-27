"""Create admins table

Revision ID: 7f1e2d3c4b5a
Revises: 03bc17b24784
Create Date: 2026-11-18
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7f1e2d3c4b5a"
down_revision: Union[str, Sequence[str], None] = "03bc17b24784"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "interviews",
        "total_questions",
        existing_type=sa.Integer(),
        server_default="5",
        existing_nullable=False,
    )
    op.create_table(
        "admins",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_admins_email", "admins", ["email"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_admins_email", table_name="admins")
    op.drop_table("admins")
    op.alter_column(
        "interviews",
        "total_questions",
        existing_type=sa.Integer(),
        server_default="10",
        existing_nullable=False,
    )
