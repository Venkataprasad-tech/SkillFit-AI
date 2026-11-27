from __future__ import annotations

from dataclasses import dataclass

from app.ai.rag.reranker import RerankedResult


# ============================================================
# CITATION MODEL
# ============================================================

@dataclass(slots=True)
class Citation:
    """
    Citation information for a retrieved knowledge chunk.
    """

    citation_id: str

    document_id: str
    source_path: str

    title: str | None
    chunk_index: int

    score: float

    content_preview: str


# ============================================================
# CITATION BUILDER
# ============================================================

def build_citations(
    results: list[RerankedResult],
    *,
    preview_length: int = 200,
) -> list[Citation]:
    """
    Build citations from reranked RAG results.
    """

    if preview_length <= 0:
        raise ValueError(
            "preview_length must be greater than zero."
        )

    citations: list[Citation] = []

    for index, item in enumerate(
        results,
        start=1,
    ):
        chunk = item.result.chunk

        content_preview = (
            chunk.content
            .strip()
            .replace("\n", " ")
        )

        if len(content_preview) > preview_length:
            content_preview = (
                content_preview[:preview_length]
                + "..."
            )

        citations.append(
            Citation(
                citation_id=f"RAG-{index}",
                document_id=chunk.document_id,
                source_path=chunk.source_path,
                title=chunk.title,
                chunk_index=chunk.chunk_index,
                score=item.final_score,
                content_preview=content_preview,
            )
        )

    return citations