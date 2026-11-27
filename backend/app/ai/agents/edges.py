from app.ai.agents.state import InterviewState


def route_after_question_plan(state: InterviewState) -> str:
    """
    Decide whether the interview can proceed to asking a question
    or should move toward finalization.
    """

    current_question = state.get("current_question")

    if current_question is not None:
        return "ask_question"

    return "finalize"


def route_after_evaluation(state: InterviewState) -> str:
    """
    Decide what happens after an answer is evaluated.

    A future evaluation result may contain:
    {
        "needs_follow_up": True
    }

    Follow-up is limited by follow_up_count so the interview
    does not remain in an endless follow-up loop.
    """

    evaluation = state.get("current_evaluation") or {}

    needs_follow_up = evaluation.get("needs_follow_up", False)
    follow_up_count = state.get("follow_up_count", 0)

    if needs_follow_up and follow_up_count < 1:
        return "follow_up"

    remaining_topics = state.get("remaining_topics", [])

    if remaining_topics:
        return "next_question"

    return "finalize"


def route_after_candidate_context(state: InterviewState) -> str:
    """
    Candidate context must exist before the workflow continues.
    """

    if state.get("candidate_profile") is not None:
        return "load_role_context"

    return "finalize"


def route_after_role_context(state: InterviewState) -> str:
    """
    Role context must exist before retrieval and question planning.
    """

    if state.get("interview_blueprint") is not None:
        return "retrieve_rag_context"

    return "finalize"


def route_after_research(state: InterviewState) -> str:
    """
    Continue to question planning after optional research.
    """

    return "plan_question"