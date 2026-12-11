from __future__ import annotations

from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_candidate
from app.core.database import get_db
from app.models.candidate import Candidate
from app.schemas.interview import (
    AnswerResponse,
    AnswerSubmit,
    InterviewCreate,
    InterviewDetailResponse,
    InterviewResponse,
    QuestionCreate,
    QuestionResponse,
    SessionReconnectRequest,
    SessionReconnectResponse,
    SessionStartResponse,
)
from app.services.interview_service import (
    INTERVIEW_DURATION_SECONDS,
    InterviewService,
)


router = APIRouter(
    prefix="/interviews",
    tags=["Interviews"],
)

MAX_AUDIO_SEGMENT_BYTES = 5 * 1024 * 1024
SUPPORTED_AUDIO_TYPES = {
    "audio/webm",
    "audio/ogg",
    "audio/wav",
    "audio/x-wav",
    "audio/mp4",
    "audio/mpeg",
}
SUPPORTED_TRANSCRIPTION_LANGUAGES = {"en", "kn", "hi"}


@router.post(
    "",
    response_model=InterviewResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_interview(
    payload: InterviewCreate,
    db: AsyncSession = Depends(get_db),
    candidate: Candidate = Depends(get_current_candidate),
):
    """Create a new interview session."""
    return await InterviewService.create_interview(
        db=db,
        candidate_id=candidate.id,
        payload=payload,
    )


@router.get(
    "",
    response_model=list[InterviewResponse],
)
async def list_interviews(
    db: AsyncSession = Depends(get_db),
    candidate: Candidate = Depends(get_current_candidate),
):
    """List all interviews belonging to the authenticated candidate."""
    return await InterviewService.list_interviews(
        db=db,
        candidate_id=candidate.id,
    )


@router.post(
    "/reconnect",
    response_model=SessionReconnectResponse,
)
async def reconnect_session(
    payload: SessionReconnectRequest,
    db: AsyncSession = Depends(get_db),
):
    """Reconnect to an in-progress interview session using reconnect token."""
    return await InterviewService.reconnect_session(
        db=db,
        reconnect_token=payload.reconnect_token,
    )


@router.get(
    "/{interview_id}",
    response_model=InterviewDetailResponse,
)
async def get_interview(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    candidate: Candidate = Depends(get_current_candidate),
):
    """Retrieve an interview with its questions and responses."""
    return await InterviewService.get_interview_detail(
        db=db,
        interview_id=interview_id,
        candidate_id=candidate.id,
    )


@router.post(
    "/{interview_id}/start",
    response_model=SessionStartResponse,
)
async def start_interview(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    candidate: Candidate = Depends(get_current_candidate),
):
    """Start an interview session, returning the active question and reconnect token."""
    interview, current_question = await InterviewService.start_interview(
        db=db,
        interview_id=interview_id,
        candidate_id=candidate.id,
    )
    return {
        "interview_id": interview.id,
        "role": interview.role,
        "status": interview.status,
        "reconnect_token": interview.reconnect_token,
        "started_at": interview.started_at,
        "total_questions": interview.total_questions,
        "current_question_index": interview.current_question_index,
        "current_question": current_question,
        "candidate_level": (interview.configuration or {}).get("candidate_level"),
        "elapsed_seconds": InterviewService.get_elapsed_seconds(interview),
        "duration_seconds": INTERVIEW_DURATION_SECONDS,
    }


@router.get(
    "/{interview_id}/questions",
    response_model=list[QuestionResponse],
)
async def list_questions(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    candidate: Candidate = Depends(get_current_candidate),
):
    """List all questions asked in this interview."""
    return await InterviewService.list_questions(
        db=db,
        interview_id=interview_id,
        candidate_id=candidate.id,
    )


@router.post(
    "/{interview_id}/questions",
    response_model=QuestionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_question(
    interview_id: UUID,
    payload: QuestionCreate,
    db: AsyncSession = Depends(get_db),
    candidate: Candidate = Depends(get_current_candidate),
):
    """Record an interview question."""
    return await InterviewService.add_question(
        db=db,
        interview_id=interview_id,
        candidate_id=candidate.id,
        payload=payload,
    )


@router.post(
    "/{interview_id}/questions/{question_id}/transcribe",
    status_code=status.HTTP_200_OK,
)
async def transcribe_answer_segment(
    interview_id: UUID,
    question_id: UUID,
    file: UploadFile = File(...),
    language: str = Form("en"),
    db: AsyncSession = Depends(get_db),
    candidate: Candidate = Depends(get_current_candidate),
):
    """Transcribe one short answer segment without retaining its audio."""
    content_type = (file.content_type or "").split(";", 1)[0].strip().lower()
    if content_type not in SUPPORTED_AUDIO_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Use a supported audio recording format.",
        )

    if language not in SUPPORTED_TRANSCRIPTION_LANGUAGES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Choose English, Kannada, or Hindi for transcription.",
        )

    audio_bytes = await file.read(MAX_AUDIO_SEGMENT_BYTES + 1)
    if not audio_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The audio segment is empty.",
        )
    if len(audio_bytes) > MAX_AUDIO_SEGMENT_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Audio segments cannot exceed 5 MB.",
        )

    text = await InterviewService.transcribe_audio_segment(
        db=db,
        interview_id=interview_id,
        question_id=question_id,
        candidate_id=candidate.id,
        filename=Path(file.filename or "answer.webm").name,
        content=audio_bytes,
        content_type=content_type,
        language=language,
    )
    return {"text": text}


@router.post(
    "/{interview_id}/questions/{question_id}/answer",
    response_model=AnswerResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_answer(
    interview_id: UUID,
    question_id: UUID,
    payload: AnswerSubmit,
    db: AsyncSession = Depends(get_db),
    candidate: Candidate = Depends(get_current_candidate),
):
    """Submit a candidate response to a question."""
    return await InterviewService.submit_answer(
        db=db,
        interview_id=interview_id,
        question_id=question_id,
        candidate_id=candidate.id,
        payload=payload,
    )


@router.get(
    "/{interview_id}/responses",
    response_model=list[AnswerResponse],
)
async def list_responses(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    candidate: Candidate = Depends(get_current_candidate),
):
    """List responses submitted for this interview."""
    return await InterviewService.list_responses(
        db=db,
        interview_id=interview_id,
        candidate_id=candidate.id,
    )


@router.post(
    "/{interview_id}/complete",
    response_model=InterviewResponse,
)
async def complete_interview(
    interview_id: UUID,
    db: AsyncSession = Depends(get_db),
    candidate: Candidate = Depends(get_current_candidate),
):
    """Mark an interview session as completed."""
    return await InterviewService.complete_interview(
        db=db,
        interview_id=interview_id,
        candidate_id=candidate.id,
    )