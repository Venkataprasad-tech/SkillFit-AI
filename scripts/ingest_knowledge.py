from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

BACKEND_DIR = PROJECT_ROOT / "backend"
KNOWLEDGE_DIR = PROJECT_ROOT / "knowledge"


# ============================================================
# PYTHON PATH / ENVIRONMENT
# ============================================================

os.chdir(BACKEND_DIR)

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


# ============================================================
# APPLICATION IMPORTS
# ============================================================

from app.ai.rag.chunking import get_chunker
from app.ai.rag.embeddings import get_embedding_service
from app.ai.rag.loaders import (
    LoadedDocument,
    get_loader,
)
from app.ai.rag.vector_store import get_vector_store
from app.core.database import AsyncSessionLocal
from app.ingestion.metadata import (
    merge_metadata,
    parse_front_matter,
)


# ============================================================
# CONFIGURATION
# ============================================================

DEFAULT_CHUNK_SIZE = 1200
DEFAULT_CHUNK_OVERLAP = 200

SUPPORTED_EXTENSIONS = {
    ".md",
    ".txt",
    ".pdf",
    ".docx",
    ".html",
    ".htm",
    ".xlsx",
    ".pptx",
}

EXCLUDED_FILES = {
    "README.md",
}


# ============================================================
# DOCUMENT DISCOVERY
# ============================================================

def discover_documents() -> list[Path]:
    """
    Discover supported knowledge documents.

    README.md is excluded because it contains repository/
    knowledge-management instructions rather than knowledge
    intended for RAG retrieval.
    """

    if not KNOWLEDGE_DIR.exists():
        raise FileNotFoundError(
            f"Knowledge directory not found: {KNOWLEDGE_DIR}"
        )

    documents: list[Path] = []

    for path in KNOWLEDGE_DIR.rglob("*"):

        if not path.is_file():
            continue

        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        if path.name in EXCLUDED_FILES:
            continue

        if path.stat().st_size == 0:
            print(
                "Skipping empty file:",
                path.relative_to(KNOWLEDGE_DIR),
            )
            continue

        documents.append(path)

    return sorted(documents)


# ============================================================
# DOCUMENT ID
# ============================================================

def build_document_id(path: Path) -> str:
    """
    Build a stable document ID relative to knowledge/.
    """

    return path.relative_to(
        KNOWLEDGE_DIR
    ).as_posix()


# ============================================================
# COLLECTION
# ============================================================

def build_collection(path: Path) -> str:
    """
    Build the top-level knowledge collection.

    Example:

        knowledge/technical/python/functions.md

    becomes:

        technical
    """

    relative_path = path.relative_to(
        KNOWLEDGE_DIR
    )

    parts = relative_path.parts

    if not parts:
        return "knowledge"

    return parts[0]


# ============================================================
# PATH-BASED METADATA
# ============================================================

def build_metadata(path: Path) -> dict:
    """
    Build metadata inferred from the knowledge directory path.

    Explicit YAML front matter will later override these
    values when present.
    """

    relative_path = path.relative_to(
        KNOWLEDGE_DIR
    )

    parts = relative_path.parts

    top_level = parts[0] if parts else ""

    metadata = {
        "source": "knowledge",
        "file_name": path.name,
        "file_extension": path.suffix.lower(),
        "relative_path": relative_path.as_posix(),
    }

    # --------------------------------------------------------
    # technical/
    # --------------------------------------------------------

    if top_level == "technical":

        metadata["knowledge_type"] = "technical"

        if len(parts) >= 2:
            metadata["technology"] = parts[1]

    # --------------------------------------------------------
    # behavioral/
    # --------------------------------------------------------

    elif top_level == "behavioral":

        metadata["knowledge_type"] = "behavioral"

        if len(parts) >= 2:
            metadata["behavioral_area"] = parts[1]

    # --------------------------------------------------------
    # roles/
    # --------------------------------------------------------

    elif top_level == "roles":

        metadata["knowledge_type"] = "role"

        if len(parts) >= 2:
            metadata["role_category"] = parts[1]

    # --------------------------------------------------------
    # resume_reference/
    # --------------------------------------------------------

    elif top_level == "resume_reference":

        metadata["knowledge_type"] = "resume_reference"

        if len(parts) >= 2:
            metadata["role"] = parts[1]

    # --------------------------------------------------------
    # interview_rubrics/
    # --------------------------------------------------------

    elif top_level == "interview_rubrics":

        metadata["knowledge_type"] = "interview_rubric"

        if len(parts) >= 2:
            metadata["rubric_type"] = parts[1]

    # --------------------------------------------------------
    # industry_research/
    # --------------------------------------------------------

    elif top_level == "industry_research":

        metadata["knowledge_type"] = "industry_research"

        if len(parts) >= 2:
            metadata["research_type"] = parts[1]

    return metadata


# ============================================================
# DOCUMENT INGESTION
# ============================================================

async def ingest_document(
    path: Path,
) -> dict:

    document_id = build_document_id(path)

    collection = build_collection(path)

    path_metadata = build_metadata(path)

    print()
    print("=" * 70)
    print("INGESTING:", document_id)
    print("=" * 70)

    # --------------------------------------------------------
    # 1. LOAD DOCUMENT
    # --------------------------------------------------------

    loader = get_loader()

    loaded_document = loader.load(path)

    print(
        "Loaded characters:",
        len(loaded_document.content),
    )

    # --------------------------------------------------------
    # 2. PARSE YAML FRONT MATTER
    # --------------------------------------------------------

    parsed_document = parse_front_matter(
        loaded_document.content
    )

    # Merge automatic path metadata with explicit
    # YAML metadata.
    merged_metadata = merge_metadata(
        path_metadata,
        parsed_document.metadata,
    )

    # --------------------------------------------------------
    # 3. CREATE CLEAN DOCUMENT
    # --------------------------------------------------------

    document = LoadedDocument(
        content=parsed_document.content,
        source_path=loaded_document.source_path,
        metadata=merged_metadata,
    )

    print(
        "Clean characters:",
        len(document.content),
    )

    if parsed_document.metadata:
        print(
            "Front matter detected:",
            parsed_document.metadata,
        )
    else:
        print("Front matter detected: No")

    # --------------------------------------------------------
    # 4. EMPTY CONTENT CHECK
    # --------------------------------------------------------

    if not document.content.strip():

        print(
            "Skipping document because extracted content "
            "is empty."
        )

        return {
            "document": document_id,
            "stored": 0,
        }

    # --------------------------------------------------------
    # 5. CHUNK DOCUMENT
    # --------------------------------------------------------

    chunker = get_chunker(
        chunk_size=DEFAULT_CHUNK_SIZE,
        chunk_overlap=DEFAULT_CHUNK_OVERLAP,
    )

    chunks = chunker.chunk_document(
        document
    )

    print(
        "Chunks created:",
        len(chunks),
    )

    if not chunks:

        print(
            "Skipping document because no chunks "
            "were created."
        )

        return {
            "document": document_id,
            "stored": 0,
        }

    # --------------------------------------------------------
    # 6. GENERATE EMBEDDINGS
    # --------------------------------------------------------

    embedding_service = (
        get_embedding_service()
    )

    embedded_chunks = (
        embedding_service.embed_chunks(
            chunks
        )
    )

    print(
        "Embeddings created:",
        len(embedded_chunks),
    )

    # --------------------------------------------------------
    # 7. SAVE TO POSTGRESQL / PGVECTOR
    # --------------------------------------------------------

    async with AsyncSessionLocal() as session:

        vector_store = get_vector_store(
            session
        )

        stored_chunks = (
            await vector_store.save_embedded_chunks(
                embedded_chunks,
                collection=collection,
                document_id=document_id,
                title=(
                    merged_metadata.get(
                        "title"
                    )
                    or path.stem
                ),
            )
        )

        stored_count = len(stored_chunks)

    print(
        "Stored chunks:",
        stored_count,
    )

    print(
        "Document ingestion complete."
    )

    return {
        "document": document_id,
        "stored": stored_count,
    }


# ============================================================
# MAIN INGESTION PIPELINE
# ============================================================

async def main() -> None:

    print()
    print("=" * 70)
    print("SKILLFIT AI — KNOWLEDGE INGESTION")
    print("=" * 70)

    print()
    print(
        "Project root:",
        PROJECT_ROOT,
    )

    print(
        "Backend dir:",
        BACKEND_DIR,
    )

    print(
        "Knowledge dir:",
        KNOWLEDGE_DIR,
    )

    # --------------------------------------------------------
    # DISCOVER DOCUMENTS
    # --------------------------------------------------------

    documents = discover_documents()

    print()
    print(
        "Documents found:",
        len(documents),
    )

    if not documents:

        print()
        print(
            "No knowledge documents found."
        )

        return

    # --------------------------------------------------------
    # INGEST DOCUMENTS
    # --------------------------------------------------------

    total_stored = 0
    successful_documents = 0
    skipped_documents = 0

    for document_path in documents:

        try:

            result = await ingest_document(
                document_path
            )

            stored = int(
                result["stored"]
            )

            total_stored += stored

            if stored > 0:
                successful_documents += 1
            else:
                skipped_documents += 1

        except Exception as error:

            skipped_documents += 1

            print()
            print(
                "ERROR while ingesting:",
                document_path.relative_to(
                    KNOWLEDGE_DIR
                ),
            )

            print(
                "Error:",
                error,
            )

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    print()
    print("=" * 70)
    print("INGESTION SUMMARY")
    print("=" * 70)

    print(
        "Documents discovered :",
        len(documents),
    )

    print(
        "Documents ingested   :",
        successful_documents,
    )

    print(
        "Documents skipped    :",
        skipped_documents,
    )

    print(
        "Stored chunks        :",
        total_stored,
    )

    print()
    print(
        "Knowledge ingestion finished successfully."
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    asyncio.run(main())