
import asyncio
import uuid

from app.ai.agents.graph_checkpointer import build_thread_config
from app.ai.agents.interview_graph import create_interview_graph
from app.ai.agents.state import InterviewState


def test_interview_graph_runs_real_evaluation():
    async def run_graph():
        thread_id = (
            f"evaluation-integration-{uuid.uuid4().hex}"
        )

        initial_state: InterviewState = {
            "candidate_id": "candidate-001",
            "interview_id": thread_id,
            "target_role": "Backend Developer",
            "seniority_target": "junior",
            "language": "en",
            "candidate_profile": {
                "inferred_roles": [
                    "Backend Developer",
                    "Python Developer",
                ],
                "technologies": ["Python", "FastAPI"],
                "programming_languages": ["Python"],
                "demonstrated_skills": [
                    {
                        "skill": "Python",
                        "evidence": [
                            "FastAPI backend project",
                            "REST API development",
                        ],
                    }
                ],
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
                "topics": ["Python"],
                "difficulty": "medium",
            },
            "covered_topics": [],
            "question_index": 0,
            "current_question": None,
            "current_answer": (
                "A Python function is a reusable block of code "
                "defined with the def keyword. It can accept "
                "parameters and return a value. For example, "
                "def add(a, b): return a + b."
            ),
            "previous_qa": [],
            "retrieved_context": [],
            "research_snapshot": None,
            "current_evaluation": None,
            "follow_up_count": 0,
            "remaining_topics": ["Python"],
            "interview_status": "created",
            "reconnect_token": None,
            "final_assessment": None,
            "metadata": {},
        }

        config = build_thread_config(thread_id)

        async with create_interview_graph() as interview_graph:
            result = await interview_graph.ainvoke(
                initial_state,
                config=config,
                interrupt_after=["evaluate_answer"],
            )

        # The interview graph must have generated a question.
        question = result.get("current_question")
        assert question is not None
        assert question.get("question")

        # The main graph must have called the real evaluation graph.
        evaluation = result.get("current_evaluation")
        assert evaluation is not None
        assert evaluation["status"] == "completed"

        # The evaluation must correspond to the generated question.
        assert (
            evaluation["answer_evaluation"]["question_id"]
            == question["question_id"]
        )

        # Check that real evaluation scores were returned.
        assert evaluation["correctness_score"] is not None
        assert evaluation["depth_score"] is not None
        assert evaluation["reasoning_score"] is not None
        assert evaluation["practical_score"] is not None
        assert evaluation["communication_score"] is not None
        assert evaluation["role_fit_score"] is not None

        return question, evaluation

    question, evaluation = asyncio.run(run_graph())

    print()
    print("==========================================")
    print(" INTERVIEW GRAPH → EVALUATION GRAPH TEST")
    print("==========================================")
    print("Question:", question["question"])
    print("Evaluation status:", evaluation["status"])
    print("Target role:", evaluation["target_role"])
    print("Correctness:", evaluation["correctness_score"])
    print("Depth:", evaluation["depth_score"])
    print("Reasoning:", evaluation["reasoning_score"])
    print("Practical:", evaluation["practical_score"])
    print("Communication:", evaluation["communication_score"])
    print("Role fit:", evaluation["role_fit_score"])
    print("MAIN → EVALUATION GRAPH: PASS")
