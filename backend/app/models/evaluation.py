from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Float, ForeignKey, Index, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.candidate import Candidate
    from app.models.interview import Interview


class InterviewEvaluation(Base):
    __tablename__ = "interview_evaluations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    interview_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(30), default="PENDING", server_default="PENDING", nullable=False, index=True
    )
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    answer_correctness_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    technical_knowledge_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    reasoning_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    communication_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    role_alignment_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    dimension_explanations: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    question_evaluations: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    strengths: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    weaknesses: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    technical_skill_gaps: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    suggested_improvements: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    insufficient_evidence_warnings: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    model_name: Mapped[str] = mapped_column(String(150), nullable=False)
    model_version: Mapped[str | None] = mapped_column(String(150), nullable=True)
    weights: Mapped[dict[str, float]] = mapped_column(JSON, default=dict, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    evaluated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    interview: Mapped[Interview] = relationship(
        "Interview",
        back_populates="evaluation",
        lazy="selectin",
    )
    candidate: Mapped[Candidate] = relationship(
        "Candidate",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_interview_evaluations_candidate_status", "candidate_id", "status"),
    )
