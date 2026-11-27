from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.candidate import Candidate
from app.models.interview import Interview, InterviewQuestion, InterviewResponse


class InterviewRepository:

    # ==========================================================
    # INTERVIEW CRUD
    # ==========================================================

    @staticmethod
    async def lock_candidate(
        db: AsyncSession,
        candidate_id: UUID,
    ) -> None:
        await db.execute(
            select(Candidate.id)
            .where(Candidate.id == candidate_id)
            .with_for_update()
        )

    @staticmethod
    async def create(
        db: AsyncSession,
        candidate_id: UUID,
        data: dict,
    ) -> Interview:
        interview = Interview(
            candidate_id=candidate_id,
            **data,
        )

        db.add(interview)
        await db.commit()
        await db.refresh(interview)

        return interview

    @staticmethod
    async def list_by_candidate(
        db: AsyncSession,
        candidate_id: UUID,
    ) -> list[Interview]:
        result = await db.execute(
            select(Interview)
            .where(Interview.candidate_id == candidate_id)
            .order_by(Interview.created_at.desc())
        )

        return list(result.scalars().all())

    @staticmethod
    async def get_active_by_candidate(
        db: AsyncSession,
        candidate_id: UUID,
        exclude_interview_id: UUID | None = None,
    ) -> Interview | None:
        query = (
            select(Interview)
            .where(
                Interview.candidate_id == candidate_id,
                Interview.status == "in_progress",
            )
            .limit(1)
        )

        if exclude_interview_id is not None:
            query = query.where(Interview.id != exclude_interview_id)

        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_id(
        db: AsyncSession,
        interview_id: UUID,
        candidate_id: UUID | None = None,
    ) -> Interview | None:
        query = select(Interview).where(Interview.id == interview_id)
        if candidate_id is not None:
            query = query.where(Interview.candidate_id == candidate_id)

        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_reconnect_token(
        db: AsyncSession,
        token: str,
    ) -> Interview | None:
        result = await db.execute(
            select(Interview)
            .options(
                selectinload(Interview.questions),
                selectinload(Interview.responses),
            )
            .where(Interview.reconnect_token == token)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def update(
        db: AsyncSession,
        interview: Interview,
        data: dict,
    ) -> Interview:
        for key, value in data.items():
            if hasattr(interview, key):
                setattr(interview, key, value)

        interview.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(interview)
        return interview

    @staticmethod
    async def get_interview_with_relations(
        db: AsyncSession,
        interview_id: UUID,
        candidate_id: UUID | None = None,
    ) -> Interview | None:
        query = (
            select(Interview)
            .options(
                selectinload(Interview.questions),
                selectinload(Interview.responses),
            )
            .where(Interview.id == interview_id)
        )
        if candidate_id is not None:
            query = query.where(Interview.candidate_id == candidate_id)

        result = await db.execute(query)
        return result.scalar_one_or_none()

    # ==========================================================
    # QUESTION CRUD
    # ==========================================================

    @staticmethod
    async def create_question(
        db: AsyncSession,
        interview_id: UUID,
        question_data: dict,
    ) -> InterviewQuestion:
        question = InterviewQuestion(
            interview_id=interview_id,
            **question_data,
        )

        db.add(question)
        await db.commit()
        await db.refresh(question)
        return question

    @staticmethod
    async def get_question_by_id(
        db: AsyncSession,
        question_id: UUID,
        interview_id: UUID | None = None,
    ) -> InterviewQuestion | None:
        query = select(InterviewQuestion).where(InterviewQuestion.id == question_id)
        if interview_id is not None:
            query = query.where(InterviewQuestion.interview_id == interview_id)

        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def list_questions(
        db: AsyncSession,
        interview_id: UUID,
    ) -> list[InterviewQuestion]:
        result = await db.execute(
            select(InterviewQuestion)
            .where(InterviewQuestion.interview_id == interview_id)
            .order_by(InterviewQuestion.question_index.asc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_current_question(
        db: AsyncSession,
        interview_id: UUID,
    ) -> InterviewQuestion | None:
        result = await db.execute(
            select(InterviewQuestion)
            .where(
                InterviewQuestion.interview_id == interview_id,
                InterviewQuestion.status.in_(["asked", "planned"]),
            )
            .order_by(InterviewQuestion.question_index.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def update_question_status(
        db: AsyncSession,
        question: InterviewQuestion,
        status: str,
    ) -> InterviewQuestion:
        question.status = status
        question.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(question)
        return question

    # ==========================================================
    # RESPONSE CRUD
    # ==========================================================

    @staticmethod
    async def create_response(
        db: AsyncSession,
        interview_id: UUID,
        question_id: UUID,
        candidate_id: UUID,
        response_data: dict,
    ) -> InterviewResponse:
        response = InterviewResponse(
            interview_id=interview_id,
            question_id=question_id,
            candidate_id=candidate_id,
            **response_data,
        )

        db.add(response)
        await db.commit()
        await db.refresh(response)
        return response

    @staticmethod
    async def list_responses(
        db: AsyncSession,
        interview_id: UUID,
    ) -> list[InterviewResponse]:
        result = await db.execute(
            select(InterviewResponse)
            .where(InterviewResponse.interview_id == interview_id)
            .order_by(InterviewResponse.created_at.asc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_response_by_question(
        db: AsyncSession,
        question_id: UUID,
    ) -> InterviewResponse | None:
        result = await db.execute(
            select(InterviewResponse)
            .where(InterviewResponse.question_id == question_id)
            .order_by(InterviewResponse.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def update_response_evaluation(
        db: AsyncSession,
        response_id: UUID,
        evaluation: dict,
        score: float | None = None,
        status: str = "evaluated",
    ) -> InterviewResponse | None:
        result = await db.execute(
            select(InterviewResponse).where(InterviewResponse.id == response_id)
        )
        resp = result.scalar_one_or_none()
        if resp is None:
            return None

        resp.evaluation = evaluation
        if score is not None:
            resp.score = score
        resp.status = status
        resp.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(resp)
        return resp
