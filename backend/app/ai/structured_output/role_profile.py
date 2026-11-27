from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class RoleEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence: list[str] = Field(
        default_factory=list
    )


class RoleCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str
    evidence: list[str] = Field(
        default_factory=list
    )


class RoleRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill: str
    importance: str = "medium"
    evidence: list[str] = Field(
        default_factory=list
    )


class InterviewTopic(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: str
    category: str
    importance: str = "medium"
    expected_depth: str = "moderate"
    technologies: list[str] = Field(
        default_factory=list
    )


class RoleProfile(BaseModel):
    """
    Structured role profile used to guide interview planning.

    The profile is role-agnostic and is produced from candidate
    evidence, inferred roles, seniority, and optional job requirements.
    """

    model_config = ConfigDict(extra="forbid")

    primary_role: str | None = None

    secondary_roles: list[RoleCandidate] = Field(
        default_factory=list
    )

    role_evidence: list[str] = Field(
        default_factory=list
    )

    inferred_seniority: str | None = None

    seniority_evidence: list[str] = Field(
        default_factory=list
    )

    role_requirements: list[RoleRequirement] = Field(
        default_factory=list
    )

    interview_topics: list[InterviewTopic] = Field(
        default_factory=list
    )

    question_difficulty: str = "medium"

    expected_answer_depth: str = "moderate"

    interview_language: str = "en"

    target_role_source: str = "inferred"

    job_description_provided: bool = False

    interview_blueprint_notes: list[str] = Field(
        default_factory=list
    )