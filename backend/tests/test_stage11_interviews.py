from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

import pytest
from fastapi import HTTPException
from app.ai.structured_output.question_schema import (
    InterviewQuestion as GeneratedQuestion,
)
from app.models.interview import Interview, InterviewQuestion, InterviewResponse
from app.schemas.interview import (
    AnswerSubmit,
    InterviewCreate,
    InterviewDetailResponse,
    InterviewResponse as InterviewResponseSchema,
    QuestionCreate,
    QuestionResponse,
    SessionReconnectRequest,
    SessionStartResponse,
)
from app.services.interview_service import InterviewService


def test_interview_schemas():
    # 1. InterviewCreate
    create_payload = InterviewCreate(
        title="Senior Python Backend Engineer",
        role="Backend Developer",
        total_questions=8,
        configuration={"difficulty": "hard"},
    )
    assert create_payload.title == "Senior Python Backend Engineer"
    assert create_payload.total_questions == 8
    assert create_payload.configuration["difficulty"] == "hard"

    # 2. QuestionCreate
    q_payload = QuestionCreate(
        question_text="How does asyncio event loop handle I/O operations?",
        question_type="technical",
        topic="Python Async",
        difficulty="hard",
        expected_concepts=["event loop", "non-blocking", "epoll/select", "coroutines"],
    )
    assert q_payload.question_type == "technical"
    assert len(q_payload.expected_concepts) == 4

    # 3. AnswerSubmit
    a_payload = AnswerSubmit(
        response_text="The event loop registers file descriptors with OS polling mechanisms...",
        duration_seconds=42.5,
    )
    assert a_payload.duration_seconds == 42.5

    # 4. SessionReconnectRequest
    reconnect_req = SessionReconnectRequest(reconnect_token="test-token-1234567890")
    assert reconnect_req.reconnect_token == "test-token-1234567890"


@pytest.mark.asyncio
async def test_interview_service_create_and_lifecycle():
    candidate_id = uuid.uuid4()
    interview_id = uuid.uuid4()
    mock_db = AsyncMock()

    # 1. Test create_interview
    payload = InterviewCreate(
        title="Full Stack Developer Interview",
        role="Fullstack Developer",
        total_questions=10,
    )

    created_interview = Interview(
        id=interview_id,
        candidate_id=candidate_id,
        title=payload.title,
        role=payload.role,
        status="created",
        total_questions=10,
        current_question_index=0,
    )

    with patch("app.services.interview_service.InterviewRepository.create", new_callable=AsyncMock) as mock_create:
        mock_create.return_value = created_interview
        result = await InterviewService.create_interview(mock_db, candidate_id, payload)
        assert result.id == interview_id
        assert result.status == "created"
        mock_create.assert_awaited_once()

    # 2. Test start_interview
    with patch("app.services.interview_service.InterviewRepository.get_by_id", new_callable=AsyncMock) as mock_get, \
         patch("app.services.interview_service.InterviewRepository.get_active_by_candidate", new_callable=AsyncMock) as mock_active, \
         patch("app.services.interview_service.InterviewRepository.get_current_question", new_callable=AsyncMock) as mock_curr, \
         patch("app.services.interview_service.generate_interview_question", new_callable=AsyncMock) as mock_generate:

        mock_get.return_value = created_interview
        mock_active.return_value = None
        mock_curr.return_value = None
        mock_db.add = Mock()
        mock_db.get.return_value = SimpleNamespace(
            skill_category="Software Engineering",
            preferred_language="English",
        )
        mock_generate.return_value = GeneratedQuestion(
            question_id="q-1",
            question="Describe how you would design a REST API.",
            question_type="technical",
            topic="API design",
            target_role="Backend Developer",
            purpose="Assess backend design fundamentals.",
        )

        interview, current_q = await InterviewService.start_interview(mock_db, interview_id, candidate_id)
        assert interview.status == "in_progress"
        assert interview.reconnect_token is not None
        assert current_q.question_text == "Describe how you would design a REST API."
        assert current_q.question_index == 1
        mock_generate.assert_awaited_once()

    # A candidate cannot start a second active interview.
    active_interview = Interview(
        id=uuid.uuid4(),
        candidate_id=candidate_id,
        title="Active interview",
        role="Backend Developer",
        status="in_progress",
    )
    with patch("app.services.interview_service.InterviewRepository.get_by_id", new_callable=AsyncMock) as mock_get, \
         patch("app.services.interview_service.InterviewRepository.get_active_by_candidate", new_callable=AsyncMock) as mock_active:
        mock_get.return_value = created_interview
        mock_active.return_value = active_interview

        with pytest.raises(HTTPException) as exc_info:
            await InterviewService.start_interview(
                mock_db,
                interview_id,
                candidate_id,
            )

        assert exc_info.value.status_code == 409

    # 3. Test add_question
    q_create = QuestionCreate(
        question_text="Explain Python GIL and its implications.",
        question_type="technical",
        topic="Python Internals",
    )
    question_id = uuid.uuid4()
    created_q = InterviewQuestion(
        id=question_id,
        interview_id=interview_id,
        question_index=1,
        question_text=q_create.question_text,
        question_type=q_create.question_type,
        topic=q_create.topic,
        status="asked",
    )

    with patch("app.services.interview_service.InterviewRepository.get_by_id", new_callable=AsyncMock) as mock_get, \
         patch("app.services.interview_service.InterviewRepository.create_question", new_callable=AsyncMock) as mock_q_create, \
         patch("app.services.interview_service.InterviewRepository.update", new_callable=AsyncMock):

        mock_get.return_value = created_interview
        mock_q_create.return_value = created_q

        q_res = await InterviewService.add_question(mock_db, interview_id, candidate_id, q_create)
        assert q_res.question_index == 1
        assert q_res.status == "asked"

    # 4. Test submit_answer
    a_submit = AnswerSubmit(
        response_text="The GIL is a mutex that protects Python objects from concurrent thread execution.",
        duration_seconds=25.0,
    )
    response_id = uuid.uuid4()
    created_resp = InterviewResponse(
        id=response_id,
        interview_id=interview_id,
        question_id=question_id,
        candidate_id=candidate_id,
        response_text=a_submit.response_text,
        duration_seconds=25.0,
        status="recorded",
    )

    with patch("app.services.interview_service.InterviewRepository.get_by_id", new_callable=AsyncMock) as mock_get, \
         patch("app.services.interview_service.InterviewRepository.get_question_by_id", new_callable=AsyncMock) as mock_q_get, \
         patch("app.services.interview_service.InterviewRepository.update_question_status", new_callable=AsyncMock) as mock_q_stat, \
         patch("app.services.interview_service.InterviewRepository.create_response", new_callable=AsyncMock) as mock_resp_create:

        mock_get.return_value = created_interview
        mock_q_get.return_value = created_q
        mock_resp_create.return_value = created_resp

        ans_res = await InterviewService.submit_answer(mock_db, interview_id, question_id, candidate_id, a_submit)
        assert ans_res.response_text.startswith("The GIL")
        mock_q_stat.assert_awaited_with(db=mock_db, question=created_q, status="answered")

    # 5. Test complete_interview
    with patch("app.services.interview_service.InterviewRepository.get_by_id", new_callable=AsyncMock) as mock_get, \
         patch("app.services.interview_service.InterviewRepository.update", new_callable=AsyncMock) as mock_upd:

        mock_get.return_value = created_interview
        completed_interview = Interview(
            id=interview_id,
            candidate_id=candidate_id,
            title="Full Stack Developer Interview",
            role="Fullstack Developer",
            status="completed",
        )
        mock_upd.return_value = completed_interview

        comp_res = await InterviewService.complete_interview(mock_db, interview_id, candidate_id)
        assert comp_res.status == "completed"


@pytest.mark.asyncio
async def test_list_interviews_expires_stale_session():
    candidate_id = uuid.uuid4()
    stale_interview = Interview(
        id=uuid.uuid4(),
        candidate_id=candidate_id,
        title="Stale interview",
        role="Backend Developer",
        status="in_progress",
        updated_at=datetime.utcnow() - timedelta(hours=2),
    )

    async def apply_update(*, interview, data, **_kwargs):
        for key, value in data.items():
            setattr(interview, key, value)
        return interview

    with patch(
        "app.services.interview_service.InterviewRepository.list_by_candidate",
        new_callable=AsyncMock,
        return_value=[stale_interview],
    ), patch(
        "app.services.interview_service.InterviewRepository.update",
        new_callable=AsyncMock,
        side_effect=apply_update,
    ) as mock_update:
        interviews = await InterviewService.list_interviews(
            AsyncMock(),
            candidate_id,
        )

    assert interviews[0].status == "expired"
    mock_update.assert_awaited_once()


@pytest.mark.asyncio
async def test_transcribe_audio_segment_uses_candidate_owned_active_question():
    candidate_id = uuid.uuid4()
    interview_id = uuid.uuid4()
    question_id = uuid.uuid4()
    interview = SimpleNamespace(status="in_progress")
    question = SimpleNamespace(status="asked")
    groq_client = AsyncMock()
    groq_client.transcribe_audio.return_value = "My answer."

    with patch.object(
        InterviewService,
        "get_interview",
        new_callable=AsyncMock,
        return_value=interview,
    ), patch(
        "app.services.interview_service.InterviewRepository.get_question_by_id",
        new_callable=AsyncMock,
        return_value=question,
    ), patch(
        "app.services.interview_service.get_groq_client",
        return_value=groq_client,
    ):
        transcript = await InterviewService.transcribe_audio_segment(
            db=AsyncMock(),
            interview_id=interview_id,
            question_id=question_id,
            candidate_id=candidate_id,
            filename="answer.webm",
            content=b"audio",
            content_type="audio/webm",
            language="en",
        )

    assert transcript == "My answer."
    groq_client.transcribe_audio.assert_awaited_once()
    groq_client.close.assert_awaited_once()
