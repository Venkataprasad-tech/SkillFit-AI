"""
SkillFit AI - HTML Parser

Responsible for extracting readable text from HTML documents.

Currently supported:
- .html
- .htm
"""

from html.parser import HTMLParser
from pathlib import Path


SUPPORTED_EXTENSIONS = {
    ".html",
    ".htm",
}


class HTMLTextExtractor(HTMLParser):
    """
    Extract readable text from HTML while ignoring
    script and style contents.
    """

    BLOCK_TAGS = {
        "address",
        "article",
        "aside",
        "blockquote",
        "br",
        "div",
        "footer",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "li",
        "main",
        "nav",
        "ol",
        "p",
        "section",
        "table",
        "tr",
        "ul",
    }

    IGNORED_TAGS = {
        "script",
        "style",
        "noscript",
    }

    def __init__(self) -> None:
        super().__init__()

        self.parts: list[str] = []
        self._ignored_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """
        Handle opening HTML tags.
        """

        tag = tag.lower()

        if tag in self.IGNORED_TAGS:
            self._ignored_depth += 1
            return

        if self._ignored_depth:
            return

        if tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        """
        Handle closing HTML tags.
        """

        tag = tag.lower()

        if tag in self.IGNORED_TAGS:
            if self._ignored_depth > 0:
                self._ignored_depth -= 1
            return

        if self._ignored_depth:
            return

        if tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        """
        Collect visible text.
        """

        if self._ignored_depth:
            return

        cleaned = data.strip()

        if cleaned:
            self.parts.append(cleaned)

    def get_text(self) -> str:
        """
        Return normalized extracted text.
        """

        text = " ".join(self.parts)

        lines = [
            " ".join(line.split())
            for line in text.splitlines()
            if line.strip()
        ]

        return "\n".join(lines).strip()


class HTMLParserError(Exception):
    """Raised when an HTML document cannot be parsed."""


class HTMLDocumentParser:
    """
    Parser for HTML documents.
    """

    def supports(self, file_path: Path) -> bool:
        """
        Return True when the parser supports the file type.
        """

        return file_path.suffix.lower() in SUPPORTED_EXTENSIONS

    def parse(self, file_path: str | Path) -> str:
        """
        Extract readable text from an HTML document.
        """

        path = Path(file_path)

        if not path.exists():
            raise HTMLParserError(
                f"HTML document does not exist: {path}"
            )

        if not path.is_file():
            raise HTMLParserError(
                f"HTML document path is not a file: {path}"
            )

        if not self.supports(path):
            raise HTMLParserError(
                f"Unsupported HTML document type: {path.suffix}"
            )

        try:
            html_content = path.read_text(encoding="utf-8")

        except UnicodeDecodeError as error:
            raise HTMLParserError(
                f"Unable to decode HTML document as UTF-8: {path}"
            ) from error

        except OSError as error:
            raise HTMLParserError(
                f"Unable to read HTML document: {path}"
            ) from error

        extractor = HTMLTextExtractor()

        try:
            extractor.feed(html_content)
            extractor.close()

        except Exception as error:
            raise HTMLParserError(
                f"Unable to parse HTML document: {path}"
            ) from error

        return extractor.get_text()


def get_html_parser() -> HTMLDocumentParser:
    """
    Return an HTMLDocumentParser instance.
    """

    return HTMLDocumentParser()