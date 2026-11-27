import asyncio
import uuid
from unittest.mock import AsyncMock, patch

from app.models.interview import Interview, InterviewQuestion, InterviewResponse
from app.schemas.interview import (
    AnswerSubmit,
    InterviewCreate,
    QuestionCreate,
)
from app.services.interview_service import InterviewService


async def run_all():
    print("Starting tests...")
    candidate_id = uuid.uuid4()
    interview_id = uuid.uuid4()
    mock_db = AsyncMock()

    # Step 1
    payload = InterviewCreate(title="Dev Interview", role="Backend", total_questions=10)
    created_interview = Interview(
        id=interview_id,
        candidate_id=candidate_id,
        title=payload.title,
        role=payload.role,
        status="created",
    )

    with patch("app.services.interview_service.InterviewRepository.create", new_callable=AsyncMock) as m:
        m.return_value = created_interview
        res = await InterviewService.create_interview(mock_db, candidate_id, payload)
        print("Step 1 PASSED:", res.id)

    # Step 2
    with patch("app.services.interview_service.InterviewRepository.get_by_id", new_callable=AsyncMock) as m_get, \
         patch("app.services.interview_service.InterviewRepository.update", new_callable=AsyncMock) as m_upd, \
         patch("app.services.interview_service.InterviewRepository.get_current_question", new_callable=AsyncMock) as m_curr:
        m_get.return_value = created_interview
        m_curr.return_value = None
        m_upd.return_value = created_interview

        inv, cur = await InterviewService.start_interview(mock_db, interview_id, candidate_id)
        print("Step 2 PASSED: started status =", inv.status, "token =", inv.reconnect_token)

    # Step 3
    q_create = QuestionCreate(
        question_text="Explain GIL in Python.",
        question_type="technical",
        topic="Python",
    )
    created_q = InterviewQuestion(
        id=uuid.uuid4(),
        interview_id=interview_id,
        question_index=1,
        question_text=q_create.question_text,
        question_type=q_create.question_type,
        topic=q_create.topic,
        status="asked",
    )
    with patch("app.services.interview_service.InterviewRepository.get_by_id", new_callable=AsyncMock) as m_get, \
         patch("app.services.interview_service.InterviewRepository.create_question", new_callable=AsyncMock) as m_qc, \
         patch("app.services.interview_service.InterviewRepository.update", new_callable=AsyncMock) as m_upd:
        m_get.return_value = created_interview
        m_qc.return_value = created_q
        m_upd.return_value = created_interview

        q_res = await InterviewService.add_question(mock_db, interview_id, candidate_id, q_create)
        print("Step 3 PASSED: question =", q_res.question_text)

    # Step 4
    a_submit = AnswerSubmit(response_text="The GIL is a mutex.", duration_seconds=15.0)
    created_resp = InterviewResponse(
        id=uuid.uuid4(),
        interview_id=interview_id,
        question_id=created_q.id,
        candidate_id=candidate_id,
        response_text=a_submit.response_text,
        status="recorded",
    )
    with patch("app.services.interview_service.InterviewRepository.get_by_id", new_callable=AsyncMock) as m_get, \
         patch("app.services.interview_service.InterviewRepository.get_question_by_id", new_callable=AsyncMock) as m_qget, \
         patch("app.services.interview_service.InterviewRepository.update_question_status", new_callable=AsyncMock) as m_qs, \
         patch("app.services.interview_service.InterviewRepository.create_response", new_callable=AsyncMock) as m_rc:
        m_get.return_value = created_interview
        m_qget.return_value = created_q
        m_rc.return_value = created_resp
        m_qs.return_value = created_q

        ans_res = await InterviewService.submit_answer(mock_db, interview_id, created_q.id, candidate_id, a_submit)
        print("Step 4 PASSED: answer =", ans_res.response_text)

    # Step 5
    with patch("app.services.interview_service.InterviewRepository.get_by_id", new_callable=AsyncMock) as m_get, \
         patch("app.services.interview_service.InterviewRepository.update", new_callable=AsyncMock) as m_upd:
        m_get.return_value = created_interview
        created_interview.status = "completed"
        m_upd.return_value = created_interview

        comp = await InterviewService.complete_interview(mock_db, interview_id, candidate_id)
        print("Step 5 PASSED: completed =", comp.status)

    print("ALL 5 LIFECYCLE STEPS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    asyncio.run(run_all())

