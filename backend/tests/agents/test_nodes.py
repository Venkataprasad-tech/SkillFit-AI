
import asyncio

from app.ai.agents.nodes import (
    ask_question,
    evaluate_answer,
    finalize_interview,
    load_candidate_context,
    load_role_context,
    mark_topic_covered,
    optional_mcp_research,
    plan_question,
    prepare_next_question,
    record_answer,
    retrieve_rag_context,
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
            {"skill": "Python", "importance": "high"},
            {"skill": "FastAPI", "importance": "high"},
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


def test_interview_nodes():
    async def run_test():
        state = build_test_state()

        # Load candidate context.
        candidate_result = load_candidate_context(state)
        assert candidate_result["interview_status"] == "preparing"
        state.update(candidate_result)

        # Load role context.
        role_result = load_role_context(state)
        assert role_result["remaining_topics"] == [
            "Python",
            "FastAPI",
            "REST API Design",
        ]
        state.update(role_result)

        # Retrieve RAG context.
        rag_result = await retrieve_rag_context(state)
        assert "retrieved_context" in rag_result
        state.update(rag_result)

        # Run optional research.
        research_result = optional_mcp_research(state)
        assert research_result["research_snapshot"] is None
        state.update(research_result)

        # Generate a question.
        question_result = await plan_question(state)
        question = question_result["current_question"]

        assert question is not None
        assert question["question"]
        state.update(question_result)

        # Ask the question.
        ask_result = ask_question(state)
        assert ask_result["interview_status"] == "in_progress"
        assert ask_result["current_question"]["status"] == "asked"
        state.update(ask_result)

        # Submit a candidate answer.
        state["current_answer"] = (
            "FastAPI is a Python web framework used to build APIs. "
            "It supports request validation and asynchronous endpoints."
        )

        record_result = await record_answer(state)
        assert record_result["current_answer"] == state["current_answer"]
        state.update(record_result)

        # Evaluate the answer.
        evaluation_result = await evaluate_answer(state)
        assert evaluation_result["current_evaluation"] is not None
        state.update(evaluation_result)

        # Mark the current topic as covered.
        covered_result = mark_topic_covered(state)

        covered_topics = [
            topic.casefold()
            for topic in covered_result["covered_topics"]
        ]
        remaining_topics = [
            topic.casefold()
            for topic in covered_result["remaining_topics"]
        ]

        current_topic = question["topic"].casefold()

        assert current_topic in covered_topics
        assert current_topic not in remaining_topics
        assert covered_result["question_index"] == 1

        state.update(covered_result)

        # Prepare for the next question.
        next_result = prepare_next_question(state)

        assert next_result["current_question"] is None
        assert next_result["current_answer"] is None
        assert next_result["current_evaluation"] is None
        assert next_result["follow_up_count"] == 0

        state.update(next_result)

        # Finalize the interview.
        final_state = dict(state)
        final_state["remaining_topics"] = []

        finalize_result = finalize_interview(final_state)

        assert finalize_result["interview_status"] == "completed"
        assert finalize_result["final_assessment"]["status"] == "pending"

        final_covered_topics = [
            topic.casefold()
            for topic in finalize_result["final_assessment"]["covered_topics"]
        ]
        assert current_topic in final_covered_topics

    asyncio.run(run_test())
