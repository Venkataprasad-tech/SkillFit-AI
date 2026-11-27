"""
SkillFit AI - Presentation Parser

Responsible for extracting readable text from PowerPoint
presentation files.

Currently supported:
- .pptx
"""

from pathlib import Path

from pptx import Presentation


SUPPORTED_EXTENSIONS = {
    ".pptx",
}


class PresentationParserError(Exception):
    """Raised when a presentation cannot be parsed."""


class PresentationParser:
    """
    Parser for PowerPoint PPTX presentations.
    """

    def supports(self, file_path: Path) -> bool:
        """
        Return True when the parser supports the file type.
        """

        return file_path.suffix.lower() in SUPPORTED_EXTENSIONS

    def parse(self, file_path: str | Path) -> str:
        """
        Extract readable text from all slides.

        Text from regular text boxes and tables is included.
        Each slide is separated from the next slide.
        """

        path = Path(file_path)

        if not path.exists():
            raise PresentationParserError(
                f"Presentation does not exist: {path}"
            )

        if not path.is_file():
            raise PresentationParserError(
                f"Presentation path is not a file: {path}"
            )

        if not self.supports(path):
            raise PresentationParserError(
                f"Unsupported presentation type: {path.suffix}"
            )

        try:
            presentation = Presentation(str(path))

        except Exception as error:
            raise PresentationParserError(
                f"Unable to open presentation: {path}"
            ) from error

        slide_parts: list[str] = []

        try:
            for slide_number, slide in enumerate(
                presentation.slides,
                start=1,
            ):
                slide_parts.append(
                    f"Slide {slide_number}"
                )

                for shape in slide.shapes:

                    # Regular text boxes / placeholders
                    if hasattr(shape, "text"):
                        text = shape.text.strip()

                        if text:
                            slide_parts.append(text)

                    # Tables
                    if shape.has_table:
                        for row in shape.table.rows:
                            values: list[str] = []

                            for cell in row.cells:
                                cell_text = cell.text.strip()

                                if cell_text:
                                    values.append(cell_text)

                            if values:
                                slide_parts.append(
                                    " | ".join(values)
                                )

        except Exception as error:
            raise PresentationParserError(
                f"Unable to extract presentation content: {path}"
            ) from error

        return "\n".join(slide_parts).strip()


def get_presentation_parser() -> PresentationParser:
    """
    Return a PresentationParser instance.
    """

    return PresentationParser()