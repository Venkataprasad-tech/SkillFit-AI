"""create knowledge chunks table

Revision ID: c1a2b3d4e5f6
Revises:
Create Date: 2026-09-24
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql


# ==========================================================
# ALEMBIC REVISION IDENTIFIERS
# ==========================================================

revision: str = "c1a2b3d4e5f6"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ==========================================================
# UPGRADE
# ==========================================================

def upgrade() -> None:
    # ------------------------------------------------------
    # Enable PostgreSQL pgvector extension.
    #
    # IF NOT EXISTS makes this safe because the extension
    # has already been enabled manually in the database.
    # ------------------------------------------------------

    op.execute(
        "CREATE EXTENSION IF NOT EXISTS vector"
    )

    # ------------------------------------------------------
    # Knowledge Chunks Table
    # ------------------------------------------------------

    op.create_table(
        "knowledge_chunks",

        # --------------------------------------------------
        # PRIMARY KEY
        # --------------------------------------------------

        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),

        # --------------------------------------------------
        # COLLECTION
        # --------------------------------------------------

        sa.Column(
            "collection",
            sa.String(length=100),
            nullable=False,
        ),

        # --------------------------------------------------
        # ORIGINAL DOCUMENT IDENTIFIER
        # --------------------------------------------------

        sa.Column(
            "document_id",
            sa.String(length=255),
            nullable=False,
        ),

        # --------------------------------------------------
        # SOURCE PATH
        # --------------------------------------------------

        sa.Column(
            "source_path",
            sa.Text(),
            nullable=True,
        ),

        # --------------------------------------------------
        # DOCUMENT TITLE
        # --------------------------------------------------

        sa.Column(
            "title",
            sa.String(length=500),
            nullable=True,
        ),

        # --------------------------------------------------
        # CHUNK CONTENT
        # --------------------------------------------------

        sa.Column(
            "content",
            sa.Text(),
            nullable=False,
        ),

        # --------------------------------------------------
        # CHUNK INDEX
        # --------------------------------------------------

        sa.Column(
            "chunk_index",
            sa.Integer(),
            nullable=False,
        ),

        # --------------------------------------------------
        # CONTENT HASH
        # --------------------------------------------------

        sa.Column(
            "content_hash",
            sa.String(length=64),
            nullable=False,
        ),

        # --------------------------------------------------
        # EMBEDDING
        #
        # Dimension intentionally left unspecified for now.
        # We will lock the dimension when the embedding model
        # is finalized.
        # --------------------------------------------------

        sa.Column(
            "embedding",
            Vector(),
            nullable=True,
        ),

        # --------------------------------------------------
        # RAG METADATA
        # --------------------------------------------------

        sa.Column(
            "role",
            sa.String(length=150),
            nullable=True,
        ),

        sa.Column(
            "seniority",
            sa.String(length=100),
            nullable=True,
        ),

        sa.Column(
            "technology",
            sa.String(length=150),
            nullable=True,
        ),

        sa.Column(
            "question_type",
            sa.String(length=100),
            nullable=True,
        ),

        sa.Column(
            "language",
            sa.String(length=50),
            nullable=True,
        ),

        sa.Column(
            "source",
            sa.String(length=255),
            nullable=True,
        ),

        # --------------------------------------------------
        # FRESHNESS
        # --------------------------------------------------

        sa.Column(
            "freshness_at",
            sa.DateTime(),
            nullable=True,
        ),

        # --------------------------------------------------
        # EXTRA METADATA
        # --------------------------------------------------

        sa.Column(
            "metadata",
            sa.JSON(),
            nullable=False,
        ),

        # --------------------------------------------------
        # TIMESTAMPS
        # --------------------------------------------------

        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
        ),
    )

    # ======================================================
    # SINGLE-COLUMN INDEXES
    # ======================================================

    op.create_index(
        "ix_knowledge_chunks_collection",
        "knowledge_chunks",
        ["collection"],
    )

    op.create_index(
        "ix_knowledge_chunks_document_id",
        "knowledge_chunks",
        ["document_id"],
    )

    op.create_index(
        "ix_knowledge_chunks_content_hash",
        "knowledge_chunks",
        ["content_hash"],
    )

    op.create_index(
        "ix_knowledge_chunks_role",
        "knowledge_chunks",
        ["role"],
    )

    op.create_index(
        "ix_knowledge_chunks_seniority",
        "knowledge_chunks",
        ["seniority"],
    )

    op.create_index(
        "ix_knowledge_chunks_technology",
        "knowledge_chunks",
        ["technology"],
    )

    op.create_index(
        "ix_knowledge_chunks_question_type",
        "knowledge_chunks",
        ["question_type"],
    )

    op.create_index(
        "ix_knowledge_chunks_language",
        "knowledge_chunks",
        ["language"],
    )

    op.create_index(
        "ix_knowledge_chunks_source",
        "knowledge_chunks",
        ["source"],
    )

    # ======================================================
    # COMPOSITE INDEXES
    # ======================================================

    op.create_index(
        "ix_knowledge_chunks_collection_document_chunk",
        "knowledge_chunks",
        [
            "collection",
            "document_id",
            "chunk_index",
        ],
    )

    op.create_index(
        "ix_knowledge_chunks_role_seniority",
        "knowledge_chunks",
        [
            "role",
            "seniority",
        ],
    )

    op.create_index(
        "ix_knowledge_chunks_technology_question_type",
        "knowledge_chunks",
        [
            "technology",
            "question_type",
        ],
    )


# ==========================================================
# DOWNGRADE
# ==========================================================

def downgrade() -> None:
    # ------------------------------------------------------
    # Drop indexes first
    # ------------------------------------------------------

    op.drop_index(
        "ix_knowledge_chunks_technology_question_type",
        table_name="knowledge_chunks",
    )

    op.drop_index(
        "ix_knowledge_chunks_role_seniority",
        table_name="knowledge_chunks",
    )

    op.drop_index(
        "ix_knowledge_chunks_collection_document_chunk",
        table_name="knowledge_chunks",
    )

    op.drop_index(
        "ix_knowledge_chunks_source",
        table_name="knowledge_chunks",
    )

    op.drop_index(
        "ix_knowledge_chunks_language",
        table_name="knowledge_chunks",
    )

    op.drop_index(
        "ix_knowledge_chunks_question_type",
        table_name="knowledge_chunks",
    )

    op.drop_index(
        "ix_knowledge_chunks_technology",
        table_name="knowledge_chunks",
    )

    op.drop_index(
        "ix_knowledge_chunks_seniority",
        table_name="knowledge_chunks",
    )

    op.drop_index(
        "ix_knowledge_chunks_role",
        table_name="knowledge_chunks",
    )

    op.drop_index(
        "ix_knowledge_chunks_content_hash",
        table_name="knowledge_chunks",
    )

    op.drop_index(
        "ix_knowledge_chunks_document_id",
        table_name="knowledge_chunks",
    )

    op.drop_index(
        "ix_knowledge_chunks_collection",
        table_name="knowledge_chunks",
    )

    # ------------------------------------------------------
    # Drop table
    # ------------------------------------------------------

    op.drop_table("knowledge_chunks")

    # ------------------------------------------------------
    # Keep the pgvector extension installed.
    #
    # It is database infrastructure and may be required by
    # future RAG/vector tables.
    # ------------------------------------------------------