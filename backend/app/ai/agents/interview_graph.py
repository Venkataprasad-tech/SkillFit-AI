
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from langgraph.graph import END, START, StateGraph

from app.ai.agents.graph_checkpointer import create_checkpointer

from app.ai.agents.edges import (
    route_after_candidate_context,
    route_after_evaluation,
    route_after_question_plan,
    route_after_research,
    route_after_role_context,
)

from app.ai.agents.nodes import (
    ask_question,
    evaluate_answer,
    generate_follow_up,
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


def build_interview_graph(checkpointer=None):
    """
    Build the stateful interview workflow.

    A checkpointer can be supplied to make the graph
    persistent across disconnected/reconnected sessions.
    """

    graph = StateGraph(InterviewState)

    # ---------------------------------------------------------
    # Nodes
    # ---------------------------------------------------------

    graph.add_node("load_candidate_context", load_candidate_context)
    graph.add_node("load_role_context", load_role_context)
    graph.add_node("retrieve_rag_context", retrieve_rag_context)
    graph.add_node("optional_mcp_research", optional_mcp_research)
    graph.add_node("plan_question", plan_question)
    graph.add_node("ask_question", ask_question)
    graph.add_node("record_answer", record_answer)
    graph.add_node("evaluate_answer", evaluate_answer)
    graph.add_node("generate_follow_up", generate_follow_up)
    graph.add_node("mark_topic_covered", mark_topic_covered)
    graph.add_node("prepare_next_question", prepare_next_question)
    graph.add_node("finalize_interview", finalize_interview)

    # ---------------------------------------------------------
    # Start
    # ---------------------------------------------------------

    graph.add_edge(START, "load_candidate_context")

    # ---------------------------------------------------------
    # Candidate → Role
    # ---------------------------------------------------------

    graph.add_conditional_edges(
        "load_candidate_context",
        route_after_candidate_context,
        {
            "load_role_context": "load_role_context",
            "finalize": "finalize_interview",
        },
    )

    # ---------------------------------------------------------
    # Role → RAG
    # ---------------------------------------------------------

    graph.add_conditional_edges(
        "load_role_context",
        route_after_role_context,
        {
            "retrieve_rag_context": "retrieve_rag_context",
            "finalize": "finalize_interview",
        },
    )

    # ---------------------------------------------------------
    # RAG → Research
    # ---------------------------------------------------------

    graph.add_edge(
        "retrieve_rag_context",
        "optional_mcp_research",
    )

    # ---------------------------------------------------------
    # Research → Question Planning
    # ---------------------------------------------------------

    graph.add_conditional_edges(
        "optional_mcp_research",
        route_after_research,
        {
            "plan_question": "plan_question",
        },
    )

    # ---------------------------------------------------------
    # Question Planning
    # ---------------------------------------------------------

    graph.add_conditional_edges(
        "plan_question",
        route_after_question_plan,
        {
            "ask_question": "ask_question",
            "finalize": "finalize_interview",
        },
    )

    # ---------------------------------------------------------
    # Ask → Record Answer → Evaluation
    # ---------------------------------------------------------

    graph.add_edge("ask_question", "record_answer")
    graph.add_edge("record_answer", "evaluate_answer")

    # ---------------------------------------------------------
    # Evaluation → Follow-up / Next Question / Finalize
    # ---------------------------------------------------------

    graph.add_conditional_edges(
        "evaluate_answer",
        route_after_evaluation,
        {
            "follow_up": "generate_follow_up",
            "next_question": "mark_topic_covered",
            "finalize": "finalize_interview",
        },
    )

    # ---------------------------------------------------------
    # Generate Follow-up → Ask Follow-up
    # ---------------------------------------------------------

    graph.add_edge(
        "generate_follow_up",
        "ask_question",
    )

    # ---------------------------------------------------------
    # Next Question Preparation
    # ---------------------------------------------------------

    graph.add_edge(
        "mark_topic_covered",
        "prepare_next_question",
    )

    graph.add_edge(
        "prepare_next_question",
        "plan_question",
    )

    # ---------------------------------------------------------
    # Finalize
    # ---------------------------------------------------------

    graph.add_edge("finalize_interview", END)

    # ---------------------------------------------------------
    # Compile
    # ---------------------------------------------------------

    return graph.compile(checkpointer=checkpointer)


@asynccontextmanager
async def create_interview_graph() -> AsyncIterator:
    """
    Create a PostgreSQL-backed interview graph.

    The PostgreSQL checkpointer remains available for the
    lifetime of this async context.
    """

    async with create_checkpointer() as checkpointer:
        graph = build_interview_graph(checkpointer)
        yield graph


# Default graph for tests and code paths that do not need
# PostgreSQL checkpoint persistence.
#
# Persistent/reconnect-safe execution should use:
# create_interview_graph()

interview_graph = build_interview_graph()
