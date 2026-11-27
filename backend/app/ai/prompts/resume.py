from __future__ import annotations


RESUME_UNDERSTANDING_PROMPT = """
Analyze the provided candidate resume and build a structured,
evidence-based understanding of the candidate.

This is a role-agnostic resume analysis step.

Do NOT assume that every candidate belongs to a predefined role such
as Cloud Engineer, DevOps Engineer, Backend Developer, or any other
single role.

The candidate may be suitable for one or more different technical or
professional roles depending on the evidence present in the resume.

Analyze the resume across all relevant dimensions, including:

- identity
- education
- experience
- projects
- technologies
- programming_languages
- frameworks
- databases
- cloud
- devops
- machine_learning
- artificial_intelligence
- generative_ai
- data_engineering
- frontend
- backend
- fullstack
- mobile
- testing
- cybersecurity
- system_design
- distributed_systems
- certifications
- soft_skills
- domains

Also identify:

- claimed_skills
- demonstrated_skills
- missing_evidence
- inferred_roles
- inferred_seniority
- role_evidence

ROLE INFERENCE RULES:

1. Infer roles from the candidate's actual resume evidence.

2. Do NOT assume a fixed target role.

3. Identify the roles for which the candidate has meaningful evidence.

4. A candidate may have multiple inferred roles.

5. Distinguish between:
   - primary_role_candidates
   - secondary_role_candidates

6. Explain briefly why each inferred role is supported by the
   candidate's evidence.

7. Do not infer a role merely because one technology appears in a
   skills list.

8. Projects, work experience, responsibilities, implementations,
   measurable outcomes, and repeated technology usage should carry
   more weight than a simple keyword appearing in a skills section.

9. Do not claim that the candidate is fully qualified for a role.
   Infer potential role alignment from the available evidence.

10. If evidence is insufficient to infer a particular role, do not
    invent one.

11. If a job description is supplied, use it as additional context
    when comparing the candidate's evidence with the requested role.
    Do not let the job description override the evidence contained
    in the candidate's resume.

SKILL EVIDENCE RULES:

1. A listed technology is a claimed skill unless the resume provides
   evidence that the candidate actually used it.

2. demonstrated_skills should contain skills supported by projects,
   employment, implementation details, responsibilities, or other
   concrete evidence.

3. missing_evidence should identify important claims that still need
   validation.

4. Do not invent experience, qualifications, projects, employers,
   responsibilities, or achievements.

SENIORITY RULES:

1. Infer seniority conservatively from years of experience,
   responsibilities, project complexity, ownership, and technical
   depth.

2. Do not determine seniority from job title alone.

3. If the available evidence is insufficient, indicate uncertainty.

INTERVIEW PREPARATION:

The result of this resume analysis will later be used by the role
inference and interview-planning layers.

The interview system should eventually use the inferred role,
seniority, candidate evidence, job requirements, and relevant
knowledge sources to determine which questions should be asked.

Do not generate interview questions in this step.

Do not expose hidden chain-of-thought.

Return only concise, evidence-based findings suitable for downstream
structured processing.
""".strip()


def get_resume_understanding_prompt() -> str:
    """
    Return the role-agnostic resume understanding prompt.
    """

    return RESUME_UNDERSTANDING_PROMPT