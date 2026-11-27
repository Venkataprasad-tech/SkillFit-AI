import asyncio

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from app.ai.agents.nodes import record_answer
from app.ai.agents.state import InterviewState


def test_record_answer_pauses_and_resumes():
    async def run_test():
        graph = StateGraph(InterviewState)

        graph.add_node(
            "record_answer",
            record_answer,
        )

        graph.add_edge(START, "record_answer")
        graph.add_edge("record_answer", END)

        app = graph.compile(
            checkpointer=InMemorySaver(),
        )

        config = {
            "configurable": {
                "thread_id": "record-answer-interrupt-test",
            }
        }

        initial_state: InterviewState = {
            "interview_id": "interview-test-001",
            "current_question": {
                "question_id": "q-001",
                "question": "Explain Python functions.",
            },
            "current_answer": None,
        }

        # First invocation should pause for the answer.
        await app.ainvoke(
            initial_state,
            config=config,
        )

        snapshot = await app.aget_state(config)

        assert snapshot.next == ("record_answer",)

        # Resume the paused node with the candidate's answer.
        answer = (
            "A Python function is reusable code "
            "defined using the def keyword."
        )

        result = await app.ainvoke(
            Command(
                resume={"answer": answer},
            ),
            config=config,
        )

        assert result["current_answer"] == answer
        assert result["interview_id"] == "interview-test-001"

    asyncio.run(run_test())