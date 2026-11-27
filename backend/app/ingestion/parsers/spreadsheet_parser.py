"""
SkillFit AI - Spreadsheet Parser

Responsible for extracting readable text from Excel workbooks.

Currently supported:
- .xlsx
"""

from pathlib import Path

from openpyxl import load_workbook


SUPPORTED_EXTENSIONS = {
    ".xlsx",
}


class SpreadsheetParserError(Exception):
    """Raised when a spreadsheet cannot be parsed."""


class SpreadsheetParser:
    """
    Parser for Excel XLSX workbooks.
    """

    def supports(self, file_path: Path) -> bool:
        """
        Return True when the parser supports the file type.
        """

        return file_path.suffix.lower() in SUPPORTED_EXTENSIONS

    def parse(self, file_path: str | Path) -> str:
        """
        Extract readable content from all worksheets.

        Each worksheet is represented by its sheet name followed
        by the non-empty row values.
        """

        path = Path(file_path)

        if not path.exists():
            raise SpreadsheetParserError(
                f"Spreadsheet does not exist: {path}"
            )

        if not path.is_file():
            raise SpreadsheetParserError(
                f"Spreadsheet path is not a file: {path}"
            )

        if not self.supports(path):
            raise SpreadsheetParserError(
                f"Unsupported spreadsheet type: {path.suffix}"
            )

        try:
            workbook = load_workbook(
                filename=str(path),
                read_only=True,
                data_only=True,
            )
        except Exception as error:
            raise SpreadsheetParserError(
                f"Unable to open spreadsheet: {path}"
            ) from error

        content_parts: list[str] = []

        try:
            for worksheet in workbook.worksheets:
                content_parts.append(
                    f"Sheet: {worksheet.title}"
                )

                for row in worksheet.iter_rows(values_only=True):
                    values = []

                    for value in row:
                        if value is None:
                            continue

                        text = str(value).strip()

                        if text:
                            values.append(text)

                    if values:
                        content_parts.append(" | ".join(values))

        except Exception as error:
            raise SpreadsheetParserError(
                f"Unable to extract spreadsheet content: {path}"
            ) from error

        finally:
            workbook.close()

        return "\n".join(content_parts).strip()


def get_spreadsheet_parser() -> SpreadsheetParser:
    """
    Return a SpreadsheetParser instance.
    """

    return SpreadsheetParser()