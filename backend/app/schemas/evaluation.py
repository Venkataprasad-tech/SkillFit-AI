from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DimensionAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    score: float | None = Field(default=None, ge=0, le=5)
    explanation: str
    evidence: list[str] = Field(default_factory=list)
    question_references: list[str] = Field(default_factory=list)
    insufficient_evidence: bool = False


class QuestionEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str
    question_text: str
    candidate_answer: str
    correctness_score: float | None = Field(default=None, ge=0, le=5)
    technical_knowledge_assessment: DimensionAssessment
    reasoning_assessment: DimensionAssessment
    communication_assessment: DimensionAssessment
    explanation: str
    answered_correctly: list[str] = Field(default_factory=list)
    missing_or_incorrect: list[str] = Field(default_factory=list)
    evidence_excerpt: str
    suggested_improvement: str
    uncertainty_warning: str | None = None


class InterviewEvaluationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    interview_id: UUID
    candidate_id: UUID
    status: str
    overall_score: float | None = Field(default=None, ge=0, le=100)
    answer_correctness_score: float | None = Field(default=None, ge=0, le=5)
    technical_knowledge_score: float | None = Field(default=None, ge=0, le=5)
    reasoning_score: float | None = Field(default=None, ge=0, le=5)
    communication_score: float | None = Field(default=None, ge=0, le=5)
    role_alignment_score: float | None = Field(default=None, ge=0, le=5)
    dimension_explanations: dict[str, Any] = Field(default_factory=dict)
    question_evaluations: list[dict[str, Any]] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    technical_skill_gaps: list[str] = Field(default_factory=list)
    suggested_improvements: list[str] = Field(default_factory=list)
    insufficient_evidence_warnings: list[str] = Field(default_factory=list)
    summary: str
    model_name: str
    model_version: str | None = None
    weights: dict[str, float] = Field(default_factory=dict)
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    error_message: str | None = None
    evaluated_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
