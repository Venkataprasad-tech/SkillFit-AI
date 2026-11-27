from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from app.ai.llm.groq_client import get_groq_client
from app.ai.structured_output.answer_evaluation import (
    AnswerEvaluation,
)
from app.core.config import settings


class AnswerEvaluationError(Exception):
    """Raised when an answer cannot be evaluated or validated."""


def _safe_json(value: Any) -> str:
    """
    Convert Python values into readable JSON for the LLM.
    """

    return json.dumps(
        value,
        ensure_ascii=False,
        indent=2,
        default=str,
    )


def _extract_json_object(
    content: str,
) -> dict[str, Any]:
    """
    Extract a JSON object from the LLM response.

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
        raise AnswerEvaluationError(
            f"LLM returned invalid JSON: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise AnswerEvaluationError(
            "LLM response must be a JSON object."
        )

    return payload


def _normalize_evaluation_payload(
    payload: dict[str, Any],
) -> dict[str, Any]:
    """
    Normalize common LLM output variations before
    Pydantic validation.
    """

    normalized = dict(payload)

    # ---------------------------------------------------------
    # expected_concepts
    #
    # Schema expects:
    # [
    #     "functions",
    #     "parameters",
    # ]
    #
    # Normalize accidental object output.
    # ---------------------------------------------------------

    expected_concepts = normalized.get(
        "expected_concepts"
    )

    if isinstance(expected_concepts, list):
        normalized["expected_concepts"] = [
            (
                item.get("concept")
                if isinstance(item, dict)
                else str(item)
            )
            for item in expected_concepts
        ]
    else:
        normalized["expected_concepts"] = []

    # ---------------------------------------------------------
    # retrieved_rubric
    # ---------------------------------------------------------

    retrieved_rubric = normalized.get(
        "retrieved_rubric"
    )

    if isinstance(retrieved_rubric, list):
        normalized["retrieved_rubric"] = [
            (
                item.get("content")
                or item.get("evidence")
                or item.get("text")
                or str(item)
            )
            if isinstance(item, dict)
            else str(item)
            for item in retrieved_rubric
        ]
    else:
        normalized["retrieved_rubric"] = []

    # ---------------------------------------------------------
    # retrieved_technical_context
    # ---------------------------------------------------------

    retrieved_technical_context = normalized.get(
        "retrieved_technical_context"
    )

    if isinstance(retrieved_technical_context, list):
        normalized[
            "retrieved_technical_context"
        ] = [
            (
                item.get("content")
                or item.get("evidence")
                or item.get("text")
                or str(item)
            )
            if isinstance(item, dict)
            else str(item)
            for item in retrieved_technical_context
        ]
    else:
        normalized[
            "retrieved_technical_context"
        ] = []

    # ---------------------------------------------------------
    # answer_evidence
    # ---------------------------------------------------------

    answer_evidence = normalized.get(
        "answer_evidence"
    )

    normalized_evidence = []

    if isinstance(answer_evidence, list):
        for item in answer_evidence:

            if not isinstance(item, dict):
                continue

            evidence = item.get(
                "evidence"
            )

            source = item.get(
                "source",
                "candidate_answer",
            )

            if isinstance(evidence, str):
                normalized_evidence.append(
                    {
                        "evidence": evidence,
                        "source": source,
                    }
                )

    normalized["answer_evidence"] = (
        normalized_evidence
    )

    # ---------------------------------------------------------
    # Evaluation dimensions
    # ---------------------------------------------------------

    dimension_names = [
        "technical_correctness",
        "conceptual_understanding",
        "practical_application",
        "reasoning",
        "problem_solving",
        "communication",
        "role_alignment",
        "depth",
        "completeness",
    ]

    for dimension_name in dimension_names:

        dimension = normalized.get(
            dimension_name
        )

        if dimension is None:
            continue

        if isinstance(dimension, dict):

            if "dimension" not in dimension:
                dimension["dimension"] = (
                    dimension_name
                )

            if "evidence" not in dimension:
                dimension["evidence"] = []

            if isinstance(
                dimension["evidence"],
                str,
            ):
                dimension["evidence"] = [
                    dimension["evidence"]
                ]

            normalized[
                dimension_name
            ] = dimension

    # ---------------------------------------------------------
    # List fields
    # ---------------------------------------------------------

    list_fields = [
        "missing_expected_concepts",
        "contradictions",
        "unsupported_claims",
        "skill_gaps",
        "strengths",
    ]

    for field_name in list_fields:

        value = normalized.get(
            field_name
        )

        if value is None:
            normalized[field_name] = []

        elif isinstance(value, str):
            normalized[field_name] = [
                value
            ]

    return normalized


def build_answer_evaluation_messages(
    *,
    question: dict[str, Any],
    answer: str,
    target_role: str,
    seniority: str | None,
    candidate_profile: dict[str, Any] | None,
    role_requirements: list[dict[str, Any]],
    expected_concepts: list[dict[str, Any]],
    retrieved_rubric: list[dict[str, Any]],
    retrieved_technical_context: list[
        dict[str, Any]
    ],
) -> list[dict[str, str]]:
    """
    Build prompts for GPT-OSS-120B answer evaluation.
    """

    system_prompt = """
You are the answer-evaluation engine for an
AI-powered interview platform.

Your task is to evaluate exactly ONE candidate answer.

You must evaluate the answer using:

1. The interview question.
2. The candidate's answer.
3. Expected concepts.
4. Retrieved interview rubrics.
5. Retrieved technical context.
6. Candidate and role context.

IMPORTANT RULES:

1. Evaluate only the evidence present in the candidate answer.
2. Do not invent candidate experience.
3. Do not assume knowledge that the candidate did not demonstrate.
4. Use retrieved technical context as grounding evidence.
5. Use retrieved rubric information when available.
6. Clearly distinguish demonstrated knowledge from unsupported claims.
7. Identify missing expected concepts.
8. Identify contradictions.
9. Identify unsupported claims.
10. Identify skill gaps.
11. Identify strengths.
12. Provide evidence for evaluation dimensions.
13. Scores must be numeric values from 0 to 10.
14. confidence_level should be one of:
    - low
    - medium
    - high
15. Return ONLY valid JSON.
16. Do not return markdown.
17. Do not return explanations outside the JSON.
18. Do not return code fences.

Evaluate these dimensions:

- technical_correctness
- conceptual_understanding
- practical_application
- reasoning
- problem_solving
- communication
- role_alignment
- depth
- completeness

The output must match the AnswerEvaluation
schema exactly.
""".strip()

    user_prompt = f"""
Evaluate the following candidate interview answer.

QUESTION:
{_safe_json(question)}

CANDIDATE ANSWER:
{answer}

TARGET ROLE:
{target_role}

SENIORITY:
{seniority}

CANDIDATE PROFILE:
{_safe_json(candidate_profile or {})}

ROLE REQUIREMENTS:
{_safe_json(role_requirements)}

EXPECTED CONCEPTS:
{_safe_json(expected_concepts)}

RETRIEVED RUBRIC:
{_safe_json(retrieved_rubric)}

RETRIEVED TECHNICAL CONTEXT:
{_safe_json(retrieved_technical_context)}

Return exactly ONE JSON object matching this structure:

{{
  "question_id": "{question.get("question_id", "")}",
  "question": "{question.get("question", "")}",
  "answer": {json.dumps(answer, ensure_ascii=False)},
  "target_role": "{target_role}",
  "seniority": {json.dumps(seniority)},

  "expected_concepts": [
    "concept 1",
    "concept 2"
  ],

  "retrieved_rubric": [
    "rubric evidence"
  ],

  "retrieved_technical_context": [
    "technical evidence"
  ],

  "answer_evidence": [
    {{
      "evidence": "Evidence directly present in the candidate answer.",
      "source": "candidate_answer"
    }}
  ],

  "technical_correctness": {{
    "dimension": "technical_correctness",
    "score": 8.0,
    "evidence": [
      "Evidence from the answer."
    ],
    "explanation": "Explanation of the score."
  }},

  "conceptual_understanding": {{
    "dimension": "conceptual_understanding",
    "score": 8.0,
    "evidence": [],
    "explanation": "Explanation."
  }},

  "practical_application": {{
    "dimension": "practical_application",
    "score": 7.0,
    "evidence": [],
    "explanation": "Explanation."
  }},

  "reasoning": {{
    "dimension": "reasoning",
    "score": 7.0,
    "evidence": [],
    "explanation": "Explanation."
  }},

  "problem_solving": {{
    "dimension": "problem_solving",
    "score": 7.0,
    "evidence": [],
    "explanation": "Explanation."
  }},

  "communication": {{
    "dimension": "communication",
    "score": 8.0,
    "evidence": [],
    "explanation": "Explanation."
  }},

  "role_alignment": {{
    "dimension": "role_alignment",
    "score": 8.0,
    "evidence": [],
    "explanation": "Explanation."
  }},

  "depth": {{
    "dimension": "depth",
    "score": 7.0,
    "evidence": [],
    "explanation": "Explanation."
  }},

  "completeness": {{
    "dimension": "completeness",
    "score": 7.0,
    "evidence": [],
    "explanation": "Explanation."
  }},

  "correctness_score": 8.0,
  "depth_score": 7.0,
  "reasoning_score": 7.0,
  "practical_score": 7.0,
  "communication_score": 8.0,
  "role_fit_score": 8.0,

  "confidence_level": "high",

  "missing_expected_concepts": [],

  "contradictions": [],

  "unsupported_claims": [],

  "skill_gaps": [],

  "strengths": [
    "Example strength demonstrated by the answer."
  ],

  "final_evaluation": "Overall evaluation of the candidate answer."
}}

IMPORTANT:

The scores must be numbers from 0 to 10.

Use evidence from the candidate answer.
Do not invent evidence.

A concept should only be considered demonstrated
when supported by the candidate answer.

Return ONLY JSON.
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


async def evaluate_interview_answer(
    *,
    question: dict[str, Any],
    answer: str,
    target_role: str,
    seniority: str | None,
    candidate_profile: dict[str, Any] | None,
    role_requirements: list[dict[str, Any]],
    expected_concepts: list[dict[str, Any]],
    retrieved_rubric: list[dict[str, Any]],
    retrieved_technical_context: list[
        dict[str, Any]
    ],
) -> AnswerEvaluation:
    """
    Evaluate one candidate answer using
    Groq GPT-OSS-120B.
    """

    if not answer.strip():
        raise AnswerEvaluationError(
            "Candidate answer cannot be empty."
        )

    messages = build_answer_evaluation_messages(
        question=question,
        answer=answer,
        target_role=target_role,
        seniority=seniority,
        candidate_profile=candidate_profile,
        role_requirements=role_requirements,
        expected_concepts=expected_concepts,
        retrieved_rubric=retrieved_rubric,
        retrieved_technical_context=(
            retrieved_technical_context
        ),
    )

    client = get_groq_client()

    try:
        response = await client.chat_completion(
            messages=messages,
            model=settings.groq_reasoning_model,
            temperature=0.1,
            # GPT-OSS supports Groq's JSON mode.  This prevents a response
            # being cut off in the middle of a JSON string, which otherwise
            # turns a recoverable single-question failure into a 502.
            response_format={"type": "json_object"},
            reasoning_effort="low",
            max_tokens=5000,
        )

        content = (
            response.choices[0]
            .message
            .content
        )

        if not content:
            raise AnswerEvaluationError(
                "LLM returned an empty response."
            )

        payload = _extract_json_object(
            content
        )

        payload = (
            _normalize_evaluation_payload(
                payload
            )
        )

        try:
            evaluation = (
                AnswerEvaluation.model_validate(
                    payload
                )
            )

        except ValidationError as exc:
            raise AnswerEvaluationError(
                "LLM output failed "
                f"AnswerEvaluation validation: {exc}"
            ) from exc

        return evaluation

    except AnswerEvaluationError:
        raise

    except Exception as exc:
        raise AnswerEvaluationError(
            f"Answer evaluation failed: {exc}"
        ) from exc

    finally:
        await client.close()
