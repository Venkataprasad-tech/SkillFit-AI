"""
SkillFit AI - Office Document Parser

Responsible for extracting text from Microsoft Word documents.

Currently supported:
- .docx
"""

from pathlib import Path

from docx import Document


SUPPORTED_EXTENSIONS = {
    ".docx",
}


class OfficeParserError(Exception):
    """Raised when an Office document cannot be parsed."""


class OfficeParser:
    """
    Parser for Office documents.
    """

    def supports(self, file_path: Path) -> bool:
        """
        Return True when the parser supports the file type.
        """

        return file_path.suffix.lower() in SUPPORTED_EXTENSIONS

    def parse(self, file_path: str | Path) -> str:
        """
        Extract textual content from a DOCX document.

        Paragraphs and table contents are included.
        """

        path = Path(file_path)

        if not path.exists():
            raise OfficeParserError(
                f"Office document does not exist: {path}"
            )

        if not path.is_file():
            raise OfficeParserError(
                f"Office document path is not a file: {path}"
            )

        if not self.supports(path):
            raise OfficeParserError(
                f"Unsupported Office document type: {path.suffix}"
            )

        try:
            document = Document(str(path))
        except Exception as error:
            raise OfficeParserError(
                f"Unable to open Office document: {path}"
            ) from error

        content_parts: list[str] = []

        # Extract paragraphs
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()

            if text:
                content_parts.append(text)

        # Extract tables
        for table in document.tables:
            for row in table.rows:
                row_values: list[str] = []

                for cell in row.cells:
                    cell_text = cell.text.strip()

                    if cell_text:
                        row_values.append(cell_text)

                if row_values:
                    content_parts.append(" | ".join(row_values))

        return "\n".join(content_parts)


def get_office_parser() -> OfficeParser:
    """
    Return an OfficeParser instance.
    """

    return OfficeParser()