
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_candidate
from app.core.database import get_db
from app.models.candidate import Candidate
from app.models.resume import Resume
from app.services.resume_service import (
    ALLOWED_EXTENSIONS,
    MAX_RESUME_SIZE,
    extract_resume_text,
)


router = APIRouter(
    prefix="/resumes",
    tags=["Resumes"],
)


# ==================================================
# PRIVATE RESUME STORAGE
# ==================================================

UPLOAD_ROOT = (
    Path(__file__).resolve().parents[4]
    / "uploads"
    / "resumes"
)


# ==================================================
# RESPONSE SCHEMAS
# ==================================================

class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    file_name: str
    content_type: str
    file_size: int
    status: str
    extracted_text: str
    created_at: datetime


class ResumePreviewResponse(BaseModel):
    id: uuid.UUID
    file_name: str
    content_type: str
    extracted_text: str


# ==================================================
# UPLOAD RESUME
# ==================================================

@router.post(
    "/upload",
    response_model=ResumeResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_resume(
    file: UploadFile = File(...),
    candidate: Candidate = Depends(get_current_candidate),
    db: AsyncSession = Depends(get_db),
):
    """Upload a resume and save it to the candidate's profile."""

    original_name = Path(file.filename or "").name
    extension = Path(original_name).suffix.lower()

    if not original_name or extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Upload a PDF, DOCX, or TXT resume.",
        )

    try:
        # Read no more than 5 MB plus one byte.
        file_bytes = await file.read(MAX_RESUME_SIZE + 1)

        if len(file_bytes) > MAX_RESUME_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Resume size cannot exceed 5 MB.",
            )

        # Extract resume text.
        extracted_text = extract_resume_text(
            original_name,
            file_bytes,
        )

        content_types = {
            ".pdf": "application/pdf",
            ".docx": (
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            ),
            ".txt": "text/plain",
        }

        resume_id = uuid.uuid4()

        candidate_directory = UPLOAD_ROOT / str(candidate.id)

        candidate_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        # Generate a unique storage filename.
        storage_path = (
            candidate_directory / f"{resume_id}{extension}"
        )

        relative_storage_path = storage_path.relative_to(
            UPLOAD_ROOT.parent
        )

        record = Resume(
            id=resume_id,
            candidate_id=candidate.id,
            file_name=original_name,
            storage_path=str(relative_storage_path),
            content_type=content_types[extension],
            file_size=len(file_bytes),
            extracted_text=extracted_text,
            status="processed",
        )

        # Save the original file.
        storage_path.write_bytes(file_bytes)

        try:
            db.add(record)
            await db.commit()
            await db.refresh(record)

        except Exception as exc:
            await db.rollback()

            storage_path.unlink(missing_ok=True)

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to save the uploaded resume.",
            ) from exc

        return record

    finally:
        await file.close()


# ==================================================
# LIST CANDIDATE RESUMES
# ==================================================

@router.get(
    "/me",
    response_model=list[ResumeResponse],
)
async def list_my_resumes(
    candidate: Candidate = Depends(get_current_candidate),
    db: AsyncSession = Depends(get_db),
):
    """Return all resumes belonging to the authenticated candidate."""

    result = await db.execute(
        select(Resume)
        .where(Resume.candidate_id == candidate.id)
        .order_by(Resume.created_at.desc())
    )

    return list(result.scalars().all())


# ==================================================
# GET RESUME PREVIEW TEXT
# ==================================================

@router.get(
    "/{resume_id}/preview",
    response_model=ResumePreviewResponse,
)
async def preview_resume(
    resume_id: uuid.UUID,
    candidate: Candidate = Depends(get_current_candidate),
    db: AsyncSession = Depends(get_db),
):
    """Return extracted resume text for its owner."""

    result = await db.execute(
        select(Resume).where(
            Resume.id == resume_id,
            Resume.candidate_id == candidate.id,
        )
    )

    resume = result.scalar_one_or_none()

    if resume is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

    return ResumePreviewResponse(
        id=resume.id,
        file_name=resume.file_name,
        content_type=resume.content_type,
        extracted_text=resume.extracted_text or "",
    )


# ==================================================
# GET ORIGINAL RESUME FILE
# ==================================================

@router.get("/{resume_id}/file")
async def get_resume_file(
    resume_id: uuid.UUID,
    candidate: Candidate = Depends(get_current_candidate),
    db: AsyncSession = Depends(get_db),
):
    """Return the original uploaded resume file for its owner."""

    result = await db.execute(
        select(Resume).where(
            Resume.id == resume_id,
            Resume.candidate_id == candidate.id,
        )
    )

    resume = result.scalar_one_or_none()

    if resume is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

    # Resolve the storage root.
    storage_root = UPLOAD_ROOT.parent.resolve()

    # Resolve the actual file path.
    file_path = (
        storage_root / resume.storage_path
    ).resolve()

    # Prevent directory traversal outside resume storage.
    try:
        file_path.relative_to(storage_root)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume file not found.",
        ) from exc

    if not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume file is missing from storage.",
        )

    # Safely encode the original filename.
    safe_filename = Path(resume.file_name).name
    encoded_filename = quote(safe_filename, safe="")

    headers = {
        "Content-Disposition": (
            f"inline; filename*=UTF-8''{encoded_filename}"
        ),
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
    }

    return Response(
        content=file_path.read_bytes(),
        media_type=resume.content_type,
        headers=headers,
    )
