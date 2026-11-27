"""
SkillFit AI - PDF Parser

Responsible for extracting text from PDF documents.
"""

from pathlib import Path

from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {
    ".pdf",
}


class PDFParserError(Exception):
    """Raised when a PDF document cannot be parsed."""


class PDFParser:
    """
    Parser for PDF documents.
    """

    def supports(self, file_path: Path) -> bool:
        """
        Return True when the parser supports the file type.
        """

        return file_path.suffix.lower() in SUPPORTED_EXTENSIONS

    def parse(self, file_path: str | Path) -> str:
        """
        Extract text from all pages of a PDF document.
        """

        path = Path(file_path)

        if not path.exists():
            raise PDFParserError(
                f"PDF document does not exist: {path}"
            )

        if not path.is_file():
            raise PDFParserError(
                f"PDF document path is not a file: {path}"
            )

        if not self.supports(path):
            raise PDFParserError(
                f"Unsupported PDF document type: {path.suffix}"
            )

        try:
            reader = PdfReader(str(path))

        except Exception as error:
            raise PDFParserError(
                f"Unable to open PDF document: {path}"
            ) from error

        extracted_pages: list[str] = []

        for page_number, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text() or ""

            except Exception as error:
                raise PDFParserError(
                    f"Unable to extract text from PDF page "
                    f"{page_number}: {path}"
                ) from error

            text = text.strip()

            if text:
                extracted_pages.append(text)

        return "\n\n".join(extracted_pages)


def get_pdf_parser() -> PDFParser:
    """
    Return a PDFParser instance.
    """

    return PDFParser()