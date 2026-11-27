
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_candidate
from app.models.candidate import Candidate
from app.models.interview import Interview
from app.models.result_delivery import CandidateReport
from app.services.result_delivery_service import report_response


# --------------------------------------------------
# Router
# --------------------------------------------------

router = APIRouter(
    prefix="/candidates",
    tags=["Candidates"],
)


# --------------------------------------------------
# Response schema
# Used by GET and PATCH endpoints
# --------------------------------------------------

class CandidateProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str
    phone_number: str | None = None
    district: str | None = None
    preferred_language: str | None = None
    skill_category: str | None = None
    is_active: bool
    is_verified: bool
    auth_provider: str
    created_at: datetime


# --------------------------------------------------
# Request schema
# Used when updating the profile
# --------------------------------------------------

class CandidateProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )
    phone_number: str | None = Field(
        default=None,
        max_length=30,
    )
    district: str | None = Field(
        default=None,
        max_length=100,
    )
    preferred_language: str | None = Field(
        default=None,
        max_length=50,
    )
    skill_category: str | None = Field(
        default=None,
        max_length=100,
    )


# --------------------------------------------------
# GET: Retrieve the logged-in candidate's profile
# GET /api/v1/candidates/me
# --------------------------------------------------

@router.get(
    "/me",
    response_model=CandidateProfileResponse,
)
async def get_my_profile(
    candidate: Candidate = Depends(get_current_candidate),
):
    return candidate


# --------------------------------------------------
# PATCH: Update the logged-in candidate's profile
# PATCH /api/v1/candidates/me
# --------------------------------------------------

@router.patch(
    "/me",
    response_model=CandidateProfileResponse,
)
async def update_my_profile(
    updates: CandidateProfileUpdate,
    candidate: Candidate = Depends(get_current_candidate),
    db: AsyncSession = Depends(get_db),
):
    changes = updates.model_dump(exclude_unset=True)

    if not changes:
        raise HTTPException(
            status_code=400,
            detail="No profile changes were provided.",
        )

    # Validate the full name if the client submitted it.
    if "full_name" in changes:
        name = changes["full_name"]

        if name is None or not name.strip():
            raise HTTPException(
                status_code=422,
                detail="Full name cannot be empty.",
            )

        changes["full_name"] = name.strip()

    # Update only fields explicitly submitted by the client.
    for field, value in changes.items():
        setattr(candidate, field, value)

    try:
        await db.commit()
        await db.refresh(candidate)

    except Exception as exc:
        await db.rollback()

        # Keep database/internal error details out of the API response.
        raise HTTPException(
            status_code=500,
            detail="Unable to save profile changes.",
        ) from exc

    return candidate


@router.get("/results")
async def list_my_released_results(
    candidate: Candidate = Depends(get_current_candidate),
    db: AsyncSession = Depends(get_db),
):
    """Only return report summaries belonging to the authenticated candidate."""
    result = await db.execute(
        select(CandidateReport, Interview)
        .join(Interview, Interview.id == CandidateReport.interview_id)
        .where(CandidateReport.candidate_id == candidate.id)
        .order_by(CandidateReport.released_at.desc())
    )
    return [
        {
            "interview_id": str(report.interview_id), "role": interview.role,
            "interview_date": report.snapshot.get("interview_date"),
            "interview_status": report.snapshot.get("interview_status"),
            "result_available": True,
            "overall_score": report.snapshot.get("overall_score"), "released_at": report.released_at,
        }
        for report, interview in result.all()
    ]


@router.get("/results/{interview_id}")
async def get_my_released_result(
    interview_id: UUID,
    candidate: Candidate = Depends(get_current_candidate),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(CandidateReport).where(
            CandidateReport.interview_id == interview_id,
            CandidateReport.candidate_id == candidate.id,
        )
    )
    report = result.scalar_one_or_none()
    if report is None:
        # Do not reveal whether another candidate owns the report.
        raise HTTPException(status_code=404, detail="Result report not found.")
    return report_response(report)
