"""
SkillFit AI - RAG Embeddings

Responsible for converting document text into dense vector
embeddings for semantic search.

Embedding model:
    sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

Embedding dimension:
    384
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Sequence

import numpy as np
from sentence_transformers import SentenceTransformer

from app.ai.rag.chunking import DocumentChunk


DEFAULT_MODEL_NAME = (
    "sentence-transformers/"
    "paraphrase-multilingual-MiniLM-L12-v2"
)

DEFAULT_BATCH_SIZE = 32
EXPECTED_EMBEDDING_DIMENSION = 384


class EmbeddingError(Exception):
    """Raised when embedding generation fails."""


@dataclass
class EmbeddedChunk:
    """
    Represents a document chunk together with its embedding.
    """

    content: str
    embedding: list[float]
    chunk_index: int
    source_path: str
    metadata: dict[str, Any] = field(default_factory=dict)


class EmbeddingService:
    """
    Service responsible for generating text embeddings.
    """

    def __init__(
        self,
        model_name: str | None = None,
        batch_size: int = DEFAULT_BATCH_SIZE,
    ) -> None:

        if batch_size <= 0:
            raise ValueError(
                "batch_size must be greater than zero."
            )

        self.model_name = (
            model_name
            or os.getenv(
                "EMBEDDING_MODEL_NAME",
                DEFAULT_MODEL_NAME,
            )
        )

        self.batch_size = batch_size
        self._model: SentenceTransformer | None = None

    @property
    def model(self) -> SentenceTransformer:
        """
        Load and cache the SentenceTransformer model.
        """

        if self._model is None:
            try:
                self._model = SentenceTransformer(
                    self.model_name
                )
            except Exception as error:
                raise EmbeddingError(
                    f"Unable to load embedding model: "
                    f"{self.model_name}"
                ) from error

        return self._model

    @property
    def dimension(self) -> int:
        """
        Return the embedding dimension.
        """

        dimension = self.model.get_embedding_dimension()

        if dimension is None:
            raise EmbeddingError(
                "Embedding model did not provide an output dimension."
            )

        return int(dimension)

    def _validate_dimension(
        self,
        embeddings: np.ndarray,
    ) -> None:
        """
        Validate embedding dimensions.
        """

        if embeddings.ndim != 2:
            raise EmbeddingError(
                f"Expected a 2D embedding matrix, "
                f"received shape {embeddings.shape}."
            )

        actual_dimension = embeddings.shape[1]

        if actual_dimension != EXPECTED_EMBEDDING_DIMENSION:
            raise EmbeddingError(
                "Unexpected embedding dimension. "
                f"Expected {EXPECTED_EMBEDDING_DIMENSION}, "
                f"received {actual_dimension}."
            )

    def embed_text(
        self,
        text: str,
    ) -> list[float]:
        """
        Generate one normalized embedding vector.
        """

        if not isinstance(text, str):
            raise TypeError(
                "text must be a string."
            )

        if not text.strip():
            raise ValueError(
                "text cannot be empty."
            )

        try:
            embedding = self.model.encode(
                text,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )

        except Exception as error:
            raise EmbeddingError(
                "Failed to generate text embedding."
            ) from error

        embedding = np.asarray(
            embedding,
            dtype=np.float32,
        )

        if embedding.ndim != 1:
            raise EmbeddingError(
                f"Expected a 1D embedding vector, "
                f"received shape {embedding.shape}."
            )

        if len(embedding) != EXPECTED_EMBEDDING_DIMENSION:
            raise EmbeddingError(
                "Unexpected embedding dimension. "
                f"Expected {EXPECTED_EMBEDDING_DIMENSION}, "
                f"received {len(embedding)}."
            )

        return embedding.tolist()

    def embed_texts(
        self,
        texts: Sequence[str],
    ) -> list[list[float]]:
        """
        Generate normalized embeddings for multiple texts.
        """

        if not texts:
            return []

        normalized_texts = [
            text.strip()
            for text in texts
        ]

        if any(
            not text
            for text in normalized_texts
        ):
            raise ValueError(
                "texts cannot contain empty strings."
            )

        try:
            embeddings = self.model.encode(
                normalized_texts,
                batch_size=self.batch_size,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )

        except Exception as error:
            raise EmbeddingError(
                "Failed to generate text embeddings."
            ) from error

        embeddings = np.asarray(
            embeddings,
            dtype=np.float32,
        )

        self._validate_dimension(embeddings)

        if embeddings.shape[0] != len(
            normalized_texts
        ):
            raise EmbeddingError(
                "Number of embeddings does not match "
                "number of input texts."
            )

        return embeddings.tolist()

    def embed_chunks(
        self,
        chunks: Sequence[DocumentChunk],
    ) -> list[EmbeddedChunk]:
        """
        Generate embeddings for DocumentChunk objects.

        The chunk content becomes the embedding input while
        source path, chunk index, and metadata are preserved.
        """

        if not chunks:
            return []

        for chunk in chunks:
            if not isinstance(
                chunk,
                DocumentChunk,
            ):
                raise TypeError(
                    "embed_chunks expects DocumentChunk objects."
                )

            if not chunk.content.strip():
                raise ValueError(
                    f"Chunk {chunk.chunk_index} "
                    "contains empty content."
                )

        texts = [
            chunk.content
            for chunk in chunks
        ]

        embeddings = self.embed_texts(texts)

        embedded_chunks: list[EmbeddedChunk] = []

        for chunk, embedding in zip(
            chunks,
            embeddings,
        ):
            embedded_chunks.append(
                EmbeddedChunk(
                    content=chunk.content,
                    embedding=embedding,
                    chunk_index=chunk.chunk_index,
                    source_path=chunk.source_path,
                    metadata=dict(chunk.metadata),
                )
            )

        return embedded_chunks


def get_embedding_service() -> EmbeddingService:
    """
    Return a configured embedding service.
    """

    return EmbeddingService()