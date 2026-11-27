from __future__ import annotations

from dataclasses import dataclass
import re

from app.ai.rag.vector_store import SearchResult


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_VECTOR_WEIGHT = 0.80
DEFAULT_LEXICAL_WEIGHT = 0.20


# ============================================================
# DATA MODEL
# ============================================================

@dataclass(slots=True)
class RerankedResult:
    """
    A search result after reranking.
    """

    result: SearchResult
    lexical_score: float
    final_score: float


# ============================================================
# RERANKER
# ============================================================

class Reranker:
    """
    Lightweight reranker for retrieved knowledge chunks.

    The initial retrieval score comes from pgvector
    semantic similarity.

    A lexical relevance score is then calculated from
    overlapping query terms.

    Final score:

        vector_score * vector_weight
        +
        lexical_score * lexical_weight
    """

    def __init__(
        self,
        *,
        vector_weight: float = DEFAULT_VECTOR_WEIGHT,
        lexical_weight: float = DEFAULT_LEXICAL_WEIGHT,
    ) -> None:

        if vector_weight < 0:
            raise ValueError(
                "vector_weight cannot be negative."
            )

        if lexical_weight < 0:
            raise ValueError(
                "lexical_weight cannot be negative."
            )

        total_weight = (
            vector_weight
            + lexical_weight
        )

        if total_weight <= 0:
            raise ValueError(
                "At least one reranking weight must be greater than zero."
            )

        self.vector_weight = (
            vector_weight / total_weight
        )

        self.lexical_weight = (
            lexical_weight / total_weight
        )

    # --------------------------------------------------------
    # TOKENIZATION
    # --------------------------------------------------------

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        """
        Convert text into normalized word tokens.
        """

        tokens = re.findall(
            r"[a-zA-Z0-9_+#.-]+",
            text.lower(),
        )

        return {
            token
            for token in tokens
            if len(token) > 1
        }

    # --------------------------------------------------------
    # LEXICAL SCORE
    # --------------------------------------------------------

    def _lexical_score(
        self,
        query: str,
        content: str,
    ) -> float:
        """
        Calculate normalized token overlap.
        """

        query_tokens = self._tokenize(
            query
        )

        content_tokens = self._tokenize(
            content
        )

        if not query_tokens:
            return 0.0

        overlap = (
            query_tokens
            & content_tokens
        )

        return (
            len(overlap)
            / len(query_tokens)
        )

    # --------------------------------------------------------
    # RERANK
    # --------------------------------------------------------

    def rerank(
        self,
        query: str,
        results: list[SearchResult],
    ) -> list[RerankedResult]:
        """
        Rerank retrieved results.
        """

        if not query.strip():
            return []

        if not results:
            return []

        reranked: list[RerankedResult] = []

        for result in results:

            lexical_score = (
                self._lexical_score(
                    query,
                    result.chunk.content,
                )
            )

            final_score = (
                result.score
                * self.vector_weight
                +
                lexical_score
                * self.lexical_weight
            )

            reranked.append(
                RerankedResult(
                    result=result,
                    lexical_score=lexical_score,
                    final_score=final_score,
                )
            )

        reranked.sort(
            key=lambda item: item.final_score,
            reverse=True,
        )

        return reranked


# ============================================================
# FACTORY
# ============================================================

def get_reranker() -> Reranker:
    """
    Return the default Reranker.
    """

    return Reranker()