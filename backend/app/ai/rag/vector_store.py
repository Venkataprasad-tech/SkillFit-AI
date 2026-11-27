"""
SkillFit AI - RAG Vector Store

Responsible for storing embedded document chunks
in PostgreSQL using pgvector.

Features:
- Insert new chunks
- Detect duplicate chunks
- Update changed chunks
- Preserve document/chunk identity
- Perform cosine similarity search
- Return similarity scores
- Apply metadata filters
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.rag.embeddings import EmbeddedChunk
from app.ai.rag.metadata_filters import (
    KnowledgeFilters,
    apply_metadata_filters,
)
from app.models.knowledge import KnowledgeChunk


EXPECTED_EMBEDDING_DIMENSION = 384


@dataclass
class SearchResult:
    """
    Represents one vector-search result.
    """

    chunk: KnowledgeChunk
    distance: float
    score: float


class VectorStoreError(Exception):
    """Raised when vector-store operations fail."""


class VectorStore:
    """
    Store and update embedded knowledge chunks.
    """

    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        self.session = session

    @staticmethod
    def _content_hash(
        content: str,
    ) -> str:
        """
        Generate a SHA-256 hash for chunk content.
        """

        return hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _get_string_metadata(
        metadata: dict,
        key: str,
    ) -> str | None:
        """
        Safely extract a metadata value as a string.
        """

        value = metadata.get(key)

        if value is None:
            return None

        return str(value)

    @staticmethod
    def _get_freshness(
        metadata: dict,
    ) -> datetime | None:
        """
        Convert freshness_at metadata to datetime.
        """

        value = metadata.get("freshness_at")

        if value is None:
            return None

        if isinstance(value, datetime):
            return value

        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value)
            except ValueError as error:
                raise VectorStoreError(
                    "Invalid freshness_at value."
                ) from error

        raise VectorStoreError(
            "Unsupported freshness_at value."
        )

    def _build_record(
        self,
        embedded_chunk: EmbeddedChunk,
        *,
        collection: str,
        document_id: str,
        title: str | None,
    ) -> KnowledgeChunk:
        """
        Convert an EmbeddedChunk into a KnowledgeChunk.
        """

        metadata = dict(
            embedded_chunk.metadata
        )

        record_title = (
            title
            or metadata.get("document_title")
        )

        if len(embedded_chunk.embedding) != (
            EXPECTED_EMBEDDING_DIMENSION
        ):
            raise VectorStoreError(
                f"Invalid embedding dimension: "
                f"{len(embedded_chunk.embedding)}"
            )

        return KnowledgeChunk(
            collection=collection,
            document_id=document_id,
            source_path=embedded_chunk.source_path,
            title=(
                str(record_title)
                if record_title
                else None
            ),
            content=embedded_chunk.content,
            chunk_index=embedded_chunk.chunk_index,
            content_hash=self._content_hash(
                embedded_chunk.content
            ),
            embedding=embedded_chunk.embedding,
            role=self._get_string_metadata(
                metadata,
                "role",
            ),
            seniority=self._get_string_metadata(
                metadata,
                "seniority",
            ),
            technology=self._get_string_metadata(
                metadata,
                "technology",
            ),
            question_type=self._get_string_metadata(
                metadata,
                "question_type",
            ),
            language=self._get_string_metadata(
                metadata,
                "language",
            ),
            source=self._get_string_metadata(
                metadata,
                "source",
            ),
            freshness_at=self._get_freshness(
                metadata
            ),
            chunk_metadata=metadata,
        )

    async def find_existing_chunk(
        self,
        *,
        document_id: str,
        chunk_index: int,
    ) -> KnowledgeChunk | None:
        """
        Find an existing chunk by document identity
        and chunk position.
        """

        result = await self.session.execute(
            select(KnowledgeChunk).where(
                KnowledgeChunk.document_id
                == document_id,
                KnowledgeChunk.chunk_index
                == chunk_index,
            )
        )

        return result.scalar_one_or_none()

    async def upsert_embedded_chunks(
        self,
        chunks: Sequence[EmbeddedChunk],
        *,
        collection: str,
        document_id: str,
        title: str | None = None,
    ) -> tuple[
        list[KnowledgeChunk],
        int,
        int,
    ]:
        """
        Insert new chunks and update changed chunks.

        Returns:
            (
                changed_records,
                inserted_count,
                updated_count,
            )

        Unchanged chunks are skipped.
        """

        if not chunks:
            return [], 0, 0

        if not collection.strip():
            raise ValueError(
                "collection cannot be empty."
            )

        if not document_id.strip():
            raise ValueError(
                "document_id cannot be empty."
            )

        changed_records: list[
            KnowledgeChunk
        ] = []

        inserted_count = 0
        updated_count = 0

        try:
            for embedded_chunk in chunks:

                if not embedded_chunk.content.strip():
                    raise VectorStoreError(
                        f"Chunk {embedded_chunk.chunk_index} "
                        "contains empty content."
                    )

                new_hash = self._content_hash(
                    embedded_chunk.content
                )

                existing = (
                    await self.find_existing_chunk(
                        document_id=document_id,
                        chunk_index=(
                            embedded_chunk.chunk_index
                        ),
                    )
                )

                # --------------------------------------------------
                # New chunk
                # --------------------------------------------------

                if existing is None:
                    record = self._build_record(
                        embedded_chunk,
                        collection=collection,
                        document_id=document_id,
                        title=title,
                    )

                    self.session.add(record)

                    changed_records.append(record)
                    inserted_count += 1

                    continue

                # --------------------------------------------------
                # Existing chunk with identical content
                # --------------------------------------------------

                if existing.content_hash == new_hash:
                    continue

                # --------------------------------------------------
                # Existing chunk changed
                # --------------------------------------------------

                updated_record = self._build_record(
                    embedded_chunk,
                    collection=collection,
                    document_id=document_id,
                    title=title,
                )

                existing.collection = (
                    updated_record.collection
                )

                existing.source_path = (
                    updated_record.source_path
                )

                existing.title = (
                    updated_record.title
                )

                existing.content = (
                    updated_record.content
                )

                existing.content_hash = (
                    updated_record.content_hash
                )

                existing.embedding = (
                    updated_record.embedding
                )

                existing.role = (
                    updated_record.role
                )

                existing.seniority = (
                    updated_record.seniority
                )

                existing.technology = (
                    updated_record.technology
                )

                existing.question_type = (
                    updated_record.question_type
                )

                existing.language = (
                    updated_record.language
                )

                existing.source = (
                    updated_record.source
                )

                existing.freshness_at = (
                    updated_record.freshness_at
                )

                existing.chunk_metadata = (
                    updated_record.chunk_metadata
                )

                changed_records.append(existing)
                updated_count += 1

            await self.session.flush()

        except Exception as error:

            await self.session.rollback()

            if isinstance(
                error,
                VectorStoreError,
            ):
                raise

            raise VectorStoreError(
                "Failed to upsert embedded chunks."
            ) from error

        return (
            changed_records,
            inserted_count,
            updated_count,
        )

    async def save_embedded_chunks(
        self,
        chunks: Sequence[EmbeddedChunk],
        *,
        collection: str,
        document_id: str,
        title: str | None = None,
    ) -> list[KnowledgeChunk]:
        """
        Upsert chunks and commit the transaction.
        """

        (
            records,
            _inserted,
            _updated,
        ) = await self.upsert_embedded_chunks(
            chunks,
            collection=collection,
            document_id=document_id,
            title=title,
        )

        try:
            await self.session.commit()

        except Exception as error:

            await self.session.rollback()

            raise VectorStoreError(
                "Failed to commit embedded chunks."
            ) from error

        return records

    async def similarity_search(
        self,
        query_embedding: list[float],
        *,
        limit: int = 5,
        collection: str | None = None,
        filters: KnowledgeFilters | None = None,
        min_score: float | None = None,
    ) -> list[SearchResult]:
        """
        Retrieve semantically similar knowledge chunks.

        Optional metadata filters are applied before ranking.

        Args:
            query_embedding:
                Query embedding vector.

            limit:
                Maximum number of results.

            collection:
                Backward-compatible collection shortcut.

            filters:
                Structured metadata filters.

            min_score:
                Optional minimum cosine similarity score.
        """

        if not query_embedding:
            raise ValueError(
                "query_embedding cannot be empty."
            )

        if len(query_embedding) != (
            EXPECTED_EMBEDDING_DIMENSION
        ):
            raise VectorStoreError(
                "Invalid query embedding dimension. "
                f"Expected "
                f"{EXPECTED_EMBEDDING_DIMENSION}, "
                f"received "
                f"{len(query_embedding)}."
            )

        if limit <= 0:
            raise ValueError(
                "limit must be greater than zero."
            )

        if min_score is not None:
            if not -1.0 <= min_score <= 1.0:
                raise ValueError(
                    "min_score must be between -1.0 and 1.0."
                )

        try:

            # ------------------------------------------------------
            # Cosine distance expression
            # ------------------------------------------------------

            distance_expression = (
                KnowledgeChunk.embedding.cosine_distance(
                    query_embedding
                )
            )

            # ------------------------------------------------------
            # Base query
            # ------------------------------------------------------

            query = select(
                KnowledgeChunk,
                distance_expression.label(
                    "distance"
                ),
            ).where(
                KnowledgeChunk.embedding.is_not(None)
            )

            # ------------------------------------------------------
            # Collection filter
            # ------------------------------------------------------

            if collection is not None:

                query = query.where(
                    KnowledgeChunk.collection
                    == collection
                )

            # ------------------------------------------------------
            # Metadata filters
            # ------------------------------------------------------

            query = apply_metadata_filters(
                query,
                filters,
            )

            # ------------------------------------------------------
            # Ranking + limit
            # ------------------------------------------------------

            query = (
                query
                .order_by(
                    distance_expression
                )
                .limit(limit)
            )

            # ------------------------------------------------------
            # Execute query
            # ------------------------------------------------------

            result = await self.session.execute(
                query
            )

            rows = result.all()

            # ------------------------------------------------------
            # Build SearchResult objects
            # ------------------------------------------------------

            search_results: list[
                SearchResult
            ] = []

            for chunk, distance in rows:

                distance_value = float(
                    distance
                )

                similarity_score = (
                    1.0 - distance_value
                )

                if (
                    min_score is not None
                    and similarity_score
                    < min_score
                ):
                    continue

                search_results.append(
                    SearchResult(
                        chunk=chunk,
                        distance=distance_value,
                        score=similarity_score,
                    )
                )

            return search_results

        except Exception as error:

            raise VectorStoreError(
                "Failed to perform vector similarity search."
            ) from error


def get_vector_store(
    session: AsyncSession,
) -> VectorStore:
    """
    Return a configured VectorStore.
    """

    return VectorStore(session)