from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from app.ai.llm.groq_client import get_groq_client
from app.ai.structured_output.question_schema import InterviewQuestion
from app.core.config import settings


class QuestionGenerationError(Exception):
    """Raised when the LLM question cannot be generated or validated."""


def _safe_json(value: Any) -> str:
    """
    Convert Python data into readable JSON for the LLM prompt.
    """

    return json.dumps(
        value,
        ensure_ascii=False,
        indent=2,
        default=str,
    )


def _extract_json_object(content: str) -> dict[str, Any]:
    """
    Extract a JSON object from the model response.

    Handles:
    - plain JSON
    - JSON inside markdown code fences
    """

    text = content.strip()

    if text.startswith("```"):
        lines = text.splitlines()

        if lines and lines[0].startswith("```"):
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        text = "\n".join(lines).strip()

        if text.lower().startswith("json"):
            text = text[4:].strip()

    try:
        payload = json.loads(text)

    except json.JSONDecodeError as exc:
        raise QuestionGenerationError(
            f"LLM returned invalid JSON: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise QuestionGenerationError(
            "LLM response must be a JSON object."
        )

    return payload


def _normalize_question_payload(
    payload: dict[str, Any],
) -> dict[str, Any]:
    """
    Normalize common LLM formatting mistakes before Pydantic validation.

    The LLM sometimes understands the meaning correctly but returns
    slightly different shapes for evidence fields.
    """

    normalized = dict(payload)

    # ---------------------------------------------------------
    # Normalize candidate_evidence
    #
    # Expected:
    # [
    #     {
    #         "source": "candidate_profile",
    #         "evidence": ["Built backend APIs using Python."]
    #     }
    # ]
    # ---------------------------------------------------------
    candidate_evidence = normalized.get("candidate_evidence")

    if isinstance(candidate_evidence, list):
        normalized_candidate_evidence: list[dict[str, Any]] = []

        for item in candidate_evidence:
            if not isinstance(item, dict):
                continue

            # Already in expected format.
            if (
                "source" in item
                and "evidence" in item
            ):
                evidence = item.get("evidence")

                if isinstance(evidence, str):
                    evidence = [evidence]

                normalized_candidate_evidence.append(
                    {
                        "source": str(item["source"]),
                        "evidence": evidence
                        if isinstance(evidence, list)
                        else [],
                    }
                )
                continue

            # Common LLM mistake:
            # {"skill": "Python", "evidence": "..."}
            if "skill" in item:
                evidence = item.get("evidence")

                if isinstance(evidence, str):
                    evidence_list = [evidence]
                elif isinstance(evidence, list):
                    evidence_list = evidence
                else:
                    evidence_list = []

                normalized_candidate_evidence.append(
                    {
                        "source": "candidate_profile",
                        "evidence": evidence_list,
                    }
                )

        normalized["candidate_evidence"] = (
            normalized_candidate_evidence
        )

    else:
        normalized["candidate_evidence"] = []

    # ---------------------------------------------------------
    # Normalize rag_context_used
    #
    # InterviewQuestion expects a boolean.
    #
    # Examples:
    # []      -> False
    # [...]   -> True
    # False   -> False
    # True    -> True
    # ---------------------------------------------------------
    rag_context_used = normalized.get("rag_context_used")

    if isinstance(rag_context_used, list):
        normalized["rag_context_used"] = bool(
            rag_context_used
        )

    elif not isinstance(rag_context_used, bool):
        normalized["rag_context_used"] = bool(
            rag_context_used
        )

    return normalized


def build_question_generation_messages(
    *,
    target_role: str | None,
    seniority: str | None,
    language: str,
    candidate_profile: dict[str, Any] | None,
    role_requirements: list[dict[str, Any]],
    interview_blueprint: dict[str, Any] | None,
    covered_topics: list[str],
    previous_qa: list[dict[str, Any]],
    retrieved_context: list[dict[str, Any]],
    question_index: int,
    remaining_topics: list[str],
    research_snapshot: dict[str, Any] | None = None,
    current_question: dict[str, Any] | None = None,
    follow_up_count: int = 0,
) -> list[dict[str, str]]:
    """
    Build the interviewer messages used by GPT-OSS-120B.

    The prompt explicitly describes the exact structure expected
    by the InterviewQuestion Pydantic schema.
    """

    system_prompt = """
You are the question-generation engine for an AI-powered
technical interview platform.

Your job is to generate exactly ONE interview question.

IMPORTANT RULES:

1. Generate the question for the inferred/target role and seniority.
2. Use the candidate evidence supplied in the context.
3. Use retrieved RAG context as grounding evidence.
4. Do not invent candidate experience, skills, projects, or facts.
5. Do not claim that an unsupported skill is demonstrated.
6. Avoid repeating topics already sufficiently covered.
7. Prefer the remaining interview topics when appropriate.
8. Use previous questions and answers to make the next question adaptive.
9. A follow-up question must directly depend on the previous answer.
10. Keep the question suitable for the stated interview language.
11. Return ONLY valid JSON.
12. Do not return markdown.
13. Do not return explanations.
14. Do not return commentary.
15. Do not use markdown code fences.

IMPORTANT OUTPUT TYPE RULES:

- candidate_evidence MUST be a list.
- Every candidate_evidence item MUST contain:
  "source": string
  "evidence": list of strings

- Do NOT use "skill" inside candidate_evidence.

- rag_context_used MUST be a boolean:
  true or false

- citation_ids MUST be a list of strings.

- expected_concepts MUST be a list of objects.
- Every expected_concepts item MUST contain:
  "concept": string
  "importance": string

- evaluation_focus MUST be a list of strings.

Allowed question_type values:

- technical
- behavioral
- project
- scenario
- system_design
- follow_up

Allowed difficulty values:

- easy
- medium
- hard

If retrieved RAG context influenced the question:

"rag_context_used": true

If no retrieved RAG context influenced the question:

"rag_context_used": false

The JSON must follow the exact conceptual structure supplied
in the user prompt.
""".strip()

    user_prompt = f"""
Generate the next interview question.

Interview position:
{question_index}

Target role:
{target_role}

Target seniority:
{seniority}

Interview language:
{language}

Candidate profile:
{_safe_json(candidate_profile or {})}

Role requirements:
{_safe_json(role_requirements)}

Interview blueprint:
{_safe_json(interview_blueprint or {})}

Covered topics:
{_safe_json(covered_topics)}

Remaining topics:
{_safe_json(remaining_topics)}

Previous questions and answers:
{_safe_json(previous_qa)}

Retrieved RAG context:
{_safe_json(retrieved_context)}

Current question:
{_safe_json(current_question or {})}

Follow-up count:
{follow_up_count}

Research snapshot:
{_safe_json(research_snapshot or {})}

Return ONE JSON object.

The output MUST follow this structure:

{{
  "question_id": "q-{question_index}",
  "question": "The actual interview question",
  "question_type": "technical",
  "topic": "python",
  "subtopic": "functions",
  "difficulty": "medium",
  "expected_answer_depth": "Explain the concept and provide a practical example.",
  "target_role": "{target_role or ""}",
  "seniority": "{seniority or ""}",
  "purpose": "Why this question is relevant to the interview.",

  "expected_concepts": [
    {{
      "concept": "example concept",
      "importance": "high"
    }}
  ],

  "candidate_evidence": [
    {{
      "source": "candidate_profile",
      "evidence": [
        "Actual evidence from the supplied candidate profile."
      ]
    }}
  ],

  "rag_context_used": true,

  "citation_ids": [],

  "follow_up_to": null,

  "follow_up_reason": null,

  "covered_topic": false,

  "requires_practical_evidence": false,

  "evaluation_focus": [
    "technical_correctness",
    "conceptual_understanding"
  ]
}}

IMPORTANT:

candidate_evidence must use exactly:

"source": string

"evidence": list of strings

Do NOT use:

"skill": "Python"

inside candidate_evidence.

rag_context_used must be exactly:

true

or:

false

Do NOT put retrieved documents or RAG objects inside rag_context_used.

Only use evidence that actually exists in the supplied context.
""".strip()

    return [
        {
            "role": "system",
            "content": system_prompt,
        },
        {
            "role": "user",
            "content": user_prompt,
        },
    ]


async def generate_interview_question(
    *,
    target_role: str | None,
    seniority: str | None,
    language: str,
    candidate_profile: dict[str, Any] | None,
    role_requirements: list[dict[str, Any]],
    interview_blueprint: dict[str, Any] | None,
    covered_topics: list[str],
    previous_qa: list[dict[str, Any]],
    retrieved_context: list[dict[str, Any]],
    question_index: int,
    remaining_topics: list[str],
    research_snapshot: dict[str, Any] | None = None,
    current_question: dict[str, Any] | None = None,
    follow_up_count: int = 0,
) -> InterviewQuestion:
    """
    Generate and validate one interview question using
    Groq GPT-OSS-120B.
    """

    messages = build_question_generation_messages(
        target_role=target_role,
        seniority=seniority,
        language=language,
        candidate_profile=candidate_profile,
        role_requirements=role_requirements,
        interview_blueprint=interview_blueprint,
        covered_topics=covered_topics,
        previous_qa=previous_qa,
        retrieved_context=retrieved_context,
        question_index=question_index,
        remaining_topics=remaining_topics,
        research_snapshot=research_snapshot,
        current_question=current_question,
        follow_up_count=follow_up_count,
    )

    client = get_groq_client()

    try:
        response = await client.chat_completion(
            messages=messages,
            model=settings.groq_reasoning_model,
            temperature=0.2,
            max_tokens=1600,
        )

        content = response.choices[0].message.content

        if not content:
            raise QuestionGenerationError(
                "LLM returned an empty response."
            )

        payload = _extract_json_object(content)

        # Normalize common LLM output-shape mistakes.
        payload = _normalize_question_payload(payload)

        try:
            question = InterviewQuestion.model_validate(
                payload
            )

        except ValidationError as exc:
            raise QuestionGenerationError(
                f"LLM output failed InterviewQuestion validation: {exc}"
            ) from exc

        return question

    except QuestionGenerationError:
        raise

    except Exception as exc:
        raise QuestionGenerationError(
            f"Question generation failed: {exc}"
        ) from exc

    finally:
        await client.close()