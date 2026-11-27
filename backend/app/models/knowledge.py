import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    DateTime,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    # ==========================================================
    # PRIMARY KEY
    # ==========================================================

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    # ==========================================================
    # COLLECTION
    # Example:
    # resume_reference
    # roles
    # technical
    # behavioral
    # interview_rubrics
    # industry_research
    # ==========================================================

    collection: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    # ==========================================================
    # DOCUMENT IDENTIFIER
    # Identifies the original document from which this chunk came.
    # ==========================================================

    document_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )

    # ==========================================================
    # SOURCE PATH
    # Original knowledge-base file location.
    # ==========================================================

    source_path: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # ==========================================================
    # DOCUMENT TITLE
    # ==========================================================

    title: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    # ==========================================================
    # CHUNK CONTENT
    # ==========================================================

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # ==========================================================
    # CHUNK INDEX
    # Position of this chunk inside the original document.
    # ==========================================================

    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # ==========================================================
    # CONTENT HASH
    # Used later for duplicate detection / incremental ingestion.
    # SHA-256 can be stored here as a 64-character string.
    # ==========================================================

    content_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
    )

    # ==========================================================
    # EMBEDDING
    #
    # pgvector column.
    #
    # Dimension is intentionally left unspecified at this stage.
    # The exact embedding dimension will be determined when we
    # select and configure the embedding model.
    # ==========================================================

    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(),
        nullable=True,
    )

    # ==========================================================
    # RAG METADATA
    # ==========================================================

    role: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
        index=True,
    )

    seniority: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    technology: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
        index=True,
    )

    question_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    language: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        index=True,
    )

    source: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )

    # ==========================================================
    # FRESHNESS
    # Useful for research / industry knowledge.
    # ==========================================================

    freshness_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    # ==========================================================
    # EXTRA METADATA
    #
    # Python attribute is `chunk_metadata` because SQLAlchemy
    # reserves the name `metadata`.
    #
    # Database column remains named `metadata`.
    # ==========================================================

    chunk_metadata: Mapped[dict] = mapped_column(
        "metadata",
        JSON,
        default=dict,
        nullable=False,
    )

    # ==========================================================
    # TIMESTAMPS
    # ==========================================================

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    # ==========================================================
    # COMPOSITE INDEXES
    # ==========================================================

    __table_args__ = (
        Index(
            "ix_knowledge_chunks_collection_document_chunk",
            "collection",
            "document_id",
            "chunk_index",
        ),
        Index(
            "ix_knowledge_chunks_role_seniority",
            "role",
            "seniority",
        ),
        Index(
            "ix_knowledge_chunks_technology_question_type",
            "technology",
            "question_type",
        ),
    )