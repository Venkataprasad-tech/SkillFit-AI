from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


QuestionType = Literal[
    "technical",
    "behavioral",
    "project",
    "scenario",
    "system_design",
    "follow_up",
]


DifficultyLevel = Literal[
    "easy",
    "medium",
    "hard",
]


class ExpectedConcept(BaseModel):
    model_config = ConfigDict(extra="forbid")

    concept: str
    importance: Literal[
        "low",
        "medium",
        "high",
    ] = "medium"


class QuestionEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    evidence: list[str] = Field(
        default_factory=list
    )


class InterviewQuestion(BaseModel):
    """
    Structured representation of one interview question.

    The question is generated from the candidate's inferred role,
    seniority, interview blueprint, previous interview state, and
    relevant evidence.
    """

    model_config = ConfigDict(extra="forbid")

    question_id: str

    question: str

    question_type: QuestionType

    topic: str

    subtopic: str | None = None

    difficulty: DifficultyLevel = "medium"

    expected_answer_depth: str = "moderate"

    target_role: str

    seniority: str | None = None

    purpose: str

    expected_concepts: list[ExpectedConcept] = Field(
        default_factory=list
    )

    candidate_evidence: list[QuestionEvidence] = Field(
        default_factory=list
    )

    rag_context_used: bool = False

    citation_ids: list[str] = Field(
        default_factory=list
    )

    follow_up_to: str | None = None

    follow_up_reason: str | None = None

    covered_topic: bool = False

    requires_practical_evidence: bool = False

    evaluation_focus: list[str] = Field(
        default_factory=list
    )