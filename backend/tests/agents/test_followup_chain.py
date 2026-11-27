
import asyncio

from app.ai.chains.followup_chain import (
    generate_follow_up_question,
)


def test_generate_follow_up_question():
    async def run_test():
        current_question = {
            "question_id": "q-followup-test-001",
            "question": (
                "Explain how to define a Python function "
                "using parameters and type hints."
            ),
            "question_type": "technical",
            "topic": "python",
            "subtopic": "functions",
            "difficulty": "medium",
            "target_role": "Backend Developer",
            "seniority": "junior",
            "expected_concepts": [
                {"concept": "function parameters", "importance": "high"},
                {"concept": "type hints", "importance": "medium"},
                {"concept": "return values", "importance": "high"},
            ],
        }

        candidate_answer = (
            "A Python function is reusable code. "
            "We define it using def and can call it whenever needed."
        )

        evaluation = {
            "status": "completed",
            "correctness_score": 4.0,
            "depth_score": 3.0,
            "reasoning_score": 4.0,
            "practical_score": 3.0,
            "communication_score": 6.0,
            "role_fit_score": 5.0,
            "confidence_level": "high",
            "answer_evaluation": {
                "missing_expected_concepts": [
                    "function parameters",
                    "type hints",
                    "return values",
                ],
                "skill_gaps": [
                    "No concrete code example was provided."
                ],
                "contradictions": [],
                "unsupported_claims": [],
                "final_evaluation": (
                    "The answer gives a basic definition but "
                    "does not explain parameters, type hints, "
                    "or return values."
                ),
            },
        }

        question = await generate_follow_up_question(
            current_question=current_question,
            candidate_answer=candidate_answer,
            evaluation=evaluation,
            target_role="Backend Developer",
            seniority="junior",
            language="en",
            candidate_profile={
                "technologies": ["Python", "FastAPI"],
            },
            role_requirements=[
                {
                    "skill": "Python",
                    "importance": "high",
                },
            ],
            retrieved_context=[],
            follow_up_count=0,
        )

        assert question.question
        assert question.question_type == "follow_up"
        assert question.follow_up_to == "q-followup-test-001"
        assert question.question_id == (
            "q-followup-test-001-follow-up-1"
        )
        assert question.target_role == "Backend Developer"

        return question

    question = asyncio.run(run_test())

    print()
    print("FOLLOW-UP CHAIN TEST")
    print("Question:", question.question)
    print("Question type:", question.question_type)
    print("Follow-up to:", question.follow_up_to)
    print("Reason:", question.follow_up_reason)
    print("FOLLOW-UP GENERATION: PASS")
