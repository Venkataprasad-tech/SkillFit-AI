"""
SkillFit AI - RAG Document Loaders

This module is the RAG-level entry point for loading documents.

Responsibilities:
- Represent loaded documents consistently.
- Validate supported document types.
- Select the appropriate parser.
- Convert parser output into LoadedDocument.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.ingestion.parsers.html_parser import HTMLDocumentParser
from app.ingestion.parsers.office_parser import OfficeParser
from app.ingestion.parsers.pdf_parser import PDFParser
from app.ingestion.parsers.presentation_parser import PresentationParser
from app.ingestion.parsers.spreadsheet_parser import SpreadsheetParser
from app.ingestion.parsers.text_parser import TextParser


@dataclass
class LoadedDocument:
    """
    Standard representation of a loaded document.
    """

    content: str
    source_path: str
    metadata: dict[str, Any] = field(default_factory=dict)


class DocumentLoadError(Exception):
    """Raised when a document cannot be loaded."""


class DocumentLoader:
    """
    RAG-level document loader.

    Format-specific parsing is delegated to the
    ingestion parser layer.
    """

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

    def __init__(self) -> None:
        """
        Initialize the available parsers.
        """

        self.text_parser = TextParser()
        self.pdf_parser = PDFParser()
        self.office_parser = OfficeParser()
        self.html_parser = HTMLDocumentParser()
        self.spreadsheet_parser = SpreadsheetParser()
        self.presentation_parser = PresentationParser()

    def supports(self, file_path: Path) -> bool:
        """
        Check whether the file extension is supported.
        """

        return file_path.suffix.lower() in self.SUPPORTED_EXTENSIONS

    def validate_path(self, file_path: Path) -> None:
        """
        Validate the document path.
        """

        if not file_path.exists():
            raise DocumentLoadError(
                f"Document does not exist: {file_path}"
            )

        if not file_path.is_file():
            raise DocumentLoadError(
                f"Document path is not a file: {file_path}"
            )

        if not self.supports(file_path):
            raise DocumentLoadError(
                f"Unsupported document type: {file_path.suffix}"
            )

    def load(self, file_path: str | Path) -> LoadedDocument:
        """
        Load a document using the appropriate parser.

        Currently implemented:
        - Markdown (.md)
        - Text (.txt)
        - PDF (.pdf)
        - DOCX (.docx)
        - HTML (.html)
        - HTM (.htm)
        - XLSX (.xlsx)
        - PPTX (.pptx)
        """

        path = Path(file_path)

        self.validate_path(path)

        # Markdown / TXT
        if self.text_parser.supports(path):
            try:
                content = self.text_parser.parse(path)
            except Exception as error:
                raise DocumentLoadError(
                    f"Failed to load text document: {path}"
                ) from error

            return LoadedDocument(
                content=content,
                source_path=str(path),
                metadata={
                    "file_name": path.name,
                    "file_extension": path.suffix.lower(),
                    "loader": "text_parser",
                },
            )

        # PDF
        if self.pdf_parser.supports(path):
            try:
                content = self.pdf_parser.parse(path)
            except Exception as error:
                raise DocumentLoadError(
                    f"Failed to load PDF document: {path}"
                ) from error

            return LoadedDocument(
                content=content,
                source_path=str(path),
                metadata={
                    "file_name": path.name,
                    "file_extension": path.suffix.lower(),
                    "loader": "pdf_parser",
                },
            )

        # DOCX
        if self.office_parser.supports(path):
            try:
                content = self.office_parser.parse(path)
            except Exception as error:
                raise DocumentLoadError(
                    f"Failed to load Office document: {path}"
                ) from error

            return LoadedDocument(
                content=content,
                source_path=str(path),
                metadata={
                    "file_name": path.name,
                    "file_extension": path.suffix.lower(),
                    "loader": "office_parser",
                },
            )

        # HTML / HTM
        if self.html_parser.supports(path):
            try:
                content = self.html_parser.parse(path)
            except Exception as error:
                raise DocumentLoadError(
                    f"Failed to load HTML document: {path}"
                ) from error

            return LoadedDocument(
                content=content,
                source_path=str(path),
                metadata={
                    "file_name": path.name,
                    "file_extension": path.suffix.lower(),
                    "loader": "html_parser",
                },
            )

        # XLSX
        if self.spreadsheet_parser.supports(path):
            try:
                content = self.spreadsheet_parser.parse(path)
            except Exception as error:
                raise DocumentLoadError(
                    f"Failed to load spreadsheet document: {path}"
                ) from error

            return LoadedDocument(
                content=content,
                source_path=str(path),
                metadata={
                    "file_name": path.name,
                    "file_extension": path.suffix.lower(),
                    "loader": "spreadsheet_parser",
                },
            )

        # PPTX
        if self.presentation_parser.supports(path):
            try:
                content = self.presentation_parser.parse(path)
            except Exception as error:
                raise DocumentLoadError(
                    f"Failed to load presentation document: {path}"
                ) from error

            return LoadedDocument(
                content=content,
                source_path=str(path),
                metadata={
                    "file_name": path.name,
                    "file_extension": path.suffix.lower(),
                    "loader": "presentation_parser",
                },
            )

        raise DocumentLoadError(
            f"No parser is currently registered for: {path.suffix}"
        )


def get_loader() -> DocumentLoader:
    """
    Return a configured RAG document loader.
    """

    return DocumentLoader()