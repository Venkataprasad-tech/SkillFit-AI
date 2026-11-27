from app.ai.agents.interview_graph import interview_graph


def test_interview_graph_structure():
    graph = interview_graph.get_graph()

    node_names = set(graph.nodes.keys())

    expected_nodes = {
        "load_candidate_context",
        "load_role_context",
        "retrieve_rag_context",
        "optional_mcp_research",
        "plan_question",
        "ask_question",
        "record_answer",
        "evaluate_answer",
        "mark_topic_covered",
        "prepare_next_question",
        "finalize_interview",
    }

    assert expected_nodes.issubset(node_names)


def test_interview_graph_connections():
    graph = interview_graph.get_graph()

    connections = {
        (edge.source, edge.target)
        for edge in graph.edges
    }

    expected_connections = {
        ("__start__", "load_candidate_context"),
        ("load_candidate_context", "load_role_context"),
        ("load_role_context", "retrieve_rag_context"),
        ("retrieve_rag_context", "optional_mcp_research"),
        ("optional_mcp_research", "plan_question"),
        ("ask_question", "record_answer"),
        ("record_answer", "evaluate_answer"),
        ("mark_topic_covered", "prepare_next_question"),
        ("prepare_next_question", "plan_question"),
        ("finalize_interview", "__end__"),
    }

    assert expected_connections.issubset(connections)