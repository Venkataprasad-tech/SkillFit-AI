from __future__ import annotations

from typing import Any

from app.ai.rag.metadata_filters import KnowledgeFilters
from app.ai.rag.retriever import get_retriever
from app.core.database import AsyncSessionLocal


def _normalize_filter_value(value: Any) -> str | None:
    """
    Normalize a metadata value so it matches the knowledge-base
    convention used by the RAG system.
    """

    if value is None:
        return None

    value = str(value).strip()

    if not value:
        return None

    return (
        value.lower()
        .replace(" ", "_")
        .replace("-", "_")
    )


def build_rag_filters(
    state: dict[str, Any],
) -> KnowledgeFilters:
    """
    Build metadata filters from the current interview state.

    We intentionally use only fields already represented in the
    InterviewState. Role filtering will be strengthened later when
    the role/metadata mapping layer is added.
    """

    current_question = state.get("current_question") or {}

    seniority = _normalize_filter_value(
        state.get("seniority_target")
    )

    technology = _normalize_filter_value(
        current_question.get("topic")
    )

    question_type = _normalize_filter_value(
        current_question.get("question_type")
    )

    language = _normalize_filter_value(
        state.get("language")
    )

    return KnowledgeFilters(
        seniority=seniority,
        technology=technology,
        question_type=question_type,
        language=language,
    )


def build_rag_query(
    state: dict[str, Any],
) -> str:
    """
    Build the textual query used by the existing RAG retriever.
    """

    current_question = state.get("current_question") or {}

    question_text = current_question.get("question")

    if isinstance(question_text, str) and question_text.strip():
        return question_text.strip()

    topic = current_question.get("topic")

    if isinstance(topic, str) and topic.strip():
        return topic.strip()

    target_role = state.get("target_role")

    if isinstance(target_role, str) and target_role.strip():
        return target_role.strip()

    return "interview knowledge"


def _serialize_search_result(
    result: Any,
) -> dict[str, Any]:
    """
    Convert the RAG SearchResult object into JSON-friendly
    interview state data.
    """

    chunk = result.chunk

    chunk_metadata = getattr(
        chunk,
        "chunk_metadata",
        None,
    ) or {}

    return {
        "document_id": str(chunk.document_id),
        "source_path": str(chunk.source_path),
        "title": chunk.title,
        "content": chunk.content,
        "chunk_index": chunk.chunk_index,
        "vector_score": float(result.score),
        "collection": chunk.collection,
        "role": chunk.role,
        "seniority": chunk.seniority,
        "technology": chunk.technology,
        "question_type": chunk.question_type,
        "language": chunk.language,
        "source": chunk.source,
        "metadata": chunk_metadata,
    }


async def retrieve_interview_rag_context(
    state: dict[str, Any],
    *,
    collection: str = "technical",
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """
    Retrieve knowledge relevant to the current interview state.

    The existing Retriever remains responsible for:
    - query embedding
    - vector similarity search
    - metadata filtering
    - result ordering
    """

    query = build_rag_query(state)

    filters = build_rag_filters(state)

    async with AsyncSessionLocal() as session:
        retriever = get_retriever(session)

        results = await retriever.retrieve(
            query,
            filters=filters,
            collection=collection,
            top_k=top_k,
        )

        return [
            _serialize_search_result(result)
            for result in results
        ]