from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


FRONT_MATTER_FIELDS = {
    "title",
    "role",
    "seniority",
    "technology",
    "question_type",
    "language",
    "source",
    "freshness_at",
}


@dataclass(slots=True)
class ParsedDocument:
    """
    Result of parsing a knowledge document.

    content:
        Actual document content without YAML front matter.

    metadata:
        Metadata extracted from YAML front matter.
    """

    content: str
    metadata: dict[str, Any]


def _parse_scalar(value: str) -> Any:
    """
    Parse a simple YAML scalar value.

    This intentionally supports the simple scalar metadata
    used by SkillFit AI knowledge documents.
    """

    value = value.strip()

    if not value:
        return ""

    # Remove matching single or double quotes.
    if (
        len(value) >= 2
        and value[0] == value[-1]
        and value[0] in {"'", '"'}
    ):
        return value[1:-1]

    lowered = value.lower()

    if lowered == "null":
        return None

    if lowered == "true":
        return True

    if lowered == "false":
        return False

    return value


def _parse_front_matter_block(
    block: str,
) -> dict[str, Any]:
    """
    Parse simple key:value YAML front matter.
    """

    metadata: dict[str, Any] = {}

    for raw_line in block.splitlines():
        line = raw_line.strip()

        if not line:
            continue

        # Ignore YAML comments.
        if line.startswith("#"):
            continue

        if ":" not in line:
            continue

        key, value = line.split(":", 1)

        key = key.strip()
        value = value.strip()

        if key not in FRONT_MATTER_FIELDS:
            continue

        metadata[key] = _parse_scalar(value)

    return metadata


def parse_front_matter(
    content: str,
) -> ParsedDocument:
    """
    Extract YAML front matter from a document.

    Expected format:

    ---
    title: Python Functions
    role: software_engineer
    seniority: junior
    technology: python
    question_type: technical
    language: en
    source: internal
    freshness_at: 2026-09-25
    ---

    # Python Functions

    Actual knowledge content...

    If no valid front matter is present, the original
    content is returned unchanged.
    """

    if not content:
        return ParsedDocument(
            content="",
            metadata={},
        )

    normalized = content.lstrip()

    if not normalized.startswith("---"):
        return ParsedDocument(
            content=content,
            metadata={},
        )

    lines = normalized.splitlines()

    # The first line must be the opening delimiter.
    if not lines or lines[0].strip() != "---":
        return ParsedDocument(
            content=content,
            metadata={},
        )

    closing_index: int | None = None

    for index in range(1, len(lines)):
        if lines[index].strip() in {"---", "..."}:
            closing_index = index
            break

    # No closing delimiter means this is not valid front matter.
    if closing_index is None:
        return ParsedDocument(
            content=content,
            metadata={},
        )

    front_matter_text = "\n".join(
        lines[1:closing_index]
    )

    document_content = "\n".join(
        lines[closing_index + 1:]
    ).lstrip()

    metadata = _parse_front_matter_block(
        front_matter_text
    )

    # Convert freshness_at to ISO-compatible text.
    freshness = metadata.get("freshness_at")

    if isinstance(freshness, datetime):
        metadata["freshness_at"] = freshness.isoformat()

    return ParsedDocument(
        content=document_content,
        metadata=metadata,
    )


def merge_metadata(
    base_metadata: dict[str, Any],
    front_matter_metadata: dict[str, Any],
) -> dict[str, Any]:
    """
    Merge front-matter metadata into existing metadata.

    Front matter takes priority over automatically generated
    metadata because it represents the document author's
    explicit metadata.
    """

    merged = dict(base_metadata)
    merged.update(front_matter_metadata)

    return merged