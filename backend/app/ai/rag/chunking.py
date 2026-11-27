"""
SkillFit AI - RAG Chunking

Responsible for splitting loaded documents into smaller,
overlapping chunks suitable for embedding and retrieval.

Chunking strategy:
- Preserve Markdown heading context.
- Treat H2-H6 headings as section boundaries.
- Keep H1 as document-title context.
- Split large sections on word boundaries.
- Maintain configurable word overlap.
- Preserve document metadata.
"""

from dataclasses import dataclass, field
import re
from typing import Any

from app.ai.rag.loaders import LoadedDocument


@dataclass
class DocumentChunk:
    """
    Represents one chunk extracted from a loaded document.
    """

    content: str
    chunk_index: int
    source_path: str
    metadata: dict[str, Any] = field(default_factory=dict)


class ChunkingError(Exception):
    """Raised when document chunking fails."""


class DocumentChunker:
    """
    Splits loaded documents into section-aware chunks.
    """

    HEADING_PATTERN = re.compile(
        r"^(#{1,6})\s+(.+?)\s*$"
    )

    def __init__(
        self,
        chunk_size: int = 1200,
        chunk_overlap: int = 200,
    ) -> None:
        if chunk_size <= 0:
            raise ValueError(
                "chunk_size must be greater than zero."
            )

        if chunk_overlap < 0:
            raise ValueError(
                "chunk_overlap cannot be negative."
            )

        if chunk_overlap >= chunk_size:
            raise ValueError(
                "chunk_overlap must be smaller than chunk_size."
            )

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def _normalize_text(self, text: str) -> str:
        """
        Normalize whitespace while preserving meaning.
        """

        return " ".join(text.split())

    def _extract_heading(
        self,
        paragraph: str,
    ) -> tuple[int, str] | None:
        """
        Detect a Markdown heading.

        Returns:
            (heading_level, heading_text)
            or None when the paragraph is not a heading.
        """

        match = self.HEADING_PATTERN.match(
            paragraph.strip()
        )

        if not match:
            return None

        return (
            len(match.group(1)),
            match.group(2).strip(),
        )

    def _build_section_context(
        self,
        document_title: str | None,
        headings: dict[int, str],
    ) -> dict[str, Any]:
        """
        Build the current document/section context.
        """

        ordered_headings = [
            (level, title)
            for level, title in sorted(headings.items())
        ]

        section = (
            ordered_headings[-1][1]
            if ordered_headings
            else document_title
        )

        section_path_parts: list[str] = []

        if document_title:
            section_path_parts.append(
                document_title
            )

        section_path_parts.extend(
            title
            for _, title in ordered_headings
        )

        return {
            "document_title": document_title,
            "section": section,
            "section_path": " > ".join(
                section_path_parts
            ),
            "headings": ordered_headings,
        }

    def _build_prefix(
        self,
        context: dict[str, Any],
    ) -> str:
        """
        Build Markdown heading context to prepend
        to each chunk.
        """

        prefix_lines: list[str] = []

        document_title = context.get(
            "document_title"
        )

        if document_title:
            prefix_lines.append(
                f"# {document_title}"
            )

        for level, title in context.get(
            "headings",
            [],
        ):
            prefix_lines.append(
                f"{'#' * level} {title}"
            )

        return "\n\n".join(prefix_lines)

    def _get_overlap_words(
        self,
        words: list[str],
    ) -> list[str]:
        """
        Return trailing words whose combined length is
        within the configured overlap.
        """

        if not words or self.chunk_overlap == 0:
            return []

        selected: list[str] = []
        total_length = 0

        for word in reversed(words):
            additional_length = (
                len(word)
                if not selected
                else len(word) + 1
            )

            if (
                total_length + additional_length
                > self.chunk_overlap
            ):
                break

            selected.insert(0, word)
            total_length += additional_length

        return selected

    def _split_body_text(
        self,
        text: str,
        max_body_size: int,
    ) -> list[str]:
        """
        Split section body text on word boundaries.

        A word longer than max_body_size is kept intact
        rather than cutting it in the middle.
        """

        words = text.split()

        if not words:
            return []

        chunks: list[str] = []

        start = 0

        while start < len(words):
            current_words: list[str] = []
            current_length = 0
            index = start

            while index < len(words):
                word = words[index]

                additional_length = (
                    len(word)
                    if not current_words
                    else len(word) + 1
                )

                if (
                    current_words
                    and current_length
                    + additional_length
                    > max_body_size
                ):
                    break

                current_words.append(word)
                current_length += additional_length
                index += 1

                if (
                    len(word) > max_body_size
                    and len(current_words) == 1
                ):
                    break

            chunk_text = " ".join(
                current_words
            ).strip()

            if chunk_text:
                chunks.append(chunk_text)

            if index >= len(words):
                break

            overlap_words = self._get_overlap_words(
                current_words
            )

            next_start = (
                index - len(overlap_words)
            )

            if next_start <= start:
                next_start = index

            start = next_start

        return chunks

    def _create_chunks_for_section(
        self,
        body_text: str,
        context: dict[str, Any],
        source_path: str,
        base_metadata: dict[str, Any],
        starting_index: int,
    ) -> list[DocumentChunk]:
        """
        Create chunks for one logical document section.
        """

        prefix = self._build_prefix(context)

        if prefix:
            available_body_size = (
                self.chunk_size
                - len(prefix)
                - 2
            )
        else:
            available_body_size = self.chunk_size

        available_body_size = max(
            available_body_size,
            1,
        )

        body_chunks = self._split_body_text(
            text=body_text,
            max_body_size=available_body_size,
        )

        result: list[DocumentChunk] = []

        for offset, body_chunk in enumerate(
            body_chunks
        ):
            if prefix:
                content = (
                    f"{prefix}\n\n{body_chunk}"
                )
            else:
                content = body_chunk

            metadata = dict(base_metadata)

            metadata["chunk_index"] = (
                starting_index + offset
            )

            if context.get("document_title"):
                metadata["document_title"] = (
                    context["document_title"]
                )

            if context.get("section"):
                metadata["section"] = (
                    context["section"]
                )

            if context.get("section_path"):
                metadata["section_path"] = (
                    context["section_path"]
                )

            result.append(
                DocumentChunk(
                    content=content.strip(),
                    chunk_index=(
                        starting_index + offset
                    ),
                    source_path=source_path,
                    metadata=metadata,
                )
            )

        return result

    def chunk_document(
        self,
        document: LoadedDocument,
    ) -> list[DocumentChunk]:
        """
        Split a document into section-aware chunks.
        """

        if (
            not document.content
            or not document.content.strip()
        ):
            return []

        paragraphs = [
            paragraph.strip()
            for paragraph in document.content.split(
                "\n\n"
            )
            if paragraph.strip()
        ]

        sections: list[
            tuple[str, dict[str, Any]]
        ] = []

        document_title: str | None = None
        headings: dict[int, str] = {}
        current_body: list[str] = []

        def flush_current_section() -> None:
            """
            Store the current body as one logical section.
            """

            nonlocal current_body

            if not current_body:
                return

            context = self._build_section_context(
                document_title=document_title,
                headings=headings,
            )

            body_text = "\n\n".join(
                current_body
            ).strip()

            if body_text:
                sections.append(
                    (
                        body_text,
                        context,
                    )
                )

            current_body = []

        for paragraph in paragraphs:
            heading = self._extract_heading(
                paragraph
            )

            if heading:
                level, title = heading

                if level == 1:
                    # H1 is document-level context.
                    flush_current_section()

                    document_title = title

                    # Reset section hierarchy.
                    headings = {}

                else:
                    # H2-H6 starts a new logical section.
                    flush_current_section()

                    headings = {
                        existing_level: existing_title
                        for existing_level, existing_title
                        in headings.items()
                        if existing_level < level
                    }

                    headings[level] = title

                continue

            current_body.append(
                self._normalize_text(paragraph)
            )

        flush_current_section()

        chunks: list[DocumentChunk] = []

        for body_text, context in sections:
            section_chunks = (
                self._create_chunks_for_section(
                    body_text=body_text,
                    context=context,
                    source_path=document.source_path,
                    base_metadata=document.metadata,
                    starting_index=len(chunks),
                )
            )

            chunks.extend(section_chunks)

        return chunks


def get_chunker(
    chunk_size: int = 1200,
    chunk_overlap: int = 200,
) -> DocumentChunker:
    """
    Return a configured DocumentChunker.
    """

    return DocumentChunker(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )