
"""link interviews to resumes

Revision ID: 03bc17b24784
Revises: 894d215066ad
Create Date: 2026-11-04 15:54:15.568878

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "03bc17b24784"
down_revision: Union[str, Sequence[str], None] = "894d215066ad"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add optional resume reference to interviews."""

    op.add_column(
        "interviews",
        sa.Column("resume_id", sa.Uuid(), nullable=True),
    )

    op.create_index(
        "ix_interviews_resume_id",
        "interviews",
        ["resume_id"],
        unique=False,
    )

    op.create_foreign_key(
        "fk_interviews_resume_id_resumes",
        "interviews",
        "resumes",
        ["resume_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    """Remove resume reference from interviews."""

    op.drop_constraint(
        "fk_interviews_resume_id_resumes",
        "interviews",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_interviews_resume_id",
        table_name="interviews",
    )

    op.drop_column(
        "interviews",
        "resume_id",
    )
