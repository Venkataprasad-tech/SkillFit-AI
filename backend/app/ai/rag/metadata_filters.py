"""
SkillFit AI - RAG Metadata Filters

Provides reusable SQLAlchemy filters for narrowing
knowledge retrieval before or during vector search.

Supported retrieval metadata:
- collection
- document_id
- role
- seniority
- technology
- question_type
- language
- source
- freshness_at
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Select

from app.models.knowledge import KnowledgeChunk


class MetadataFilterError(Exception):
    """Raised when metadata filters are invalid."""


@dataclass(frozen=True)
class KnowledgeFilters:
    """
    Optional filters used during knowledge retrieval.
    """

    collection: str | None = None
    document_id: str | None = None
    role: str | None = None
    seniority: str | None = None
    technology: str | None = None
    question_type: str | None = None
    language: str | None = None
    source: str | None = None

    freshness_at_from: datetime | None = None
    freshness_at_to: datetime | None = None

    def validate(self) -> None:
        """
        Validate filter values before constructing a query.
        """

        string_fields = {
            "collection": self.collection,
            "document_id": self.document_id,
            "role": self.role,
            "seniority": self.seniority,
            "technology": self.technology,
            "question_type": self.question_type,
            "language": self.language,
            "source": self.source,
        }

        for field_name, value in string_fields.items():
            if value is not None and not value.strip():
                raise MetadataFilterError(
                    f"{field_name} cannot be empty."
                )

        if (
            self.freshness_at_from is not None
            and self.freshness_at_to is not None
            and self.freshness_at_from
            > self.freshness_at_to
        ):
            raise MetadataFilterError(
                "freshness_at_from cannot be later than "
                "freshness_at_to."
            )

    @property
    def has_filters(self) -> bool:
        """
        Return True when at least one filter is active.
        """

        return any(
            value is not None
            for value in (
                self.collection,
                self.document_id,
                self.role,
                self.seniority,
                self.technology,
                self.question_type,
                self.language,
                self.source,
                self.freshness_at_from,
                self.freshness_at_to,
            )
        )


def apply_metadata_filters(
    query: Select,
    filters: KnowledgeFilters | None,
) -> Select:
    """
    Apply metadata filters to a SQLAlchemy query.
    """

    if filters is None:
        return query

    filters.validate()

    if filters.collection is not None:
        query = query.where(
            KnowledgeChunk.collection
            == filters.collection
        )

    if filters.document_id is not None:
        query = query.where(
            KnowledgeChunk.document_id
            == filters.document_id
        )

    if filters.role is not None:
        query = query.where(
            KnowledgeChunk.role
            == filters.role
        )

    if filters.seniority is not None:
        query = query.where(
            KnowledgeChunk.seniority
            == filters.seniority
        )

    if filters.technology is not None:
        query = query.where(
            KnowledgeChunk.technology
            == filters.technology
        )

    if filters.question_type is not None:
        query = query.where(
            KnowledgeChunk.question_type
            == filters.question_type
        )

    if filters.language is not None:
        query = query.where(
            KnowledgeChunk.language
            == filters.language
        )

    if filters.source is not None:
        query = query.where(
            KnowledgeChunk.source
            == filters.source
        )

    if filters.freshness_at_from is not None:
        query = query.where(
            KnowledgeChunk.freshness_at
            >= filters.freshness_at_from
        )

    if filters.freshness_at_to is not None:
        query = query.where(
            KnowledgeChunk.freshness_at
            <= filters.freshness_at_to
        )

    return query


def get_metadata_filters(
    **kwargs,
) -> KnowledgeFilters:
    """
    Convenience factory for KnowledgeFilters.
    """

    filters = KnowledgeFilters(**kwargs)
    filters.validate()

    return filters