from __future__ import annotations

from typing import Any, Literal, TypedDict
from typing_extensions import NotRequired


InterviewStatus = Literal[
    "created",
    "preparing",
    "in_progress",
    "paused",
    "completed",
    "cancelled",
]


class InterviewState(TypedDict):
    """
    Shared state for the SkillFit AI LangGraph interview workflow.

    The state stores raw interview data that multiple graph nodes may
    need. Prompt formatting and other derived representations should
    be created inside the relevant nodes.
    """

    # ----------------------------------------------------------
    # Interview identity
    # ----------------------------------------------------------

    candidate_id: str
    interview_id: str

    # ----------------------------------------------------------
    # Role context
    # ----------------------------------------------------------

    target_role: str | None
    seniority_target: str | None
    language: str

    # ----------------------------------------------------------
    # Candidate context
    # ----------------------------------------------------------

    candidate_profile: dict[str, Any] | None
    resume_evidence: list[dict[str, Any]]

    # ----------------------------------------------------------
    # Role requirements / interview blueprint
    # ----------------------------------------------------------

    role_requirements: list[dict[str, Any]]
    interview_blueprint: dict[str, Any] | None

    # ----------------------------------------------------------
    # Interview progress
    # ----------------------------------------------------------

    covered_topics: list[str]
    question_index: int

    current_question: dict[str, Any] | None
    current_answer: str | None

    previous_qa: list[dict[str, Any]]

    # ----------------------------------------------------------
    # RAG / research context
    # ----------------------------------------------------------

    retrieved_context: list[dict[str, Any]]

    research_snapshot: dict[str, Any] | None

    # ----------------------------------------------------------
    # Evaluation
    # ----------------------------------------------------------

    current_evaluation: dict[str, Any] | None

    # ----------------------------------------------------------
    # Adaptive interview control
    # ----------------------------------------------------------

    follow_up_count: int
    remaining_topics: list[str]

    # ----------------------------------------------------------
    # Interview lifecycle
    # ----------------------------------------------------------

    interview_status: InterviewStatus

    # ----------------------------------------------------------
    # Reconnection / persistence
    # ----------------------------------------------------------

    reconnect_token: str | None

    # ----------------------------------------------------------
    # Final result
    # ----------------------------------------------------------

    final_assessment: dict[str, Any] | None

    # ----------------------------------------------------------
    # Optional runtime metadata
    # ----------------------------------------------------------

    metadata: NotRequired[dict[str, Any]]