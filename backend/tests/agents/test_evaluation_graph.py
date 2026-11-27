import asyncio

from app.ai.chains.evaluation_chain import (
    evaluate_interview_answer,
)


def test_real_answer_evaluation():
    async def run_test():

        evaluation = await evaluate_interview_answer(
            question={
                "question_id": "q-1",
                "question": (
                    "Can you explain what a Python function is, "
                    "how you define one using the def keyword, "
                    "and provide a simple example that could be "
                    "used within a FastAPI endpoint?"
                ),
                "question_type": "technical",
                "topic": "python",
                "subtopic": "functions",
                "difficulty": "medium",
            },
            answer=(
                "A Python function is a reusable block of code "
                "defined using the def keyword. It can accept "
                "parameters and return a value. In FastAPI, "
                "we can define a function and use it as an API "
                "endpoint by attaching a route decorator."
            ),
            target_role="Backend Developer",
            seniority="junior",
            candidate_profile={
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
                            "Built backend APIs using Python."
                        ],
                    }
                ],
            },
            role_requirements=[
                {
                    "skill": "Python",
                    "importance": "high",
                    "evidence": (
                        "Python is required for the role."
                    ),
                },
                {
                    "skill": "FastAPI",
                    "importance": "high",
                    "evidence": (
                        "FastAPI backend development is "
                        "required for the role."
                    ),
                },
            ],
            expected_concepts=[
                {
                    "concept": (
                        "Python function definition"
                    ),
                    "importance": "high",
                },
                {
                    "concept": (
                        "parameters and return values"
                    ),
                    "importance": "medium",
                },
                {
                    "concept": (
                        "FastAPI endpoint usage"
                    ),
                    "importance": "high",
                },
            ],
            retrieved_rubric=[
                {
                    "source": (
                        "technical_rubric_python"
                    ),
                    "content": (
                        "Candidate should explain "
                        "functions accurately and "
                        "provide practical usage."
                    ),
                }
            ],
            retrieved_technical_context=[
                {
                    "document_id": (
                        "python-functions"
                    ),
                    "source_path": (
                        "technical/python/functions.md"
                    ),
                    "title": "Python Functions",
                    "content": (
                        "Python functions are reusable "
                        "blocks of code that perform a "
                        "specific task."
                    ),
                    "technology": "python",
                    "question_type": "technical",
                    "language": "en",
                }
            ],
        )

        assert evaluation.question_id == "q-1"

        assert evaluation.question

        assert evaluation.answer

        assert (
            evaluation.target_role
            == "Backend Developer"
        )

        assert (
            evaluation.correctness_score
            is not None
        )

        assert (
            evaluation.depth_score
            is not None
        )

        assert (
            evaluation.reasoning_score
            is not None
        )

        assert (
            evaluation.practical_score
            is not None
        )

        assert (
            evaluation.communication_score
            is not None
        )

        assert (
            evaluation.role_fit_score
            is not None
        )

        assert (
            evaluation.confidence_level
            in {
                "low",
                "medium",
                "high",
            }
        )

        assert evaluation.technical_correctness is not None

        assert evaluation.conceptual_understanding is not None

        assert evaluation.practical_application is not None

        assert evaluation.role_alignment is not None

        print()
        print("======================================")
        print(" GPT-OSS-120B ANSWER EVALUATION")
        print("======================================")
        print()

        print("Question:")
        print(evaluation.question)

        print()

        print("Answer:")
        print(evaluation.answer)

        print()

        print(
            "Correctness:",
            evaluation.correctness_score,
        )

        print(
            "Depth:",
            evaluation.depth_score,
        )

        print(
            "Reasoning:",
            evaluation.reasoning_score,
        )

        print(
            "Practical:",
            evaluation.practical_score,
        )

        print(
            "Communication:",
            evaluation.communication_score,
        )

        print(
            "Role Fit:",
            evaluation.role_fit_score,
        )

        print()

        print(
            "Confidence:",
            evaluation.confidence_level,
        )

        print()

        print(
            "Missing Concepts:",
            evaluation.missing_expected_concepts,
        )

        print(
            "Skill Gaps:",
            evaluation.skill_gaps,
        )

        print(
            "Strengths:",
            evaluation.strengths,
        )

        print()

        print(
            "Final Evaluation:",
            evaluation.final_evaluation,
        )

    asyncio.run(run_test())