
"""create interviews table

Revision ID: 2f02051072d3
Revises: c1a2b3d4e5f6
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "2f02051072d3"
down_revision: Union[str, Sequence[str], None] = "c1a2b3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the interviews table and its indexes."""
    op.create_table(
        "interviews",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("candidate_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=150), nullable=False),
        sa.Column(
            "status",
            sa.String(length=30),
            server_default="created",
            nullable=False,
        ),
        sa.Column(
            "total_questions",
            sa.Integer(),
            server_default="10",
            nullable=False,
        ),
        sa.Column(
            "current_question_index",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column("configuration", sa.JSON(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidates.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_interviews_candidate_id",
        "interviews",
        ["candidate_id"],
        unique=False,
    )
    op.create_index(
        "ix_interviews_candidate_status",
        "interviews",
        ["candidate_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_interviews_status",
        "interviews",
        ["status"],
        unique=False,
    )


def downgrade() -> None:
    """Remove only the interviews table and its indexes."""
    op.drop_index("ix_interviews_status", table_name="interviews")
    op.drop_index(
        "ix_interviews_candidate_status",
        table_name="interviews",
    )
    op.drop_index(
        "ix_interviews_candidate_id",
        table_name="interviews",
    )
    op.drop_table("interviews")
