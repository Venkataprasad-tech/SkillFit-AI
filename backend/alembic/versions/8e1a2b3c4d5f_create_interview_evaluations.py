"""create interview evaluations table

Revision ID: 8e1a2b3c4d5f
Revises: c1a2b3d4e5f6
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8e1a2b3c4d5f"
down_revision: Union[str, Sequence[str], None] = "7f1e2d3c4b5a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "interview_evaluations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("interview_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=30), server_default="PENDING", nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=True),
        sa.Column("answer_correctness_score", sa.Float(), nullable=True),
        sa.Column("technical_knowledge_score", sa.Float(), nullable=True),
        sa.Column("reasoning_score", sa.Float(), nullable=True),
        sa.Column("communication_score", sa.Float(), nullable=True),
        sa.Column("role_alignment_score", sa.Float(), nullable=True),
        sa.Column("dimension_explanations", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("question_evaluations", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("strengths", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("weaknesses", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("technical_skill_gaps", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("suggested_improvements", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("insufficient_evidence_warnings", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("summary", sa.Text(), server_default="", nullable=False),
        sa.Column("model_name", sa.String(length=150), nullable=False),
        sa.Column("model_version", sa.String(length=150), nullable=True),
        sa.Column("weights", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("metadata_json", sa.JSON(), server_default="{}", nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidates.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["interview_id"], ["interviews.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("interview_id"),
    )
    op.create_index("ix_interview_evaluations_interview_id", "interview_evaluations", ["interview_id"])
    op.create_index("ix_interview_evaluations_candidate_id", "interview_evaluations", ["candidate_id"])
    op.create_index("ix_interview_evaluations_status", "interview_evaluations", ["status"])
    op.create_index(
        "ix_interview_evaluations_candidate_status",
        "interview_evaluations",
        ["candidate_id", "status"],
    )


def downgrade() -> None:
    op.drop_index("ix_interview_evaluations_candidate_status", table_name="interview_evaluations")
    op.drop_index("ix_interview_evaluations_status", table_name="interview_evaluations")
    op.drop_index("ix_interview_evaluations_candidate_id", table_name="interview_evaluations")
    op.drop_index("ix_interview_evaluations_interview_id", table_name="interview_evaluations")
    op.drop_table("interview_evaluations")
