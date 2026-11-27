"""add candidate report snapshots and email delivery tracking

Revision ID: b9e4f1a2c7d8
Revises: 8e1a2b3c4d5f
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b9e4f1a2c7d8"
down_revision: Union[str, Sequence[str], None] = "8e1a2b3c4d5f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "candidate_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("interview_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_id", sa.Uuid(), nullable=False),
        sa.Column("evaluation_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("snapshot_history", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("approved_by_admin_id", sa.Uuid(), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("released_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["approved_by_admin_id"], ["admins.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidates.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["evaluation_id"], ["interview_evaluations.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["interview_id"], ["interviews.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("interview_id"),
    )
    op.create_index("ix_candidate_reports_interview_id", "candidate_reports", ["interview_id"])
    op.create_index("ix_candidate_reports_candidate_id", "candidate_reports", ["candidate_id"])
    op.create_index("ix_candidate_reports_evaluation_id", "candidate_reports", ["evaluation_id"])
    op.create_index("ix_candidate_reports_candidate_released", "candidate_reports", ["candidate_id", "released_at"])
    op.create_table(
        "result_email_deliveries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("report_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_id", sa.Uuid(), nullable=False),
        sa.Column("interview_id", sa.Uuid(), nullable=False),
        sa.Column("evaluation_id", sa.Uuid(), nullable=False),
        sa.Column("recipient_email", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("template_version", sa.String(length=40), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("requested_by_admin_id", sa.Uuid(), nullable=False),
        sa.Column("provider_message_id", sa.String(length=255), nullable=True),
        sa.Column("error_detail", sa.Text(), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidates.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["evaluation_id"], ["interview_evaluations.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["interview_id"], ["interviews.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["report_id"], ["candidate_reports.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by_admin_id"], ["admins.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_result_email_deliveries_report_id", "result_email_deliveries", ["report_id"])
    op.create_index("ix_result_email_deliveries_candidate_id", "result_email_deliveries", ["candidate_id"])
    op.create_index("ix_result_email_deliveries_interview_id", "result_email_deliveries", ["interview_id"])
    op.create_index("ix_result_email_deliveries_status", "result_email_deliveries", ["status"])
    op.create_index("ix_result_email_deliveries_report_status", "result_email_deliveries", ["report_id", "status"])


def downgrade() -> None:
    op.drop_index("ix_result_email_deliveries_report_status", table_name="result_email_deliveries")
    op.drop_index("ix_result_email_deliveries_status", table_name="result_email_deliveries")
    op.drop_index("ix_result_email_deliveries_interview_id", table_name="result_email_deliveries")
    op.drop_index("ix_result_email_deliveries_candidate_id", table_name="result_email_deliveries")
    op.drop_index("ix_result_email_deliveries_report_id", table_name="result_email_deliveries")
    op.drop_table("result_email_deliveries")
    op.drop_index("ix_candidate_reports_candidate_released", table_name="candidate_reports")
    op.drop_index("ix_candidate_reports_evaluation_id", table_name="candidate_reports")
    op.drop_index("ix_candidate_reports_candidate_id", table_name="candidate_reports")
    op.drop_index("ix_candidate_reports_interview_id", table_name="candidate_reports")
    op.drop_table("candidate_reports")
