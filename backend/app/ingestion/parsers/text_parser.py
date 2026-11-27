"""
SkillFit AI - Text and Markdown Parser

Responsible for reading plain-text based knowledge documents.

Supported formats:
- .txt
- .md
"""


from pathlib import Path


SUPPORTED_EXTENSIONS = {
    ".txt",
    ".md",
}


class TextParserError(Exception):
    """Raised when a text document cannot be parsed."""


class TextParser:
    """
    Parser for plain-text and Markdown documents.
    """

    def supports(self, file_path: Path) -> bool:
        """
        Return True when the parser supports the file type.
        """

        return file_path.suffix.lower() in SUPPORTED_EXTENSIONS

    def parse(self, file_path: str | Path) -> str:
        """
        Read a text or Markdown document and return its content.
        """

        path = Path(file_path)

        if not path.exists():
            raise TextParserError(
                f"Document does not exist: {path}"
            )

        if not path.is_file():
            raise TextParserError(
                f"Document path is not a file: {path}"
            )

        if not self.supports(path):
            raise TextParserError(
                f"Unsupported text document type: {path.suffix}"
            )

        try:
            return path.read_text(encoding="utf-8")

        except UnicodeDecodeError as error:
            raise TextParserError(
                f"Unable to decode document as UTF-8: {path}"
            ) from error

        except OSError as error:
            raise TextParserError(
                f"Unable to read document: {path}"
            ) from error


def get_text_parser() -> TextParser:
    """
    Return a TextParser instance.
    """

    return TextParser()