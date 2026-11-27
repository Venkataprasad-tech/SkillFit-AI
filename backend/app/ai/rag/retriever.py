from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.rag.embeddings import get_embedding_service
from app.ai.rag.metadata_filters import KnowledgeFilters
from app.ai.rag.vector_store import SearchResult, get_vector_store


@dataclass
class RetrieverConfig:
    """
    Configuration for the RAG retriever.
    """

    top_k: int = 5
    min_score: float | None = None
    collection: str | None = None


class Retriever:
    """
    High-level RAG retriever.

    Responsibilities:
    1. Convert the user query into an embedding.
    2. Apply optional metadata filters.
    3. Search PostgreSQL/pgvector.
    4. Return ranked search results.
    """

    def __init__(
        self,
        session: AsyncSession,
        config: RetrieverConfig | None = None,
    ) -> None:
        self.session = session
        self.config = config or RetrieverConfig()

        self.embedding_service = get_embedding_service()
        self.vector_store = get_vector_store(session)

    async def retrieve(
        self,
        query: str,
        *,
        filters: KnowledgeFilters | None = None,
        top_k: int | None = None,
        collection: str | None = None,
        min_score: float | None = None,
    ) -> list[SearchResult]:
        """
        Retrieve the most relevant knowledge chunks for a query.
        """

        if not query or not query.strip():
            raise ValueError("Query must not be empty.")

        effective_top_k = (
            top_k
            if top_k is not None
            else self.config.top_k
        )

        effective_collection = (
            collection
            if collection is not None
            else self.config.collection
        )

        effective_min_score = (
            min_score
            if min_score is not None
            else self.config.min_score
        )

        if effective_top_k <= 0:
            raise ValueError("top_k must be greater than 0.")

        query_embedding = self.embedding_service.embed_text(
            query.strip()
        )

        results = await self.vector_store.similarity_search(
            query_embedding,
            limit=effective_top_k,
            collection=effective_collection,
            filters=filters,
            min_score=effective_min_score,
        )

        return results


def get_retriever(
    session: AsyncSession,
    config: RetrieverConfig | None = None,
) -> Retriever:
    """
    Factory function for creating a Retriever.
    """

    return Retriever(
        session=session,
        config=config,
    )