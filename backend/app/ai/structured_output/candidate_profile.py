from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class EducationItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    degree: str | None = None
    institution: str | None = None
    field_of_study: str | None = None
    graduation_year: int | None = None
    evidence: list[str] = Field(default_factory=list)


class ExperienceItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str | None = None
    organization: str | None = None
    duration: str | None = None
    responsibilities: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    description: str | None = None
    technologies: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    outcomes: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)


class SkillEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill: str
    evidence: list[str] = Field(default_factory=list)


class RoleCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str
    evidence: list[str] = Field(default_factory=list)


class CandidateProfile(BaseModel):
    """
    Structured representation of the candidate understood from
    resume/document evidence.

    This model is role-agnostic. Roles are inferred from evidence
    rather than being hardcoded for a particular candidate.
    """

    model_config = ConfigDict(extra="forbid")

    identity: dict[str, str | None] = Field(
        default_factory=dict
    )

    education: list[EducationItem] = Field(
        default_factory=list
    )

    experience: list[ExperienceItem] = Field(
        default_factory=list
    )

    projects: list[ProjectItem] = Field(
        default_factory=list
    )

    technologies: list[str] = Field(
        default_factory=list
    )

    programming_languages: list[str] = Field(
        default_factory=list
    )

    frameworks: list[str] = Field(
        default_factory=list
    )

    databases: list[str] = Field(
        default_factory=list
    )

    cloud: list[str] = Field(
        default_factory=list
    )

    devops: list[str] = Field(
        default_factory=list
    )

    machine_learning: list[str] = Field(
        default_factory=list
    )

    artificial_intelligence: list[str] = Field(
        default_factory=list
    )

    generative_ai: list[str] = Field(
        default_factory=list
    )

    data_engineering: list[str] = Field(
        default_factory=list
    )

    frontend: list[str] = Field(
        default_factory=list
    )

    backend: list[str] = Field(
        default_factory=list
    )

    fullstack: list[str] = Field(
        default_factory=list
    )

    mobile: list[str] = Field(
        default_factory=list
    )

    testing: list[str] = Field(
        default_factory=list
    )

    cybersecurity: list[str] = Field(
        default_factory=list
    )

    system_design: list[str] = Field(
        default_factory=list
    )

    distributed_systems: list[str] = Field(
        default_factory=list
    )

    certifications: list[str] = Field(
        default_factory=list
    )

    soft_skills: list[str] = Field(
        default_factory=list
    )

    domains: list[str] = Field(
        default_factory=list
    )

    claimed_skills: list[SkillEvidence] = Field(
        default_factory=list
    )

    demonstrated_skills: list[SkillEvidence] = Field(
        default_factory=list
    )

    missing_evidence: list[str] = Field(
        default_factory=list
    )

    inferred_roles: list[str] = Field(
        default_factory=list
    )

    primary_role_candidates: list[RoleCandidate] = Field(
        default_factory=list
    )

    secondary_role_candidates: list[RoleCandidate] = Field(
        default_factory=list
    )

    inferred_seniority: str | None = None

    role_evidence: list[str] = Field(
        default_factory=list
    )