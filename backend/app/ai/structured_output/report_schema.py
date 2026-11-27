from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ReportEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    evidence: list[str] = Field(default_factory=list)


class ReportSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    summary: str
    evidence: list[ReportEvidence] = Field(
        default_factory=list
    )


class InternalAssessment(BaseModel):
    """
    Internal assessment information intended for admin/recruiter use.
    """

    model_config = ConfigDict(extra="forbid")

    detailed_findings: list[ReportSection] = Field(
        default_factory=list
    )

    technical_assessment: str | None = None

    behavioral_assessment: str | None = None

    role_alignment: str | None = None

    skill_gaps: list[str] = Field(
        default_factory=list
    )

    contradictions: list[str] = Field(
        default_factory=list
    )

    evidence: list[ReportEvidence] = Field(
        default_factory=list
    )

    industry_comparison: str | None = None

    uncertainty_notes: list[str] = Field(
        default_factory=list
    )

    decision_support: str | None = None


class CandidateSafeReport(BaseModel):
    """
    Report information suitable for communicating to the candidate.
    """

    model_config = ConfigDict(extra="forbid")

    interview_status: str | None = None

    assessed_level: str | None = None

    strengths: list[str] = Field(
        default_factory=list
    )

    improvement_areas: list[str] = Field(
        default_factory=list
    )

    technical_assessment_summary: str | None = None

    behavioral_summary: str | None = None

    current_industry_expectations: list[str] = Field(
        default_factory=list
    )

    learning_development_areas: list[str] = Field(
        default_factory=list
    )


class ReportSchema(BaseModel):
    """
    Complete SkillFit AI report structure.

    Internal assessment and candidate-safe reporting are kept
    separate.
    """

    model_config = ConfigDict(extra="forbid")

    candidate_id: str

    interview_id: str

    target_role: str | None = None

    assessed_role: str | None = None

    assessed_seniority: str | None = None

    internal_assessment: InternalAssessment

    candidate_report: CandidateSafeReport

    generated_from_evidence: bool = True