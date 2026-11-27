from __future__ import annotations

import logging
from datetime import datetime, timezone
from statistics import mean
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai.chains.evaluation_chain import evaluate_interview_answer
from app.core.config import settings
from app.models.evaluation import InterviewEvaluation
from app.models.interview import Interview
from app.models.resume import Resume


logger = logging.getLogger(__name__)


def _to_five(score: float | None) -> float | None:
    if score is None:
        return None
    return round(max(0.0, min(5.0, score / 2.0)), 2)


def _average(values: list[float | None]) -> float | None:
    present = [value for value in values if value is not None]
    return round(mean(present), 2) if present else None


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(item.strip() for item in items if item and item.strip()))


def _dimension(name: str, score: float | None, evidence: list[str], refs: list[str], fallback: str):
    return {
        "score": score,
        "explanation": fallback,
        "evidence": evidence,
        "question_references": refs,
        "insufficient_evidence": score is None,
    }


async def generate_evaluation(
    db: AsyncSession,
    interview: Interview,
    reevaluate: bool = False,
    retry_failed_only: bool = False,
) -> InterviewEvaluation:
    result = await db.execute(
        select(InterviewEvaluation).where(InterviewEvaluation.interview_id == interview.id)
    )
    existing = result.scalar_one_or_none()

    if existing and existing.status == "COMPLETED" and not reevaluate:
        return existing
    if existing and existing.status == "PROCESSING":
        return existing

    weights = {
        "answer_correctness": settings.evaluation_answer_correctness_weight,
        "technical_knowledge": settings.evaluation_technical_knowledge_weight,
        "problem_solving_and_reasoning": settings.evaluation_reasoning_weight,
        "communication": settings.evaluation_communication_weight,
        "skill_and_role_alignment": settings.evaluation_role_alignment_weight,
    }
    if existing is None:
        evaluation = InterviewEvaluation(
            interview_id=interview.id,
            candidate_id=interview.candidate_id,
            status="PENDING",
            model_name=settings.groq_reasoning_model,
            weights=weights,
        )
        db.add(evaluation)
        await db.flush()
    else:
        evaluation = existing
        evaluation.status = "PENDING"
        evaluation.error_message = None
        evaluation.weights = weights
        evaluation.model_name = settings.groq_reasoning_model

    await db.commit()
    evaluation.status = "PROCESSING"
    await db.commit()

    try:
        result = await db.execute(
            select(Interview)
            .options(
                selectinload(Interview.candidate),
                selectinload(Interview.questions),
                selectinload(Interview.responses),
            )
            .where(Interview.id == interview.id)
        )
        interview = result.scalar_one()

        resume = await db.get(Resume, interview.resume_id) if interview.resume_id else None
        responses = {response.question_id: response for response in interview.responses}
        existing_question_evaluations = {
            str(item.get("question_id")): item
            for item in (evaluation.question_evaluations or [])
            if isinstance(item, dict) and item.get("question_id")
        }
        question_evaluations: list[dict[str, Any]] = []
        dimension_values: dict[str, list[float | None]] = {
            "answer_correctness": [],
            "technical_knowledge": [],
            "problem_solving_and_reasoning": [],
            "communication": [],
            "skill_and_role_alignment": [],
        }
        strengths: list[str] = list(evaluation.strengths or []) if retry_failed_only else []
        weaknesses: list[str] = list(evaluation.weaknesses or []) if retry_failed_only else []
        gaps: list[str] = list(evaluation.technical_skill_gaps or []) if retry_failed_only else []
        improvements: list[str] = list(evaluation.suggested_improvements or []) if retry_failed_only else []
        warnings: list[str] = []

        for question in sorted(interview.questions, key=lambda item: item.question_index):
            response = responses.get(question.id)
            answer = response.response_text.strip() if response and response.response_text else ""
            ref = str(question.id)

            # Retrying must leave completed question evaluations untouched.
            # It is safe to retry only the explicitly failed evaluations,
            # while an unavailable transcript remains unavailable rather than
            # being represented as a zero score.
            previous = existing_question_evaluations.get(ref)
            if retry_failed_only and previous and previous.get("status") != "FAILED":
                question_evaluations.append(previous)
                continue

            if not answer:
                warning = f"Question {question.question_index + 1} has no usable transcript answer."
                warnings.append(warning)
                question_evaluations.append({
                    "status": "NOT_EVALUABLE",
                    "question_id": ref,
                    "question_text": question.question_text,
                    "candidate_answer": "",
                    "correctness_score": None,
                    "technical_knowledge_assessment": _dimension("technical", None, [], [ref], "Insufficient evidence: no candidate answer was available."),
                    "reasoning_assessment": _dimension("reasoning", None, [], [ref], "Insufficient evidence: no candidate answer was available."),
                    "communication_assessment": _dimension("communication", None, [], [ref], "Insufficient evidence: no candidate answer was available."),
                    "explanation": "No transcript evidence was available for this question.",
                    "answered_correctly": [],
                    "missing_or_incorrect": ["The candidate did not provide an evaluable response."],
                    "evidence_excerpt": "",
                    "suggested_improvement": "Provide a complete spoken response to the question.",
                    "uncertainty_warning": "Unanswered or unavailable transcript.",
                    "error_message": None,
                })
                continue

            try:
                result_eval = await evaluate_interview_answer(
                    question={
                        "question_id": ref,
                        "question": question.question_text,
                        "topic": question.topic,
                        "question_type": question.question_type,
                        "difficulty": question.difficulty,
                    },
                    answer=answer,
                    target_role=interview.role,
                    seniority=(interview.configuration or {}).get("seniority"),
                    candidate_profile={
                        "skill_category": interview.candidate.skill_category,
                        "resume_context": (resume.extracted_text[:8000] if resume else ""),
                    },
                    role_requirements=[],
                    expected_concepts=question.expected_concepts or [],
                    retrieved_rubric=[],
                    retrieved_technical_context=[],
                )
            except Exception as exc:
                message = f"AI evaluation failed: {exc}"
                logger.warning(
                    "Evaluation failed for interview %s, question %s: %s",
                    interview.id,
                    question.id,
                    exc,
                )
                warnings.append(
                    f"Question {question.question_index + 1} could not be evaluated and can be retried by an Admin."
                )
                question_evaluations.append({
                    "status": "FAILED",
                    "question_id": ref,
                    "question_text": question.question_text,
                    "candidate_answer": answer,
                    "correctness_score": None,
                    "technical_knowledge_assessment": _dimension("technical", None, [], [ref], "Pending retry after AI evaluation failure."),
                    "reasoning_assessment": _dimension("reasoning", None, [], [ref], "Pending retry after AI evaluation failure."),
                    "communication_assessment": _dimension("communication", None, [], [ref], "Pending retry after AI evaluation failure."),
                    "explanation": "This answer was not scored because the AI evaluation did not complete.",
                    "answered_correctly": [],
                    "missing_or_incorrect": [],
                    "evidence_excerpt": answer[:500],
                    "suggested_improvement": "Retry this AI evaluation before recording a final hiring decision.",
                    "uncertainty_warning": "Evaluation failed; this answer has no score.",
                    "error_message": message,
                })
                continue

            technical = _average([
                _to_five(result_eval.technical_correctness.score if result_eval.technical_correctness else None),
                _to_five(result_eval.conceptual_understanding.score if result_eval.conceptual_understanding else None),
                _to_five(result_eval.depth_score),
            ])
            reasoning = _average([
                _to_five(result_eval.reasoning_score),
                _to_five(result_eval.reasoning.score if result_eval.reasoning else None),
                _to_five(result_eval.problem_solving.score if result_eval.problem_solving else None),
            ])
            communication = _average([
                _to_five(result_eval.communication_score),
                _to_five(result_eval.communication.score if result_eval.communication else None),
            ])
            correctness = _to_five(result_eval.correctness_score)
            role_alignment = _to_five(
                result_eval.role_fit_score
                if result_eval.role_fit_score is not None
                else (result_eval.role_alignment.score if result_eval.role_alignment else None)
            )

            dimension_values["answer_correctness"].append(correctness)
            dimension_values["technical_knowledge"].append(technical)
            dimension_values["problem_solving_and_reasoning"].append(reasoning)
            dimension_values["communication"].append(communication)
            dimension_values["skill_and_role_alignment"].append(role_alignment)

            evidence = [item.evidence for item in result_eval.answer_evidence]
            strengths.extend(result_eval.strengths)
            gaps.extend(result_eval.skill_gaps)
            gaps.extend(result_eval.missing_expected_concepts)
            weaknesses.extend(result_eval.contradictions)
            weaknesses.extend(result_eval.unsupported_claims)
            improvements.extend(result_eval.skill_gaps)
            improvements.extend(result_eval.missing_expected_concepts)

            question_evaluations.append({
                "status": "COMPLETED",
                "question_id": ref,
                "question_text": question.question_text,
                "candidate_answer": answer,
                "correctness_score": correctness,
                "technical_knowledge_assessment": _dimension(
                    "technical",
                    technical,
                    evidence,
                    [ref],
                    "Technical knowledge was assessed from the candidate's actual answer.",
                ),
                "reasoning_assessment": _dimension(
                    "reasoning",
                    reasoning,
                    evidence,
                    [ref],
                    "Problem-solving and reasoning were assessed from the response structure and evidence.",
                ),
                "communication_assessment": _dimension(
                    "communication",
                    communication,
                    evidence,
                    [ref],
                    "Communication reflects written transcript clarity and structure, not voice quality.",
                ),
                "role_alignment_score": role_alignment,
                "explanation": result_eval.final_evaluation or "No detailed explanation was returned.",
                "answered_correctly": result_eval.strengths,
                "missing_or_incorrect": _unique(result_eval.missing_expected_concepts + result_eval.contradictions),
                "evidence_excerpt": evidence[0][:500] if evidence else answer[:500],
                "suggested_improvement": "; ".join(_unique(result_eval.skill_gaps + result_eval.missing_expected_concepts)) or "Clarify and structure the answer with concrete reasoning.",
                "uncertainty_warning": None if result_eval.confidence_level != "low" else "Low-confidence assessment; transcription or evidence may be incomplete.",
                "error_message": None,
            })

        # Retry mode keeps earlier successful questions untouched. Rebuild the
        # aggregate from persisted question results so those answers remain in
        # the final report when failed questions later succeed.
        dimension_values = {
            "answer_correctness": [],
            "technical_knowledge": [],
            "problem_solving_and_reasoning": [],
            "communication": [],
            "skill_and_role_alignment": [],
        }
        for item in question_evaluations:
            if item.get("status") != "COMPLETED":
                continue
            dimension_values["answer_correctness"].append(item.get("correctness_score"))
            dimension_values["technical_knowledge"].append(
                (item.get("technical_knowledge_assessment") or {}).get("score")
            )
            dimension_values["problem_solving_and_reasoning"].append(
                (item.get("reasoning_assessment") or {}).get("score")
            )
            dimension_values["communication"].append(
                (item.get("communication_assessment") or {}).get("score")
            )
            dimension_values["skill_and_role_alignment"].append(
                item.get("role_alignment_score")
            )

        dimension_scores = {
            name: _average(values)
            for name, values in dimension_values.items()
        }
        missing = [name for name, score in dimension_scores.items() if score is None]
        for name in missing:
            warnings.append(f"Insufficient evidence for {name.replace('_', ' ')}.")

        evaluation_is_complete = bool(question_evaluations) and all(
            item.get("status") == "COMPLETED" for item in question_evaluations
        )
        weighted = sum(
            (dimension_scores.get(name) or 0.0) * weight * 20.0
            for name, weight in weights.items()
        )
        # A partial report is useful to an Admin, but it must never look like
        # a final candidate score. In particular, failed or missing answers
        # are not treated as zeroes.
        overall = round(min(100.0, weighted), 2) if evaluation_is_complete else None

        explanations = {
            name: {
                "score": score,
                "explanation": (
                    "Insufficient evidence: no qualifying candidate transcript was available."
                    if score is None
                    else f"Average rubric score across available answers: {score:.2f} out of 5."
                ),
                "insufficient_evidence": score is None,
            }
            for name, score in dimension_scores.items()
        }

        evaluation.status = "COMPLETED" if evaluation_is_complete else "PARTIAL"
        evaluation.overall_score = overall
        evaluation.answer_correctness_score = dimension_scores["answer_correctness"]
        evaluation.technical_knowledge_score = dimension_scores["technical_knowledge"]
        evaluation.reasoning_score = dimension_scores["problem_solving_and_reasoning"]
        evaluation.communication_score = dimension_scores["communication"]
        evaluation.role_alignment_score = dimension_scores["skill_and_role_alignment"]
        evaluation.dimension_explanations = explanations
        evaluation.question_evaluations = question_evaluations
        evaluation.strengths = _unique(strengths)
        evaluation.weaknesses = _unique(weaknesses)
        evaluation.technical_skill_gaps = _unique(gaps)
        evaluation.suggested_improvements = _unique(improvements)
        evaluation.insufficient_evidence_warnings = _unique(warnings)
        evaluation.summary = (
            "The AI assessment is based on the actual interview transcripts and requires human Admin review."
            if evaluation_is_complete
            else "Partial AI assessment: complete or retry every required question before a final score or hiring decision is available."
        )
        evaluation.model_name = settings.groq_reasoning_model
        evaluation.model_version = settings.groq_reasoning_model
        evaluation.weights = weights
        evaluation.metadata_json = {
            "interview_id": str(interview.id),
            "candidate_id": str(interview.candidate_id),
            "resume_id": str(interview.resume_id) if interview.resume_id else None,
            "evaluated_answer_count": sum(1 for item in question_evaluations if item["candidate_answer"]),
            "completed_question_count": sum(1 for item in question_evaluations if item.get("status") == "COMPLETED"),
            "failed_question_count": sum(1 for item in question_evaluations if item.get("status") == "FAILED"),
            "not_evaluable_question_count": sum(1 for item in question_evaluations if item.get("status") == "NOT_EVALUABLE"),
            "rubric": "0=no evidence; 1=very weak; 2=partial; 3=acceptable; 4=strong; 5=excellent",
        }
        evaluation.error_message = None
        evaluation.evaluated_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(evaluation)
        return evaluation
    except Exception as exc:
        logger.exception("Interview evaluation failed for interview %s", interview.id)
        evaluation.status = "FAILED"
        evaluation.error_message = str(exc)
        await db.commit()
        await db.refresh(evaluation)
        return evaluation
