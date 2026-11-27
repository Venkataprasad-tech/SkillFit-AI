"""create interview questions and responses tables

Revision ID: 3a4b5c6d7e8f
Revises: 2f02051072d3
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "3a4b5c6d7e8f"
down_revision: Union[str, Sequence[str], None] = "2f02051072d3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add reconnect_token to interviews
    op.add_column(
        "interviews",
        sa.Column("reconnect_token", sa.String(length=255), nullable=True),
    )
    op.create_index(
        "ix_interviews_reconnect_token",
        "interviews",
        ["reconnect_token"],
        unique=True,
    )

    # 2. Create interview_questions table
    op.create_table(
        "interview_questions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("interview_id", sa.Uuid(), nullable=False),
        sa.Column("question_index", sa.Integer(), nullable=False),
        sa.Column("question_id", sa.String(length=100), nullable=True),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("question_type", sa.String(length=50), server_default="technical", nullable=False),
        sa.Column("topic", sa.String(length=150), nullable=False),
        sa.Column("subtopic", sa.String(length=150), nullable=True),
        sa.Column("difficulty", sa.String(length=30), server_default="medium", nullable=False),
        sa.Column("expected_concepts", sa.JSON(), nullable=False),
        sa.Column("candidate_evidence", sa.JSON(), nullable=False),
        sa.Column("follow_up_to", sa.String(length=100), nullable=True),
        sa.Column("follow_up_reason", sa.Text(), nullable=True),
        sa.Column("rag_context_used", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("citation_ids", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=30), server_default="planned", nullable=False),
        sa.Column("asked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["interview_id"],
            ["interviews.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_interview_questions_interview_id",
        "interview_questions",
        ["interview_id"],
        unique=False,
    )
    op.create_index(
        "ix_interview_questions_question_id",
        "interview_questions",
        ["question_id"],
        unique=False,
    )
    op.create_index(
        "ix_interview_questions_interview_index",
        "interview_questions",
        ["interview_id", "question_index"],
        unique=False,
    )

    # 3. Create interview_responses table
    op.create_table(
        "interview_responses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("interview_id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_id", sa.Uuid(), nullable=False),
        sa.Column("response_text", sa.Text(), nullable=False),
        sa.Column("audio_url", sa.String(length=500), nullable=True),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("evaluation", sa.JSON(), nullable=True),
        sa.Column("score", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=30), server_default="recorded", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["interview_id"],
            ["interviews.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["question_id"],
            ["interview_questions.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["candidate_id"],
            ["candidates.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_interview_responses_interview_id",
        "interview_responses",
        ["interview_id"],
        unique=False,
    )
    op.create_index(
        "ix_interview_responses_question_id",
        "interview_responses",
        ["question_id"],
        unique=False,
    )
    op.create_index(
        "ix_interview_responses_candidate_id",
        "interview_responses",
        ["candidate_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_interview_responses_candidate_id", table_name="interview_responses")
    op.drop_index("ix_interview_responses_question_id", table_name="interview_responses")
    op.drop_index("ix_interview_responses_interview_id", table_name="interview_responses")
    op.drop_table("interview_responses")

    op.drop_index("ix_interview_questions_interview_index", table_name="interview_questions")
    op.drop_index("ix_interview_questions_question_id", table_name="interview_questions")
    op.drop_index("ix_interview_questions_interview_id", table_name="interview_questions")
    op.drop_table("interview_questions")

    op.drop_index("ix_interviews_reconnect_token", table_name="interviews")
    op.drop_column("interviews", "reconnect_token")

