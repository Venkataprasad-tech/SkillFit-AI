import asyncio
import uuid

from app.ai.agents.graph_checkpointer import (
    build_thread_config,
    create_checkpointer,
)
from app.ai.agents.interview_graph import (
    create_interview_graph,
)
from app.ai.agents.state import InterviewState


def test_interview_graph_question_generation():
    async def run_graph():

        interview_thread_id = (
            f"interview-question-test-{uuid.uuid4().hex}"
        )

        initial_state: InterviewState = {
            "candidate_id": "candidate-001",
            "interview_id": interview_thread_id,
            "target_role": "Backend Developer",
            "seniority_target": "junior",
            "language": "en",
            "candidate_profile": {
                "inferred_roles": [
                    "Backend Developer",
                    "Python Developer",
                ],
                "technologies": [
                    "Python",
                    "FastAPI",
                ],
                "programming_languages": [
                    "Python",
                ],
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
                "topics": [
                    "Python",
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
            ],
            "interview_status": "created",
            "reconnect_token": None,
            "final_assessment": None,
            "metadata": {},
        }

        config = build_thread_config(
            interview_thread_id,
        )

        # -----------------------------------------------------
        # Run the LangGraph using PostgreSQL checkpointer
        # -----------------------------------------------------

        async with create_interview_graph() as interview_graph:

            result = await interview_graph.ainvoke(
                initial_state,
                config=config,
                interrupt_before=["record_answer"],
            )

        # -----------------------------------------------------
        # Verify RAG retrieval
        # -----------------------------------------------------

        assert result["retrieved_context"]

        assert all(
            item["technology"] == "python"
            for item in result["retrieved_context"]
        )

        assert all(
            item["question_type"] == "technical"
            for item in result["retrieved_context"]
        )

        # -----------------------------------------------------
        # Verify real GPT-OSS-120B question generation
        # -----------------------------------------------------

        assert result["current_question"] is not None

        current_question = result["current_question"]

        assert current_question["question_id"]

        assert current_question["question"]

        assert current_question["question_type"] in {
            "technical",
            "behavioral",
            "project",
            "scenario",
            "system_design",
            "follow_up",
        }

        assert current_question["difficulty"] in {
            "easy",
            "medium",
            "hard",
        }

        assert (
            current_question["target_role"]
            == "Backend Developer"
        )

        assert (
            current_question["seniority"]
            == "junior"
        )

        assert (
            current_question["rag_context_used"]
            is True
        )

        # -----------------------------------------------------
        # Verify interview moved into active question state
        # -----------------------------------------------------

        assert (
            result["interview_status"]
            == "in_progress"
        )

        # -----------------------------------------------------
        # Verify PostgreSQL checkpoint persistence
        # -----------------------------------------------------

        async with create_checkpointer() as checkpointer:

            checkpoint = await checkpointer.aget_tuple(
                config,
            )

            assert checkpoint is not None

            assert (
                checkpoint.config[
                    "configurable"
                ]["thread_id"]
                == interview_thread_id
            )

        return result

    result = asyncio.run(run_graph())

    current_question = result[
        "current_question"
    ]

    print()
    print("======================================")
    print(" RAG → LANGGRAPH → GPT-OSS-120B TEST")
    print("======================================")
    print()

    print(
        "Retrieved RAG context:",
        len(
            result[
                "retrieved_context"
            ]
        ),
    )

    print()

    print("Generated Question:")
    print(
        current_question[
            "question"
        ]
    )

    print()

    print("Question Type:")
    print(
        current_question[
            "question_type"
        ]
    )

    print()

    print("Topic:")
    print(
        current_question[
            "topic"
        ]
    )

    print()

    print("Difficulty:")
    print(
        current_question[
            "difficulty"
        ]
    )

    print()

    print("Target Role:")
    print(
        current_question[
            "target_role"
        ]
    )

    print()

    print(
        "RAG Context Used:",
        current_question[
            "rag_context_used"
        ],
    )

    print()

    print(
        "Interview Status:",
        result[
            "interview_status"
        ],
    )

    print()

    print("PostgreSQL checkpoint: PASS")
    print("RAG retrieval: PASS")
    print("GPT-OSS-120B question generation: PASS")
    print("RAG → LANGGRAPH → GPT-OSS-120B: PASS")