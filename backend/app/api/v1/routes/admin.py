from __future__ import annotations

import logging
from datetime import datetime, timezone
from statistics import mean
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.dependencies import get_current_admin
from app.models.admin import Admin
from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.resume import Resume
from app.models.evaluation import InterviewEvaluation
from app.models.result_delivery import CandidateReport
from app.schemas.evaluation import InterviewEvaluationResponse
from app.services.result_delivery_service import (
    build_snapshot,
    delivery_response,
    latest_delivery,
    report_response,
    send_report_email,
    validate_release,
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["Admin"])


class CandidateStatusUpdate(BaseModel):
    is_active: bool


class InterviewDecisionUpdate(BaseModel):
    decision: Literal["advance", "selected", "hold", "reject"]
    notes: str = Field(default="", max_length=4000)
    candidate_message: str = Field(default="", max_length=4000)
    next_steps: str = Field(default="", max_length=4000)


class ReportApprovalUpdate(BaseModel):
    replace_existing: bool = False


def _admin_metadata(interview: Interview) -> dict:
    return (interview.configuration or {}).get("admin_review", {})


def _evaluation_report(evaluation: InterviewEvaluation | None) -> dict | None:
    """Expose the Admin-facing evaluation without mixing it with a decision."""
    if evaluation is None:
        return None
    return {
        "status": evaluation.status,
        "overall_score": evaluation.overall_score,
        "answer_correctness": evaluation.answer_correctness_score,
        "technical_knowledge": evaluation.technical_knowledge_score,
        "problem_solving_and_reasoning": evaluation.reasoning_score,
        "communication": evaluation.communication_score,
        "skill_and_role_alignment": evaluation.role_alignment_score,
        "dimension_scores": evaluation.dimension_explanations,
        "question_evaluations": evaluation.question_evaluations,
        "strengths": evaluation.strengths,
        "weaknesses": evaluation.weaknesses,
        "improvement_areas": evaluation.suggested_improvements,
        "technical_skill_gaps": evaluation.technical_skill_gaps,
        "insufficient_evidence_warnings": evaluation.insufficient_evidence_warnings,
        "final_assessment": evaluation.summary,
        "model_name": evaluation.model_name,
        "metadata": evaluation.metadata_json,
        "human_review_required": True,
    }


def _evaluation_response(
    evaluation: InterviewEvaluation,
) -> InterviewEvaluationResponse:
    """Serialize columns only; never recurse through ORM relationships."""
    return InterviewEvaluationResponse.model_validate(evaluation)


def _unique_text(items: list[str]) -> list[str]:
    return list(dict.fromkeys(item.strip() for item in items if item.strip()))


@router.get("/candidates")
async def list_candidates(
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    result = await db.execute(
        select(Candidate, func.count(Interview.id))
        .outerjoin(Interview, Interview.candidate_id == Candidate.id)
        .group_by(Candidate.id)
        .order_by(Candidate.created_at.desc())
    )
    candidates = result.all()
    candidate_ids = [candidate.id for candidate, _ in candidates]

    resume_counts: dict[UUID, int] = {}
    if candidate_ids:
        resume_result = await db.execute(
            select(Resume.candidate_id, func.count(Resume.id))
            .where(Resume.candidate_id.in_(candidate_ids))
            .group_by(Resume.candidate_id)
        )
        resume_counts = dict(resume_result.all())

    return [
        {
            "id": str(candidate.id),
            "full_name": candidate.full_name,
            "email": candidate.email,
            "phone_number": candidate.phone_number,
            "skill_category": candidate.skill_category,
            "is_active": candidate.is_active,
            "created_at": candidate.created_at,
            "interview_count": interview_count,
            "resume_count": resume_counts.get(candidate.id, 0),
        }
        for candidate, interview_count in candidates
    ]


@router.get("/candidates/{candidate_id}")
async def get_candidate(
    candidate_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    candidate = await db.get(Candidate, candidate_id)
    if candidate is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate not found.",
        )

    interview_result = await db.execute(
        select(Interview)
        .options(selectinload(Interview.responses), selectinload(Interview.evaluation))
        .where(Interview.candidate_id == candidate_id)
        .order_by(Interview.created_at.desc())
    )
    interviews = list(interview_result.scalars().all())

    resume_result = await db.execute(
        select(Resume)
        .where(Resume.candidate_id == candidate_id)
        .order_by(Resume.created_at.desc())
    )
    resumes = list(resume_result.scalars().all())

    return {
        "id": str(candidate.id),
        "full_name": candidate.full_name,
        "email": candidate.email,
        "phone_number": candidate.phone_number,
        "district": candidate.district,
        "preferred_language": candidate.preferred_language,
        "skill_category": candidate.skill_category,
        "is_active": candidate.is_active,
        "created_at": candidate.created_at,
        "resumes": [
            {
                "id": str(resume.id),
                "file_name": resume.file_name,
                "content_type": resume.content_type,
                "file_size": resume.file_size,
                "status": resume.status,
                "created_at": resume.created_at,
            }
            for resume in resumes
        ],
        "interviews": [
            {
                "id": str(interview.id),
                "title": interview.title,
                "role": interview.role,
                "status": interview.status,
                "started_at": interview.started_at,
                "completed_at": interview.completed_at,
                "answer_count": len(interview.responses),
                "evaluation_report": _evaluation_report(interview.evaluation),
                "evaluation_status": (
                    interview.evaluation.status if interview.evaluation else "NOT_EVALUATED"
                ),
                "decision": _admin_metadata(interview).get("decision"),
            }
            for interview in interviews
        ],
    }


@router.patch("/candidates/{candidate_id}/status")
async def update_candidate_status(
    candidate_id: UUID,
    payload: CandidateStatusUpdate,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    candidate = await db.get(Candidate, candidate_id)
    if candidate is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate not found.",
        )

    candidate.is_active = payload.is_active
    await db.commit()
    return {"id": str(candidate.id), "is_active": candidate.is_active}


@router.get("/resumes/{resume_id}")
async def get_resume(
    resume_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    resume = await db.get(Resume, resume_id)
    if resume is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )
    return {
        "id": str(resume.id),
        "candidate_id": str(resume.candidate_id),
        "file_name": resume.file_name,
        "content_type": resume.content_type,
        "file_size": resume.file_size,
        "status": resume.status,
        "created_at": resume.created_at,
        "extracted_text": resume.extracted_text,
    }


@router.get("/interviews")
async def list_interviews(
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    result = await db.execute(
        select(Interview)
        .options(
            selectinload(Interview.candidate),
            selectinload(Interview.responses),
            selectinload(Interview.evaluation),
        )
        .order_by(Interview.created_at.desc())
    )
    interviews = list(result.scalars().all())
    return [
        {
            "id": str(interview.id),
            "title": interview.title,
            "role": interview.role,
            "status": interview.status,
            "started_at": interview.started_at,
            "completed_at": interview.completed_at,
            "total_questions": interview.total_questions,
            "answered_questions": len(interview.responses),
            "candidate": {
                "id": str(interview.candidate.id),
                "full_name": interview.candidate.full_name,
                "email": interview.candidate.email,
                "skill_category": interview.candidate.skill_category,
            },
            "evaluation_report": _evaluation_report(interview.evaluation),
            "evaluation_status": (
                interview.evaluation.status if interview.evaluation else "NOT_EVALUATED"
            ),
            "decision": _admin_metadata(interview).get("decision"),
        }
        for interview in interviews
    ]


@router.get("/interviews/{interview_id}")
async def get_interview(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    result = await db.execute(
        select(Interview)
        .options(
            selectinload(Interview.candidate),
            selectinload(Interview.questions),
            selectinload(Interview.responses),
            selectinload(Interview.evaluation),
        )
        .where(Interview.id == interview_id)
    )
    interview = result.scalar_one_or_none()
    if interview is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview not found.",
        )

    responses_by_question = {
        response.question_id: response for response in interview.responses
    }
    candidate = interview.candidate
    candidate_resume = None
    if interview.resume_id is not None:
        candidate_resume = await db.get(Resume, interview.resume_id)

    metadata = _admin_metadata(interview)
    return {
        "id": str(interview.id),
        "title": interview.title,
        "role": interview.role,
        "status": interview.status,
        "started_at": interview.started_at,
        "completed_at": interview.completed_at,
        "total_questions": interview.total_questions,
        "candidate": {
            "id": str(candidate.id),
            "full_name": candidate.full_name,
            "email": candidate.email,
            "phone_number": candidate.phone_number,
            "district": candidate.district,
            "preferred_language": candidate.preferred_language,
            "skill_category": candidate.skill_category,
        },
        "resume": (
            {
                "id": str(candidate_resume.id),
                "file_name": candidate_resume.file_name,
                "extracted_text": candidate_resume.extracted_text,
            }
            if candidate_resume
            else None
        ),
        "evaluation_status": (
            interview.evaluation.status if interview.evaluation else "NOT_EVALUATED"
        ),
        "evaluation_report": _evaluation_report(interview.evaluation),
        "decision": metadata.get("decision"),
        "responses": [
            {
                "question_index": question.question_index,
                "question_text": question.question_text,
                "topic": question.topic,
                "question_type": question.question_type,
                "response_text": (
                    responses_by_question[question.id].response_text
                    if question.id in responses_by_question
                    else ""
                ),
                "duration_seconds": (
                    responses_by_question[question.id].duration_seconds
                    if question.id in responses_by_question
                    else None
                ),
                "submitted_at": (
                    responses_by_question[question.id].created_at
                    if question.id in responses_by_question
                    else None
                ),
                "evaluation": (
                    responses_by_question[question.id].evaluation
                    if question.id in responses_by_question
                    else None
                ),
                "score": (
                    responses_by_question[question.id].score
                    if question.id in responses_by_question
                    else None
                ),
            }
            for question in sorted(
                interview.questions,
                key=lambda item: item.question_index,
            )
        ],
    }


def _valid_score(*scores: float | None) -> float | None:
    values = [score for score in scores if score is not None]
    return round(mean(values), 2) if values else None


@router.post(
    "/interviews/{interview_id}/evaluate",
    response_model=InterviewEvaluationResponse,
)
async def evaluate_interview(
    interview_id: UUID,
    reevaluate: bool = False,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    interview = await db.get(Interview, interview_id)
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found.")
    if interview.status != "completed":
        raise HTTPException(status_code=409, detail="Only completed interviews can be evaluated.")
    if not reevaluate:
        existing_result = await db.execute(
            select(InterviewEvaluation).where(InterviewEvaluation.interview_id == interview_id)
        )
        existing = existing_result.scalar_one_or_none()
        if existing and existing.status == "COMPLETED":
            return _evaluation_response(existing)

    from app.services.evaluation_service import generate_evaluation

    evaluation = await generate_evaluation(db, interview, reevaluate=reevaluate)
    if evaluation.status == "FAILED":
        raise HTTPException(
            status_code=502,
            detail=f"AI evaluation failed: {evaluation.error_message or 'Unknown LLM error'}",
        )
    return _evaluation_response(evaluation)


@router.get("/evaluations")
async def list_evaluations(
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    result = await db.execute(
        select(InterviewEvaluation)
        .options(
            selectinload(InterviewEvaluation.interview).selectinload(Interview.candidate)
        )
        .order_by(InterviewEvaluation.created_at.desc())
    )
    evaluations = list(result.scalars().all())
    return [
        {
            "id": str(item.id),
            "interview_id": str(item.interview_id),
            "candidate_id": str(item.candidate_id),
            "status": item.status,
            "overall_score": item.overall_score,
            "model_name": item.model_name,
            "evaluated_at": item.evaluated_at,
            "candidate": {
                "id": str(item.interview.candidate.id),
                "full_name": item.interview.candidate.full_name,
                "email": item.interview.candidate.email,
            },
            "interview": {
                "title": item.interview.title,
                "role": item.interview.role,
                "completed_at": item.interview.completed_at,
            },
        }
        for item in evaluations
    ]


@router.get(
    "/interviews/{interview_id}/evaluation",
    response_model=InterviewEvaluationResponse,
)
async def get_interview_evaluation(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    result = await db.execute(
        select(InterviewEvaluation).where(InterviewEvaluation.interview_id == interview_id)
    )
    evaluation = result.scalar_one_or_none()
    if evaluation is None:
        raise HTTPException(status_code=404, detail="Evaluation not found.")
    return _evaluation_response(evaluation)


@router.get("/interviews/{interview_id}/evaluation/status")
async def get_evaluation_status(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    result = await db.execute(
        select(InterviewEvaluation).where(InterviewEvaluation.interview_id == interview_id)
    )
    evaluation = result.scalar_one_or_none()
    if evaluation is None:
        return {"status": "NOT_EVALUATED", "error_message": None}
    return {
        "status": evaluation.status,
        "error_message": evaluation.error_message,
        "evaluated_at": evaluation.evaluated_at,
    }


@router.post("/interviews/{interview_id}/evaluation/retry")
async def retry_evaluation(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    return await evaluate_interview(
        interview_id=interview_id,
        reevaluate=True,
        db=db,
        admin=admin,
    )


@router.post(
    "/interviews/{interview_id}/evaluation/retry-failed",
    response_model=InterviewEvaluationResponse,
)
async def retry_failed_evaluations(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    """Retry only failed question evaluations; retain completed evidence."""
    interview = await db.get(Interview, interview_id)
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found.")
    if interview.status != "completed":
        raise HTTPException(status_code=409, detail="Only completed interviews can be evaluated.")

    result = await db.execute(
        select(InterviewEvaluation).where(InterviewEvaluation.interview_id == interview_id)
    )
    evaluation = result.scalar_one_or_none()
    if evaluation is None:
        raise HTTPException(status_code=409, detail="Run the initial evaluation before retrying questions.")
    failed_questions = [
        item
        for item in (evaluation.question_evaluations or [])
        if isinstance(item, dict) and item.get("status") == "FAILED"
    ]
    if not failed_questions:
        raise HTTPException(status_code=409, detail="This evaluation has no failed questions to retry.")

    from app.services.evaluation_service import generate_evaluation

    evaluation = await generate_evaluation(
        db,
        interview,
        retry_failed_only=True,
    )
    return _evaluation_response(evaluation)


@router.post("/interviews/{interview_id}/evaluate-legacy")
async def evaluate_interview_legacy(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    result = await db.execute(
        select(Interview)
        .options(
            selectinload(Interview.candidate),
            selectinload(Interview.questions),
            selectinload(Interview.responses),
        )
        .where(Interview.id == interview_id)
    )
    interview = result.scalar_one_or_none()
    if interview is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview not found.",
        )
    if interview.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only completed interviews can be evaluated.",
        )
    if not interview.responses:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This interview has no submitted answers to evaluate.",
        )

    from app.ai.chains.evaluation_chain import evaluate_interview_answer

    responses_by_question = {
        response.question_id: response for response in interview.responses
    }
    evaluated = []
    for question in sorted(interview.questions, key=lambda item: item.question_index):
        response = responses_by_question.get(question.id)
        if response is None or not response.response_text.strip():
            continue
        try:
            answer_evaluation = await evaluate_interview_answer(
                question={
                    "question_id": str(question.id),
                    "question": question.question_text,
                    "topic": question.topic,
                    "question_type": question.question_type,
                    "difficulty": question.difficulty,
                },
                answer=response.response_text,
                target_role=interview.role,
                seniority=(interview.configuration or {}).get("seniority"),
                candidate_profile={
                    "skill_category": interview.candidate.skill_category,
                },
                role_requirements=[],
                expected_concepts=question.expected_concepts or [],
                retrieved_rubric=[],
                retrieved_technical_context=[],
            )
        except Exception as exc:
            logger.exception(
                "Interview evaluation failed for interview %s, question %s",
                interview_id,
                question.id,
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI evaluation failed. No partial report was saved; retry later.",
            ) from exc

        payload = answer_evaluation.model_dump(mode="json")
        technical = _valid_score(
            answer_evaluation.technical_correctness.score
            if answer_evaluation.technical_correctness
            else None,
            answer_evaluation.conceptual_understanding.score
            if answer_evaluation.conceptual_understanding
            else None,
            answer_evaluation.practical_application.score
            if answer_evaluation.practical_application
            else None,
            answer_evaluation.depth_score,
        )
        reasoning = _valid_score(
            answer_evaluation.reasoning_score,
            answer_evaluation.reasoning.score
            if answer_evaluation.reasoning
            else None,
            answer_evaluation.problem_solving.score
            if answer_evaluation.problem_solving
            else None,
        )
        dimensions = {
            "answer_correctness": (
                answer_evaluation.correctness_score
                if answer_evaluation.correctness_score is not None
                else (
                    answer_evaluation.technical_correctness.score
                    if answer_evaluation.technical_correctness
                    else None
                )
            ),
            "technical_knowledge": technical,
            "problem_solving_and_reasoning": reasoning,
            "communication": (
                answer_evaluation.communication_score
                if answer_evaluation.communication_score is not None
                else (
                    answer_evaluation.communication.score
                    if answer_evaluation.communication
                    else None
                )
            ),
            "skill_matching": (
                answer_evaluation.role_fit_score
                if answer_evaluation.role_fit_score is not None
                else (
                    answer_evaluation.role_alignment.score
                    if answer_evaluation.role_alignment
                    else None
                )
            ),
        }
        missing_dimensions = [
            dimension for dimension, score in dimensions.items()
            if score is None
        ]
        if missing_dimensions:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=(
                    "AI evaluation omitted required score dimensions: "
                    + ", ".join(missing_dimensions)
                ),
            )
        response.evaluation = payload
        response.score = _valid_score(*dimensions.values())
        evaluated.append(
            {
                "question": question,
                "response": response,
                "evaluation": answer_evaluation,
                "dimensions": dimensions,
            }
        )

    if not evaluated:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This interview has no non-empty answers to evaluate.",
        )

    dimension_scores = {
        dimension: _valid_score(
            *(item["dimensions"][dimension] for item in evaluated)
        )
        for dimension in evaluated[0]["dimensions"]
    }
    topic_scores: dict[str, list[float]] = {}
    strengths: list[str] = []
    improvement_areas: list[str] = []
    for item in evaluated:
        topic_score = item["dimensions"]["technical_knowledge"]
        if topic_score is not None:
            topic_scores.setdefault(item["question"].topic, []).append(topic_score)
        strengths.extend(item["evaluation"].strengths)
        improvement_areas.extend(item["evaluation"].skill_gaps)
        improvement_areas.extend(item["evaluation"].missing_expected_concepts)
        improvement_areas.extend(item["evaluation"].contradictions)

    overall_score = _valid_score(*dimension_scores.values())
    if overall_score is None:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI evaluation returned no usable scoring dimensions.",
        )
    assessment = (
        "Strong evidence of role readiness"
        if overall_score >= 8
        else "Promising evidence with areas to validate"
        if overall_score >= 6
        else "Additional development is recommended"
    )
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "evaluated_answer_count": len(evaluated),
        "overall_score": overall_score,
        "dimension_scores": dimension_scores,
        "skill_scores": {
            topic: round(mean(scores), 2)
            for topic, scores in sorted(topic_scores.items())
        },
        "strengths": _unique_text(strengths),
        "improvement_areas": _unique_text(improvement_areas),
        "final_assessment": assessment,
        "human_review_required": True,
    }

    configuration = dict(interview.configuration or {})
    metadata = dict(configuration.get("admin_review", {}))
    metadata["report"] = report
    metadata["evaluated_by"] = str(admin.id)
    configuration["admin_review"] = metadata
    interview.configuration = configuration
    interview.updated_at = datetime.utcnow()
    await db.commit()
    return report


@router.put("/interviews/{interview_id}/decision")
async def set_interview_decision(
    interview_id: UUID,
    payload: InterviewDecisionUpdate,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    interview = await db.get(Interview, interview_id)
    if interview is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview not found.",
        )
    if interview.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A decision can only be recorded for a completed interview.",
        )

    evaluation_result = await db.execute(
        select(InterviewEvaluation).where(InterviewEvaluation.interview_id == interview_id)
    )
    evaluation = evaluation_result.scalar_one_or_none()
    if evaluation is None or evaluation.status != "COMPLETED":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Complete every required AI evaluation before recording a final hiring decision.",
        )

    configuration = dict(interview.configuration or {})
    metadata = dict(configuration.get("admin_review", {}))
    decision = {
        "value": payload.decision,
        "notes": payload.notes.strip(),
        "candidate_message": payload.candidate_message.strip(),
        "next_steps": payload.next_steps.strip(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "updated_by": str(admin.id),
    }
    metadata["decision"] = decision
    configuration["admin_review"] = metadata
    interview.configuration = configuration
    interview.updated_at = datetime.utcnow()
    await db.commit()
    return decision


async def _result_subjects(db: AsyncSession, interview_id: UUID):
    result = await db.execute(
        select(Interview)
        .options(selectinload(Interview.candidate), selectinload(Interview.evaluation))
        .where(Interview.id == interview_id)
    )
    interview = result.scalar_one_or_none()
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found.")
    return interview, interview.candidate, interview.evaluation


@router.get("/interviews/{interview_id}/result")
async def get_result_delivery_state(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    interview, candidate, evaluation = await _result_subjects(db, interview_id)
    report_result = await db.execute(select(CandidateReport).where(CandidateReport.interview_id == interview.id))
    report = report_result.scalar_one_or_none()
    delivery = await latest_delivery(db, report.id) if report else None
    preview = None
    try:
        if evaluation is not None:
            preview = build_snapshot(interview, candidate, evaluation)
    except HTTPException:
        pass
    return {
        "evaluation_complete": bool(evaluation and evaluation.status == "COMPLETED"),
        "recipient_email": candidate.email,
        "recipient_verified": candidate.is_verified,
        "report": report_response(report) if report else None,
        "preview": preview,
        "email_delivery": delivery_response(delivery),
    }


@router.post("/interviews/{interview_id}/result/approve")
async def approve_candidate_report(
    interview_id: UUID,
    payload: ReportApprovalUpdate,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    interview, candidate, evaluation = await _result_subjects(db, interview_id)
    validate_release(interview, evaluation)
    existing_result = await db.execute(select(CandidateReport).where(CandidateReport.interview_id == interview.id))
    report = existing_result.scalar_one_or_none()
    if report and not payload.replace_existing:
        return report_response(report)
    now = datetime.now(timezone.utc)
    snapshot = build_snapshot(interview, candidate, evaluation)
    if report:
        history = list(report.snapshot_history or [])
        history.append({
            "version": report.version,
            "snapshot": report.snapshot,
            "replaced_at": now.isoformat(),
            "replaced_by_admin_id": str(admin.id),
        })
        report.snapshot_history = history
        report.snapshot = snapshot
        report.version += 1
        report.evaluation_id = evaluation.id
        report.approved_by_admin_id = admin.id
        report.approved_at = now
        report.released_at = now
    else:
        report = CandidateReport(
            interview_id=interview.id, candidate_id=candidate.id, evaluation_id=evaluation.id,
            snapshot=snapshot, approved_by_admin_id=admin.id, approved_at=now, released_at=now,
        )
        db.add(report)
    await db.commit()
    await db.refresh(report)
    return report_response(report)


@router.get("/interviews/{interview_id}/result/email-preview")
async def preview_result_email(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    from app.services.result_delivery_service import _email_content

    result = await db.execute(select(CandidateReport).where(CandidateReport.interview_id == interview_id))
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=409, detail="Approve the candidate report before previewing email.")
    subject, text, html = _email_content(report)
    candidate = await db.get(Candidate, report.candidate_id)
    return {"recipient_email": candidate.email if candidate else None, "subject": subject, "text": text, "html": html}


@router.post("/interviews/{interview_id}/result/send")
async def send_candidate_results(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    interview, candidate, _ = await _result_subjects(db, interview_id)
    result = await db.execute(select(CandidateReport).where(CandidateReport.interview_id == interview.id))
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=409, detail="Approve the candidate report before sending results.")
    return delivery_response(await send_report_email(db, report, candidate, admin))


@router.post("/interviews/{interview_id}/result/resend")
async def resend_candidate_results(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    interview, candidate, _ = await _result_subjects(db, interview_id)
    result = await db.execute(select(CandidateReport).where(CandidateReport.interview_id == interview.id))
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=409, detail="Approve the candidate report before resending results.")
    return delivery_response(await send_report_email(db, report, candidate, admin, resend=True))
