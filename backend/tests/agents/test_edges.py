from app.ai.agents.edges import (
    route_after_candidate_context,
    route_after_evaluation,
    route_after_question_plan,
    route_after_research,
    route_after_role_context,
)
from app.ai.agents.state import InterviewState


def build_test_state() -> InterviewState:
    return {
        "candidate_id": "candidate-001",
        "interview_id": "interview-001",
        "target_role": "Backend Developer",
        "seniority_target": "junior",
        "language": "en",
        "candidate_profile": {
            "inferred_roles": [
                "Backend Developer",
            ]
        },
        "resume_evidence": [],
        "role_requirements": [],
        "interview_blueprint": {
            "topics": [
                "Python",
                "FastAPI",
            ],
            "difficulty": "medium",
        },
        "covered_topics": [],
        "question_index": 0,
        "current_question": None,
        "current_answer": None,
        "previous_qa": [],
        "retrieved_context": [],
        "research_snapshot": None,
        "current_evaluation": None,
        "follow_up_count": 0,
        "remaining_topics": [
            "Python",
            "FastAPI",
        ],
        "interview_status": "created",
        "reconnect_token": None,
        "final_assessment": None,
        "metadata": {},
    }


def test_interview_edges():
    state = build_test_state()

    assert route_after_candidate_context(state) == "load_role_context"

    assert route_after_role_context(state) == "retrieve_rag_context"

    assert route_after_research(state) == "plan_question"

    state["current_question"] = {
        "question_id": "question-1",
        "topic": "Python",
    }

    assert route_after_question_plan(state) == "ask_question"

    state["current_evaluation"] = {
        "question_id": "question-1",
        "needs_follow_up": True,
    }

    assert route_after_evaluation(state) == "follow_up"

    state["follow_up_count"] = 1

    assert route_after_evaluation(state) == "next_question"

    state["remaining_topics"] = []

    assert route_after_evaluation(state) == "finalize"