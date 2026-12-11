from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ==========================================================
# INTERVIEW SCHEMAS
# ==========================================================

class InterviewCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    role: str = Field(min_length=2, max_length=150)
    resume_id: UUID | None = None
    total_questions: int = Field(default=5, ge=1, le=50)
    configuration: dict[str, Any] = Field(default_factory=dict)


class InterviewUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    role: str | None = Field(default=None, min_length=2, max_length=150)
    status: str | None = Field(default=None, max_length=30)
    total_questions: int | None = Field(default=None, ge=1, le=50)
    current_question_index: int | None = Field(default=None, ge=0)
    configuration: dict[str, Any] | None = None


# ==========================================================
# QUESTION SCHEMAS
# ==========================================================

class QuestionCreate(BaseModel):
    question_text: str = Field(min_length=3)
    question_type: str = Field(default="technical", max_length=50)
    topic: str = Field(min_length=1, max_length=150)
    subtopic: str | None = Field(default=None, max_length=150)
    difficulty: str = Field(default="medium", max_length=30)
    expected_concepts: list[Any] = Field(default_factory=list)
    candidate_evidence: list[Any] = Field(default_factory=list)
    follow_up_to: str | None = Field(default=None, max_length=100)
    follow_up_reason: str | None = None
    rag_context_used: bool = False
    citation_ids: list[str] = Field(default_factory=list)
    question_index: int | None = None
    question_id: str | None = None


class QuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    interview_id: UUID
    question_index: int
    question_id: str | None = None
    question_text: str
    question_type: str
    topic: str
    subtopic: str | None = None
    difficulty: str
    expected_concepts: list[Any] = Field(default_factory=list)
    rag_context_used: bool = False
    citation_ids: list[str] = Field(default_factory=list)
    status: str
    asked_at: datetime | None = None
    created_at: datetime


# ==========================================================
# RESPONSE SCHEMAS
# ==========================================================

class AnswerSubmit(BaseModel):
    response_text: str = Field(min_length=1)
    audio_url: str | None = None
    duration_seconds: float | None = None


class AnswerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    interview_id: UUID
    question_id: UUID
    candidate_id: UUID
    response_text: str
    audio_url: str | None = None
    duration_seconds: float | None = None
    score: float | None = None
    status: str
    created_at: datetime


# ==========================================================
# COMPOSITE & SESSION SCHEMAS
# ==========================================================

class InterviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    candidate_id: UUID
    resume_id: UUID | None = None
    title: str
    role: str
    status: str
    total_questions: int
    current_question_index: int
    reconnect_token: str | None = None
    configuration: dict[str, Any] = Field(default_factory=dict)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


    

class InterviewDetailResponse(InterviewResponse):
    questions: list[QuestionResponse] = Field(default_factory=list)
    responses: list[AnswerResponse] = Field(default_factory=list)


class SessionStartResponse(BaseModel):
    interview_id: UUID
    role: str
    status: str
    reconnect_token: str
    started_at: datetime
    total_questions: int
    current_question_index: int
    current_question: QuestionResponse | None = None
    candidate_level: dict[str, Any] | None = None
    elapsed_seconds: int = 0
    duration_seconds: int = 600


class SessionReconnectRequest(BaseModel):
    reconnect_token: str = Field(min_length=10)


class SessionReconnectResponse(BaseModel):
    interview: InterviewResponse
    current_question: QuestionResponse | None = None
    questions: list[QuestionResponse] = Field(default_factory=list)
    responses: list[AnswerResponse] = Field(default_factory=list)