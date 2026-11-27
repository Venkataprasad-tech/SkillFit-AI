from __future__ import annotations

import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest

from app.ai.chains.evaluation_chain import AnswerEvaluationError
from app.ai.structured_output.answer_evaluation import (
    AnswerEvaluation,
    EvaluationDimension,
)
from app.api.v1.routes.admin import InterviewDecisionUpdate, set_interview_decision
from fastapi import HTTPException
from app.services.evaluation_service import generate_evaluation


class _Result:
    def __init__(self, value):
        self.value = value

    def scalar_one_or_none(self):
        return self.value

    def scalar_one(self):
        return self.value


def _answer_evaluation(question_id: str) -> AnswerEvaluation:
    def dimension(name: str) -> EvaluationDimension:
        return EvaluationDimension(
            dimension=name,
            score=8,
            evidence=["The candidate gave relevant evidence."],
            explanation="Strong answer.",
        )

    return AnswerEvaluation(
        question_id=question_id,
        question="Question",
        answer="Candidate answer",
        target_role="Backend Developer",
        answer_evidence=[],
        technical_correctness=dimension("technical_correctness"),
        conceptual_understanding=dimension("conceptual_understanding"),
        practical_application=dimension("practical_application"),
        reasoning=dimension("reasoning"),
        problem_solving=dimension("problem_solving"),
        communication=dimension("communication"),
        role_alignment=dimension("role_alignment"),
        depth=dimension("depth"),
        completeness=dimension("completeness"),
        correctness_score=8,
        depth_score=8,
        reasoning_score=8,
        practical_score=8,
        communication_score=8,
        role_fit_score=8,
        confidence_level="high",
        strengths=["Clear technical explanation"],
        final_evaluation="Strong answer.",
    )


@pytest.mark.asyncio
async def test_partial_evaluation_keeps_successes_and_retry_completes_report():
    interview_id = uuid.uuid4()
    candidate_id = uuid.uuid4()
    first_question_id = uuid.uuid4()
    second_question_id = uuid.uuid4()
    questions = [
        SimpleNamespace(
            id=first_question_id,
            question_index=0,
            question_text="First question",
            topic="Python",
            question_type="technical",
            difficulty="medium",
            expected_concepts=[],
        ),
        SimpleNamespace(
            id=second_question_id,
            question_index=1,
            question_text="Second question",
            topic="FastAPI",
            question_type="technical",
            difficulty="medium",
            expected_concepts=[],
        ),
    ]
    responses = [
        SimpleNamespace(question_id=first_question_id, response_text="First answer"),
        SimpleNamespace(question_id=second_question_id, response_text="Second answer"),
    ]
    interview = SimpleNamespace(
        id=interview_id,
        candidate_id=candidate_id,
        resume_id=None,
        role="Backend Developer",
        configuration={},
        candidate=SimpleNamespace(skill_category="Software Engineering"),
        questions=questions,
        responses=responses,
    )
    db = AsyncMock()
    db.add = Mock()
    db.flush = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()

    # The first run has one good result and one provider/schema failure.
    db.execute.side_effect = [_Result(None), _Result(interview)]
    with patch(
        "app.services.evaluation_service.evaluate_interview_answer",
        side_effect=[
            _answer_evaluation(str(first_question_id)),
            AnswerEvaluationError("LLM returned invalid JSON"),
        ],
    ):
        partial = await generate_evaluation(db, interview)

    assert partial.status == "PARTIAL"
    assert partial.overall_score is None
    assert [item["status"] for item in partial.question_evaluations] == [
        "COMPLETED",
        "FAILED",
    ]
    assert partial.question_evaluations[1]["correctness_score"] is None

    # Retrying evaluates only the failed question and preserves the completed
    # question in both the question-level record and final aggregation.
    db.execute.side_effect = [_Result(partial), _Result(interview)]
    with patch(
        "app.services.evaluation_service.evaluate_interview_answer",
        return_value=_answer_evaluation(str(second_question_id)),
    ) as evaluate:
        completed = await generate_evaluation(
            db,
            interview,
            retry_failed_only=True,
        )

    evaluate.assert_awaited_once()
    assert completed.status == "COMPLETED"
    assert completed.overall_score is not None
    assert [item["status"] for item in completed.question_evaluations] == [
        "COMPLETED",
        "COMPLETED",
    ]


@pytest.mark.asyncio
async def test_final_hiring_decision_requires_a_completed_evaluation():
    interview_id = uuid.uuid4()
    interview = SimpleNamespace(
        id=interview_id,
        status="completed",
        configuration={},
        updated_at=None,
    )
    db = AsyncMock()
    db.get.return_value = interview
    db.execute.return_value = _Result(SimpleNamespace(status="PARTIAL"))

    with pytest.raises(HTTPException) as error:
        await set_interview_decision(
            interview_id,
            InterviewDecisionUpdate(decision="hold"),
            db,
            SimpleNamespace(id=uuid.uuid4()),
        )

    assert error.value.status_code == 409
    assert "Complete every required AI evaluation" in error.value.detail
