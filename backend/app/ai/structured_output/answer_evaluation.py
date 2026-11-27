from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class AnswerEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence: str
    source: str = "candidate_answer"


class EvaluationDimension(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    dimension: str
    score: float | None = Field(default=None, ge=0, le=10)
    evidence: list[str] = Field(default_factory=list)
    explanation: str | None = None


class AnswerEvaluation(BaseModel):
    """
    Structured evaluation of one candidate interview answer.
    """

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    question_id: str

    question: str

    answer: str

    target_role: str

    seniority: str | None = None

    expected_concepts: list[str] = Field(
        default_factory=list
    )

    retrieved_rubric: list[str] = Field(
        default_factory=list
    )

    retrieved_technical_context: list[str] = Field(
        default_factory=list
    )

    answer_evidence: list[AnswerEvidence] = Field(
        default_factory=list
    )

    technical_correctness: EvaluationDimension | None = None

    conceptual_understanding: EvaluationDimension | None = None

    practical_application: EvaluationDimension | None = None

    reasoning: EvaluationDimension | None = None

    problem_solving: EvaluationDimension | None = None

    communication: EvaluationDimension | None = None

    role_alignment: EvaluationDimension | None = None

    depth: EvaluationDimension | None = None

    completeness: EvaluationDimension | None = None

    correctness_score: float | None = Field(default=None, ge=0, le=10)

    depth_score: float | None = Field(default=None, ge=0, le=10)

    reasoning_score: float | None = Field(default=None, ge=0, le=10)

    practical_score: float | None = Field(default=None, ge=0, le=10)

    communication_score: float | None = Field(default=None, ge=0, le=10)

    role_fit_score: float | None = Field(default=None, ge=0, le=10)

    confidence_level: str | None = None

    missing_expected_concepts: list[str] = Field(
        default_factory=list
    )

    contradictions: list[str] = Field(
        default_factory=list
    )

    unsupported_claims: list[str] = Field(
        default_factory=list
    )

    skill_gaps: list[str] = Field(
        default_factory=list
    )

    strengths: list[str] = Field(
        default_factory=list
    )

    final_evaluation: str | None = None