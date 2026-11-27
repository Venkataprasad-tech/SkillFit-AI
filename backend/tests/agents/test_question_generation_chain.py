import asyncio

from app.ai.chains.question_generation_chain import (
    generate_interview_question,
)


def test_real_question_generation():
    async def run_test():
        question = await generate_interview_question(
            target_role="Software Engineer",
            seniority="junior",
            language="en",
            candidate_profile={
                "technologies": ["Python"],
                "programming_languages": ["Python"],
                "demonstrated_skills": [
                    {
                        "skill": "Python",
                        "evidence": (
                            "Built backend APIs using Python."
                        ),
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
                }
            ],
            interview_blueprint={
                "topics": [
                    "Python",
                    "APIs",
                    "problem_solving",
                ]
            },
            covered_topics=[],
            previous_qa=[],
            retrieved_context=[
                {
                    "document_id": "python-functions",
                    "source_path": (
                        "technical/python/functions.md"
                    ),
                    "title": "Python Functions",
                    "content": (
                        "Python functions are reusable blocks "
                        "of code that perform a specific task."
                    ),
                    "chunk_index": 0,
                    "vector_score": 0.72,
                    "collection": "technical",
                    "technology": "python",
                    "question_type": "technical",
                    "language": "en",
                }
            ],
            question_index=1,
            remaining_topics=[
                "Python",
                "APIs",
            ],
        )

        assert question.question
        assert question.question_type in {
            "technical",
            "behavioral",
            "project",
            "scenario",
            "system_design",
            "follow_up",
        }

        assert question.difficulty in {
            "easy",
            "medium",
            "hard",
        }

        assert question.target_role == "Software Engineer"
        assert question.seniority == "junior"
        assert question.rag_context_used is not None

        print("\nGenerated Question:")
        print(question.question)

        print("\nQuestion Type:")
        print(question.question_type)

        print("\nTopic:")
        print(question.topic)

        print("\nDifficulty:")
        print(question.difficulty)

        print("\nRAG Context Used:")
        print(question.rag_context_used)

    asyncio.run(run_test())