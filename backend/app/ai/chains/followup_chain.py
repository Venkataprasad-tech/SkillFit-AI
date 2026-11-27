
from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from app.ai.llm.groq_client import get_groq_client
from app.ai.structured_output.question_schema import InterviewQuestion
from app.core.config import settings


class FollowUpGenerationError(Exception):
    """Raised when a follow-up question cannot be generated or validated."""


def _safe_json(value: Any) -> str:
    """Convert Python data into readable JSON."""
    return json.dumps(
        value,
        ensure_ascii=False,
        indent=2,
        default=str,
    )


def _extract_json_object(content: str) -> dict[str, Any]:
    """Parse a JSON object, including a response wrapped in code fences."""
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
        raise FollowUpGenerationError(
            f"LLM returned invalid JSON: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise FollowUpGenerationError(
            "LLM response must be a JSON object."
        )

    return payload


def _normalize_payload(
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Normalize common model output variations before validation."""
    normalized = dict(payload)

    candidate_evidence = normalized.get("candidate_evidence", [])
    normalized_evidence: list[dict[str, Any]] = []

    if isinstance(candidate_evidence, list):
        for item in candidate_evidence:
            if not isinstance(item, dict):
                continue

            evidence = item.get("evidence", [])

            if isinstance(evidence, str):
                evidence = [evidence]

            if not isinstance(evidence, list):
                evidence = []

            source = item.get("source", "candidate_answer")

            normalized_evidence.append(
                {
                    "source": str(source),
                    "evidence": [
                        str(value)
                        for value in evidence
                        if isinstance(value, str)
                    ],
                }
            )

    normalized["candidate_evidence"] = normalized_evidence

    rag_used = normalized.get("rag_context_used", False)

    if isinstance(rag_used, list):
        rag_used = bool(rag_used)

    normalized["rag_context_used"] = (
        rag_used if isinstance(rag_used, bool) else False
    )

    if not isinstance(normalized.get("citation_ids"), list):
        normalized["citation_ids"] = []

    if not isinstance(normalized.get("expected_concepts"), list):
        normalized["expected_concepts"] = []

    if not isinstance(normalized.get("evaluation_focus"), list):
        normalized["evaluation_focus"] = []

    return normalized


def build_follow_up_messages(
    *,
    current_question: dict[str, Any],
    candidate_answer: str,
    evaluation: dict[str, Any],
    target_role: str,
    seniority: str | None,
    language: str,
    candidate_profile: dict[str, Any] | None,
    role_requirements: list[dict[str, Any]],
    retrieved_context: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Build the prompt for one adaptive follow-up question."""

    system_prompt = """
You generate follow-up questions for a structured AI interview.

Generate exactly ONE focused follow-up question based on the
candidate's actual answer and its evaluation.

RULES:
1. Address a specific missing concept, unclear explanation,
   contradiction, or unsupported claim identified by the evaluation.
2. Ask the candidate to clarify or demonstrate understanding.
3. Do not repeat the original question verbatim.
4. Do not assume the candidate has experience that was not supplied.
5. Use the supplied role, seniority, and interview language.
6. Use retrieved context only when it is relevant.
7. Do not reveal internal scores or private assessment notes
   in the question presented to the candidate.
8. Do not include answers, scoring advice, or multiple questions.
9. Return ONLY one valid JSON object.
10. Do not return markdown or code fences.

OUTPUT REQUIREMENTS:
- question_type MUST be "follow_up".
- follow_up_to MUST identify the original question ID.
- follow_up_reason must briefly explain the clarification objective.
- expected_concepts must be a list of objects with "concept"
  and "importance".
- candidate_evidence must contain objects with "source"
  and a list of evidence strings.
- rag_context_used must be a boolean.
- citation_ids and evaluation_focus must be lists.
- Do not invent evidence or citations.
""".strip()

    user_prompt = f"""
Generate one follow-up question.

Target role:
{target_role}

Seniority:
{seniority}

Interview language:
{language}

Original question:
{_safe_json(current_question)}

Candidate's answer:
{candidate_answer}

Evaluation:
{_safe_json(evaluation)}

Candidate profile:
{_safe_json(candidate_profile or {})}

Role requirements:
{_safe_json(role_requirements)}

Retrieved technical context:
{_safe_json(retrieved_context)}

Return one JSON object with this structure:

{{
  "question_id": "follow-up identifier",
  "question": "One focused follow-up question",
  "question_type": "follow_up",
  "topic": "original topic",
  "subtopic": null,
  "difficulty": "medium",
  "expected_answer_depth": "Explain the missing concept clearly.",
  "target_role": "{target_role}",
  "seniority": "{seniority or ""}",
  "purpose": "Why this clarification is useful.",
  "expected_concepts": [
    {{
      "concept": "concept to clarify",
      "importance": "high"
    }}
  ],
  "candidate_evidence": [
    {{
      "source": "candidate_answer",
      "evidence": ["Exact evidence supported by the supplied answer."]
    }}
  ],
  "rag_context_used": false,
  "citation_ids": [],
  "follow_up_to": "{current_question.get("question_id", "")}",
  "follow_up_reason": "Specific reason for the follow-up.",
  "covered_topic": false,
  "requires_practical_evidence": false,
  "evaluation_focus": ["conceptual_understanding"]
}}

Only include evidence supported by the supplied context.
If no suitable candidate evidence exists, use an empty list.
""".strip()

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


async def generate_follow_up_question(
    *,
    current_question: dict[str, Any],
    candidate_answer: str,
    evaluation: dict[str, Any],
    target_role: str,
    seniority: str | None,
    language: str,
    candidate_profile: dict[str, Any] | None,
    role_requirements: list[dict[str, Any]],
    retrieved_context: list[dict[str, Any]],
    follow_up_count: int = 0,
) -> InterviewQuestion:
    """Generate and validate one follow-up with GPT-OSS-120B."""

    original_question_id = current_question.get("question_id")

    if not original_question_id:
        raise FollowUpGenerationError(
            "The original question must have a question_id."
        )

    if not candidate_answer.strip():
        raise FollowUpGenerationError(
            "A candidate answer is required for follow-up generation."
        )

    if not target_role.strip():
        raise FollowUpGenerationError(
            "A target role is required for follow-up generation."
        )

    messages = build_follow_up_messages(
        current_question=current_question,
        candidate_answer=candidate_answer,
        evaluation=evaluation,
        target_role=target_role,
        seniority=seniority,
        language=language,
        candidate_profile=candidate_profile,
        role_requirements=role_requirements,
        retrieved_context=retrieved_context,
    )

    client = get_groq_client()

    try:
        response = await client.chat_completion(
            messages=messages,
            model=settings.groq_reasoning_model,
            temperature=0.2,
            max_tokens=1400,
        )

        content = response.choices[0].message.content

        if not content:
            raise FollowUpGenerationError(
                "LLM returned an empty response."
            )

        payload = _normalize_payload(
            _extract_json_object(content)
        )

        # Enforce the workflow fields in application code.
        payload["question_id"] = (
            f"{original_question_id}-follow-up-{follow_up_count + 1}"
        )
        payload["question_type"] = "follow_up"
        payload["target_role"] = target_role
        payload["seniority"] = seniority
        payload["topic"] = current_question.get("topic") or "general"
        payload["follow_up_to"] = original_question_id
        payload["covered_topic"] = False

        try:
            question = InterviewQuestion.model_validate(payload)
        except ValidationError as exc:
            raise FollowUpGenerationError(
                f"LLM output failed InterviewQuestion validation: {exc}"
            ) from exc

        return question

    except FollowUpGenerationError:
        raise
    except Exception as exc:
        raise FollowUpGenerationError(
            f"Follow-up generation failed: {exc}"
        ) from exc
    finally:
        await client.close()
