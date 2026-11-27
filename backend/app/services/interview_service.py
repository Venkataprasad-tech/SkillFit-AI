from __future__ import annotations

import logging
import secrets
from datetime import datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.chains.question_generation_chain import (
    QuestionGenerationError,
    generate_interview_question,
)
from app.ai.llm.groq_client import get_groq_client
from app.models.candidate import Candidate
from app.models.interview import Interview, InterviewQuestion, InterviewResponse
from app.repositories.interview_repository import InterviewRepository
from app.repositories.resume_repository import ResumeRepository
from app.schemas.interview import (
    AnswerSubmit,
    InterviewCreate,
    InterviewUpdate,
    QuestionCreate,
)


logger = logging.getLogger(__name__)
ACTIVE_SESSION_TIMEOUT = timedelta(minutes=60)
INTERVIEW_DURATION_SECONDS = 15 * 60
MINIMUM_COMPLETION_ANSWER_COUNT = 5


class InterviewService:

    @staticmethod
    async def create_interview(
        db: AsyncSession,
        candidate_id: UUID,
        payload: InterviewCreate,
    ) -> Interview:

        # Validate that the selected resume belongs to this candidate
        if payload.resume_id is not None:
            resume = await ResumeRepository.get_by_id(
                db=db,
                resume_id=payload.resume_id,
                candidate_id=candidate_id,
            )

            if resume is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Resume not found.",
                )

        # Convert request schema into dictionary
        data = payload.model_dump()

        # Create interview with selected resume
        return await InterviewRepository.create(
            db=db,
            candidate_id=candidate_id,
            data=data,
        )



    @staticmethod
    async def list_interviews(
        db: AsyncSession,
        candidate_id: UUID,
    ) -> list[Interview]:
        interviews = await InterviewRepository.list_by_candidate(
            db=db,
            candidate_id=candidate_id,
        )

        for interview in interviews:
            if (
                interview.status == "in_progress"
                and InterviewService._is_session_expired(interview)
            ):
                await InterviewRepository.update(
                    db=db,
                    interview=interview,
                    data={"status": "expired"},
                )

        return interviews

    @staticmethod
    def _is_session_expired(interview: Interview) -> bool:
        if interview.updated_at is None:
            return False

        updated_at = interview.updated_at.replace(tzinfo=None)
        return datetime.utcnow() - updated_at > ACTIVE_SESSION_TIMEOUT

    @staticmethod
    async def get_interview(
        db: AsyncSession,
        interview_id: UUID,
        candidate_id: UUID | None = None,
    ) -> Interview:
        interview = await InterviewRepository.get_by_id(
            db=db,
            interview_id=interview_id,
            candidate_id=candidate_id,
        )

        if interview is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Interview not found.",
            )

        return interview

    @staticmethod
    async def get_interview_detail(
        db: AsyncSession,
        interview_id: UUID,
        candidate_id: UUID | None = None,
    ) -> Interview:
        interview = await InterviewRepository.get_interview_with_relations(
            db=db,
            interview_id=interview_id,
            candidate_id=candidate_id,
        )

        if interview is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Interview not found.",
            )

        return interview

    @staticmethod
    async def start_interview(
        db: AsyncSession,
        interview_id: UUID,
        candidate_id: UUID,
    ) -> tuple[Interview, InterviewQuestion | None]:
        interview = await InterviewService.get_interview(
            db=db,
            interview_id=interview_id,
            candidate_id=candidate_id,
        )

        if interview.status == "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Interview is already completed.",
            )

        if (
            interview.status == "in_progress"
            and InterviewService._is_session_expired(interview)
        ):
            await InterviewRepository.update(
                db=db,
                interview=interview,
                data={"status": "expired"},
            )
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="This interview session expired after 60 minutes of inactivity. Start a new interview to continue.",
            )

        # Serialize starts for this candidate before checking active sessions.
        await InterviewRepository.lock_candidate(
            db=db,
            candidate_id=candidate_id,
        )

        active_interview = await InterviewRepository.get_active_by_candidate(
            db=db,
            candidate_id=candidate_id,
            exclude_interview_id=interview_id,
        )
        if active_interview is not None:
            if InterviewService._is_session_expired(active_interview):
                await InterviewRepository.update(
                    db=db,
                    interview=active_interview,
                    data={"status": "expired"},
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Another interview is already active. Resume it before starting a new one.",
                )

        # Generate or retain reconnect token
        reconnect_token = interview.reconnect_token or secrets.token_urlsafe(32)
        started_at = interview.started_at or datetime.utcnow()

        if interview.started_at is not None:
            elapsed_seconds = max(
                0,
                int((datetime.utcnow() - interview.started_at.replace(tzinfo=None)).total_seconds()),
            )
            if elapsed_seconds >= INTERVIEW_DURATION_SECONDS:
                interview.status = "completed"
                interview.completed_at = datetime.utcnow()
                interview.updated_at = datetime.utcnow()
                db.add(interview)
                await db.commit()
                await db.refresh(interview)
                return interview, None

        current_question = await InterviewRepository.get_current_question(
            db=db,
            interview_id=interview_id,
        )

        if (
            current_question is None
            and interview.current_question_index >= interview.total_questions
        ):
            interview.status = "completed"
            interview.completed_at = datetime.utcnow()
            interview.updated_at = datetime.utcnow()
            db.add(interview)
            await db.commit()
            await db.refresh(interview)
            return interview, None

        if current_question is None:
            candidate = await db.get(Candidate, candidate_id)
            if candidate is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Candidate profile not found.",
                )

            resume = None
            if interview.resume_id is not None:
                resume = await ResumeRepository.get_by_id(
                    db=db,
                    resume_id=interview.resume_id,
                    candidate_id=candidate_id,
                )

            skill_category = candidate.skill_category
            candidate_profile = {
                "skill_category": skill_category,
                "resume_text": resume.extracted_text if resume else "",
            }
            answered_questions = await InterviewRepository.list_questions(
                db=db,
                interview_id=interview_id,
            )
            submitted_responses = await InterviewRepository.list_responses(
                db=db,
                interview_id=interview_id,
            )
            response_by_question_id = {
                str(response.question_id): response
                for response in submitted_responses
            }
            covered_topics = [
                question.topic
                for question in answered_questions
                if question.status == "answered"
            ]
            previous_qa = [
                {
                    "question": question.question_text,
                    "answer": (
                        response_by_question_id[str(question.id)].response_text
                        if str(question.id) in response_by_question_id
                        else ""
                    ),
                    "topic": question.topic,
                }
                for question in answered_questions
                if str(question.id) in response_by_question_id
            ]

            try:
                generated = await generate_interview_question(
                    target_role=interview.role,
                    seniority=None,
                    language=(interview.configuration or {}).get(
                        "language",
                        candidate.preferred_language,
                    ),
                    candidate_profile=candidate_profile,
                    role_requirements=[{"skill": skill_category}],
                    interview_blueprint={
                        "topics": [skill_category],
                        "difficulty": "medium",
                    },
                    covered_topics=covered_topics,
                    previous_qa=previous_qa,
                    retrieved_context=[],
                    question_index=interview.current_question_index + 1,
                    remaining_topics=[skill_category],
                )
            except QuestionGenerationError as exc:
                await db.rollback()
                logger.exception(
                    "Unable to generate opening question for interview %s",
                    interview_id,
                )
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="The AI interviewer could not prepare an opening question. Please try again.",
                ) from exc

            question_index = interview.current_question_index + 1
            generated_payload = generated.model_dump(mode="json")
            current_question = InterviewQuestion(
                interview_id=interview_id,
                question_index=question_index,
                question_id=generated.question_id,
                question_text=generated.question,
                question_type=generated.question_type,
                topic=generated.topic,
                subtopic=generated.subtopic,
                difficulty=generated.difficulty,
                expected_concepts=generated_payload["expected_concepts"],
                candidate_evidence=generated_payload["candidate_evidence"],
                follow_up_to=generated.follow_up_to,
                follow_up_reason=generated.follow_up_reason,
                rag_context_used=generated.rag_context_used,
                citation_ids=generated.citation_ids,
                status="asked",
                asked_at=started_at,
            )
            interview.current_question_index = question_index
            db.add(current_question)
            db.add(interview)

        interview.status = "in_progress"
        interview.reconnect_token = reconnect_token
        interview.started_at = started_at
        interview.updated_at = datetime.utcnow()
        db.add(interview)
        await db.commit()
        await db.refresh(interview)
        if current_question is not None:
            await db.refresh(current_question)

        return interview, current_question

    @staticmethod
    async def add_question(
        db: AsyncSession,
        interview_id: UUID,
        candidate_id: UUID,
        payload: QuestionCreate,
    ) -> InterviewQuestion:
        interview = await InterviewService.get_interview(
            db=db,
            interview_id=interview_id,
            candidate_id=candidate_id,
        )

        if interview.status == "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot add questions to a completed interview.",
            )

        # Determine next question index if not provided
        next_index = (
            payload.question_index
            if payload.question_index is not None
            else interview.current_question_index + 1
        )

        q_data = payload.model_dump()
        q_data["question_index"] = next_index
        q_data["status"] = "asked"
        q_data["asked_at"] = datetime.utcnow()

        question = await InterviewRepository.create_question(
            db=db,
            interview_id=interview_id,
            question_data=q_data,
        )

        # Update interview current question index
        await InterviewRepository.update(
            db=db,
            interview=interview,
            data={"current_question_index": next_index},
        )

        return question

    @staticmethod
    async def list_questions(
        db: AsyncSession,
        interview_id: UUID,
        candidate_id: UUID,
    ) -> list[InterviewQuestion]:
        # Validate interview belongs to candidate
        await InterviewService.get_interview(
            db=db,
            interview_id=interview_id,
            candidate_id=candidate_id,
        )
        return await InterviewRepository.list_questions(
            db=db,
            interview_id=interview_id,
        )

    @staticmethod
    async def submit_answer(
        db: AsyncSession,
        interview_id: UUID,
        question_id: UUID,
        candidate_id: UUID,
        payload: AnswerSubmit,
    ) -> InterviewResponse:
        interview = await InterviewService.get_interview(
            db=db,
            interview_id=interview_id,
            candidate_id=candidate_id,
        )

        if interview.status == "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Interview is already completed.",
            )

        question = await InterviewRepository.get_question_by_id(
            db=db,
            question_id=question_id,
            interview_id=interview_id,
        )
        if question is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Question not found for this interview.",
            )

        if question.status == "answered":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An answer has already been submitted for this question.",
            )

        # Mark question as answered
        await InterviewRepository.update_question_status(
            db=db,
            question=question,
            status="answered",
        )

        response = await InterviewRepository.create_response(
            db=db,
            interview_id=interview_id,
            question_id=question_id,
            candidate_id=candidate_id,
            response_data=payload.model_dump(),
        )

        interview.updated_at = datetime.utcnow()
        db.add(interview)
        await db.commit()
        await db.refresh(interview)

        return response

    @staticmethod
    async def transcribe_audio_segment(
        db: AsyncSession,
        interview_id: UUID,
        question_id: UUID,
        candidate_id: UUID,
        filename: str,
        content: bytes,
        content_type: str,
        language: str,
    ) -> str:
        interview = await InterviewService.get_interview(
            db=db,
            interview_id=interview_id,
            candidate_id=candidate_id,
        )

        if interview.status != "in_progress":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This interview is not active.",
            )

        question = await InterviewRepository.get_question_by_id(
            db=db,
            question_id=question_id,
            interview_id=interview_id,
        )
        if question is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Question not found for this interview.",
            )
        if question.status == "answered":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This question has already been answered.",
            )

        client = get_groq_client()
        try:
            return await client.transcribe_audio(
                filename=filename,
                content=content,
                content_type=content_type,
                language=language,
            )
        except Exception as exc:
            logger.exception(
                "Whisper transcription failed for interview %s",
                interview_id,
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Whisper transcription is temporarily unavailable. Please retry this recording segment.",
            ) from exc
        finally:
            await client.close()

    @staticmethod
    async def list_responses(
        db: AsyncSession,
        interview_id: UUID,
        candidate_id: UUID,
    ) -> list[InterviewResponse]:
        await InterviewService.get_interview(
            db=db,
            interview_id=interview_id,
            candidate_id=candidate_id,
        )
        return await InterviewRepository.list_responses(
            db=db,
            interview_id=interview_id,
        )

    @staticmethod
    async def complete_interview(
        db: AsyncSession,
        interview_id: UUID,
        candidate_id: UUID,
    ) -> Interview:
        interview = await InterviewService.get_interview(
            db=db,
            interview_id=interview_id,
            candidate_id=candidate_id,
        )

        submitted_responses = await InterviewRepository.list_responses(
            db=db,
            interview_id=interview_id,
        )
        elapsed_seconds = 0
        if interview.started_at is not None:
            elapsed_seconds = max(
                0,
                int((datetime.utcnow() - interview.started_at.replace(tzinfo=None)).total_seconds()),
            )

        if (
            len(submitted_responses) < MINIMUM_COMPLETION_ANSWER_COUNT
            and elapsed_seconds < INTERVIEW_DURATION_SECONDS
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Complete at least 5 questions or wait until the 15-minute interview limit.",
            )

        return await InterviewRepository.update(
            db=db,
            interview=interview,
            data={
                "status": "completed",
                "completed_at": datetime.utcnow(),
            },
        )

    @staticmethod
    async def reconnect_session(
        db: AsyncSession,
        reconnect_token: str,
    ) -> dict:
        interview = await InterviewRepository.get_by_reconnect_token(
            db=db,
            token=reconnect_token,
        )

        if interview is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invalid or expired session reconnect token.",
            )

        current_question = await InterviewRepository.get_current_question(
            db=db,
            interview_id=interview.id,
        )

        return {
            "interview": interview,
            "current_question": current_question,
            "questions": interview.questions,
            "responses": interview.responses,
        }
