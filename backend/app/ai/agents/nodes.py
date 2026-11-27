from typing import Any


from langgraph.types import interrupt
from app.ai.agents.state import InterviewState
from app.ai.agents.tools import retrieve_interview_rag_context
from app.ai.agents.evaluation_graph import evaluation_graph
from app.ai.chains.question_generation_chain import (
    generate_interview_question,
)
from app.ai.chains.followup_chain import (
    generate_follow_up_question,
)


def load_candidate_context(
    state: InterviewState,
) -> dict[str, Any]:
    """
    Load and validate candidate information required by the interview.
    """

    candidate_profile = state.get("candidate_profile")

    if candidate_profile is None:
        raise ValueError(
            "Candidate profile is required before starting the interview."
        )

    return {
        "interview_status": "preparing",
    }


def load_role_context(
    state: InterviewState,
) -> dict[str, Any]:
    """
    Load and validate the role and interview blueprint.
    """

    target_role = state.get("target_role")
    interview_blueprint = state.get("interview_blueprint")

    if not target_role:
        raise ValueError(
            "Target role is required before planning questions."
        )

    if interview_blueprint is None:
        raise ValueError(
            "Interview blueprint is required before planning questions."
        )

    remaining_topics = list(
        state.get("remaining_topics", [])
    )

    if not remaining_topics:
        topics = interview_blueprint.get("topics", [])

        if isinstance(topics, list):
            remaining_topics = [
                topic
                for topic in topics
                if isinstance(topic, str) and topic.strip()
            ]

    return {
        "remaining_topics": remaining_topics,
    }


async def retrieve_rag_context(
    state: InterviewState,
) -> dict[str, Any]:
    """
    Retrieve interview-specific knowledge using the existing RAG system.
    """

    results = await retrieve_interview_rag_context(
        state,
        collection="technical",
        top_k=5,
    )

    return {
        "retrieved_context": results,
    }


def optional_mcp_research(
    state: InterviewState,
) -> dict[str, Any]:
    """
    Placeholder node for optional MCP research.

    MCP integration will be added in the MCP stage.
    """

    return {
        "research_snapshot": state.get("research_snapshot"),
    }


async def plan_question(
    state: InterviewState,
) -> dict[str, Any]:
    """
    Generate the next interview question using the real
    GPT-OSS-120B question-generation chain.

    Flow:

    InterviewState
        ↓
    candidate + role context
        ↓
    RAG context
        ↓
    question_generation_chain
        ↓
    GPT-OSS-120B
        ↓
    validated InterviewQuestion
        ↓
    current_question
    """

    remaining_topics = list(
        state.get("remaining_topics", [])
    )

    if not remaining_topics:
        return {
            "current_question": None,
        }

    target_role = state.get("target_role")
    seniority = state.get("seniority_target")
    language = state.get("language", "en")

    candidate_profile = state.get(
        "candidate_profile"
    )

    role_requirements = list(
        state.get("role_requirements", [])
    )

    interview_blueprint = (
        state.get("interview_blueprint")
    )

    covered_topics = list(
        state.get("covered_topics", [])
    )

    previous_qa = list(
        state.get("previous_qa", [])
    )

    retrieved_context = list(
        state.get("retrieved_context", [])
    )

    question_index = state.get(
        "question_index",
        0,
    )

    research_snapshot = state.get(
        "research_snapshot"
    )

    current_question = state.get(
        "current_question"
    )

    follow_up_count = state.get(
        "follow_up_count",
        0,
    )

    question = await generate_interview_question(
        target_role=target_role,
        seniority=seniority,
        language=language,
        candidate_profile=candidate_profile,
        role_requirements=role_requirements,
        interview_blueprint=interview_blueprint,
        covered_topics=covered_topics,
        previous_qa=previous_qa,
        retrieved_context=retrieved_context,
        question_index=question_index + 1,
        remaining_topics=remaining_topics,
        research_snapshot=research_snapshot,
        current_question=current_question,
        follow_up_count=follow_up_count,
    )

    generated_question = question.model_dump(
        mode="json"
    )

    generated_question["status"] = "planned"

    return {
        "current_question": generated_question,
    }


def ask_question(
    state: InterviewState,
) -> dict[str, Any]:
    """
    Move the interview into the active question state.
    """

    current_question = state.get(
        "current_question"
    )

    if current_question is None:
        raise ValueError(
            "A current question is required before asking a question."
        )

    updated_question = dict(
        current_question
    )

    updated_question["status"] = "asked"

    return {
        "current_question": updated_question,
        "interview_status": "in_progress",
    }



async def record_answer(
    state: InterviewState,
) -> dict[str, Any]:
    """
    Validate or wait for the candidate's answer.

    Pause the graph when no answer is present, allowing
    the caller to resume it with the candidate's answer.
    """

    current_answer = state.get("current_answer")

    if (
        not isinstance(current_answer, str)
        or not current_answer.strip()
    ):
        resume_value = interrupt(
            {
                "event": "candidate_answer_required",
                "interview_id": state.get("interview_id"),
                "question": state.get("current_question"),
                "message": "Waiting for the candidate's answer.",
            }
        )

        if isinstance(resume_value, str):
            current_answer = resume_value

        elif isinstance(resume_value, dict):
            current_answer = resume_value.get(
                "current_answer",
                resume_value.get("answer"),
            )

    if (
        not isinstance(current_answer, str)
        or not current_answer.strip()
    ):
        raise ValueError(
            "A non-empty candidate answer is required before evaluation."
        )

    return {
        "current_answer": current_answer.strip(),
    }
    


async def evaluate_answer(
    state: InterviewState,
) -> dict[str, Any]:
    """
    Run the dedicated Evaluation Graph for the
    candidate's current answer.

    Main Interview Graph
        ↓
    evaluate_answer
        ↓
    Evaluation Graph
        ↓
    GPT-OSS-120B
        ↓
    Final Evaluation
        ↓
    current_evaluation
    """

    current_question = state.get(
        "current_question"
    )

    current_answer = state.get(
        "current_answer"
    )

    target_role = state.get(
        "target_role"
    )

    if current_question is None:
        raise ValueError(
            "Current question is required for evaluation."
        )

    if current_answer is None:
        raise ValueError(
            "Current answer is required for evaluation."
        )

    if not target_role:
        raise ValueError(
            "Target role is required for evaluation."
        )

    expected_concepts = (
        current_question.get(
            "expected_concepts",
            []
        )
    )

    normalized_expected_concepts = []

    for concept in expected_concepts:
        if isinstance(concept, dict):
            normalized_expected_concepts.append(
                concept
            )

        elif isinstance(concept, str) and concept.strip():
            normalized_expected_concepts.append(
                {
                    "concept": concept.strip()
                }
            )

    evaluation_input = {
        "interview_id": state.get(
            "interview_id"
        ),

        "candidate_profile": state.get(
            "candidate_profile"
        ),

        "target_role": target_role,

        "seniority": state.get(
            "seniority_target"
        ),

        "role_requirements": list(
            state.get(
                "role_requirements",
                []
            )
        ),

        "question": current_question,

        "answer": current_answer,

        "retrieved_rubric": [],

        "retrieved_technical_context": list(
            state.get(
                "retrieved_context",
                []
            )
        ),

        "expected_concepts": normalized_expected_concepts,
    }

    evaluation_result = await evaluation_graph.ainvoke(
        evaluation_input
    )

    final_evaluation = evaluation_result.get(
        "final_evaluation"
    )

    if final_evaluation is None:
        raise ValueError(
            "Evaluation Graph did not return a final evaluation."
        )

    return {
        "current_evaluation": final_evaluation,
    }


    
async def generate_follow_up(
    state: InterviewState,
) -> dict[str, Any]:
    """Generate a follow-up question from the candidate's answer and evaluation."""

    current_question = state.get("current_question")
    current_answer = state.get("current_answer")
    evaluation = state.get("current_evaluation") or {}

    if current_question is None:
        raise ValueError("Current question is required for follow-up generation.")

    if not isinstance(current_answer, str) or not current_answer.strip():
        raise ValueError("Candidate answer is required for follow-up generation.")

    target_role = state.get("target_role")
    if not target_role:
        raise ValueError("Target role is required for follow-up generation.")

    follow_up_count = state.get("follow_up_count", 0)

    question = await generate_follow_up_question(
        current_question=current_question,
        candidate_answer=current_answer,
        evaluation=evaluation,
        target_role=target_role,
        seniority=state.get("seniority_target"),
        language=state.get("language", "English"),
        candidate_profile=state.get("candidate_profile"),
        role_requirements=list(state.get("role_requirements", [])),
        retrieved_context=list(state.get("retrieved_context", [])),
        follow_up_count=follow_up_count,
    )

    generated_question = question.model_dump(mode="json")
    generated_question["status"] = "planned"

    return {
        "current_question": generated_question,
        "current_answer": None,
        "current_evaluation": None,
        "follow_up_count": follow_up_count + 1,
    }



    

def mark_topic_covered(
    state: InterviewState,
) -> dict[str, Any]:
    """
    Move the current topic from remaining topics
    to covered topics, matching topic names
    case-insensitively.
    """

    current_question = state.get("current_question")

    if current_question is None:
        return {}

    topic = current_question.get("topic")

    if not isinstance(topic, str) or not topic.strip():
        return {}

    topic = topic.strip()
    normalized_topic = topic.casefold()

    covered_topics = list(state.get("covered_topics", []))
    remaining_topics = list(state.get("remaining_topics", []))

    # Avoid duplicate covered topics, regardless of capitalization.
    already_covered = any(
        isinstance(existing, str)
        and existing.strip().casefold() == normalized_topic
        for existing in covered_topics
    )

    if not already_covered:
        covered_topics.append(topic)

    # Remove the matching remaining topic regardless of capitalization.
    remaining_topics = [
        remaining_topic
        for remaining_topic in remaining_topics
        if not (
            isinstance(remaining_topic, str)
            and remaining_topic.strip().casefold() == normalized_topic
        )
    ]

    return {
        "covered_topics": covered_topics,
        "remaining_topics": remaining_topics,
        "question_index": state.get("question_index", 0) + 1,
    }



def prepare_next_question(
    state: InterviewState,
) -> dict[str, Any]:
    """
    Clear the previous question and answer
    before the next interview turn.
    """

    return {
        "current_question": None,
        "current_answer": None,
        "current_evaluation": None,
        "follow_up_count": 0,
    }


def finalize_interview(
    state: InterviewState,
) -> dict[str, Any]:
    """
    Finish the interview when no remaining topics are available.
    """

    return {
        "interview_status": "completed",
        "final_assessment": {
            "status": "pending",
            "covered_topics": list(
                state.get("covered_topics", [])
            ),
        },
    }