from typing import get_type_hints

from app.ai.agents.state import InterviewState


def test_interview_state_structure():
    initial_state: InterviewState = {
        "candidate_id": "candidate-001",
        "interview_id": "interview-001",
        "target_role": "Backend Developer",
        "seniority_target": "junior",
        "language": "en",
        "candidate_profile": {
            "inferred_roles": [
                "Backend Developer",
                "Python Developer",
            ]
        },
        "resume_evidence": [
            {
                "source": "candidate_profile",
                "evidence": [
                    "FastAPI backend project",
                    "REST API development",
                ],
            }
        ],
        "role_requirements": [
            {
                "skill": "Python",
                "importance": "high",
            },
            {
                "skill": "FastAPI",
                "importance": "high",
            },
        ],
        "interview_blueprint": {
            "topics": [
                "Python",
                "FastAPI",
                "REST API Design",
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
            "REST API Design",
        ],
        "interview_status": "created",
        "reconnect_token": None,
        "final_assessment": None,
        "metadata": {},
    }

    assert initial_state["candidate_id"]
    assert initial_state["interview_id"]
    assert initial_state["target_role"]
    assert initial_state["candidate_profile"]
    assert initial_state["interview_blueprint"]
    assert initial_state["remaining_topics"]
    assert initial_state["interview_status"] == "created"

    hints = get_type_hints(InterviewState)

    required_fields = [
        "candidate_id",
        "interview_id",
        "target_role",
        "seniority_target",
        "language",
        "candidate_profile",
        "resume_evidence",
        "role_requirements",
        "interview_blueprint",
        "covered_topics",
        "question_index",
        "current_question",
        "current_answer",
        "previous_qa",
        "retrieved_context",
        "research_snapshot",
        "current_evaluation",
        "follow_up_count",
        "remaining_topics",
        "interview_status",
        "reconnect_token",
        "final_assessment",
    ]

    for field in required_fields:
        assert field in hints

    assert "metadata" in hints

    print("InterviewState structure: PASS")