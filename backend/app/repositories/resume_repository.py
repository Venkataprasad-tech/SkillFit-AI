
from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.resume import Resume


class ResumeRepository:

    @staticmethod
    async def get_by_id(
        db: AsyncSession,
        resume_id: UUID,
        candidate_id: UUID | None = None,
    ) -> Resume | None:

        query = select(Resume).where(
            Resume.id == resume_id
        )

        if candidate_id is not None:
            query = query.where(
                Resume.candidate_id == candidate_id
            )

        result = await db.execute(query)

        return result.scalar_one_or_none()

    @staticmethod
    async def list_by_candidate(
        db: AsyncSession,
        candidate_id: UUID,
    ) -> list[Resume]:

        result = await db.execute(
            select(Resume)
            .where(Resume.candidate_id == candidate_id)
            .order_by(Resume.created_at.desc())
        )

        return list(result.scalars().all())
