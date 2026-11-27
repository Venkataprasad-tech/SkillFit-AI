
from io import BytesIO
from pathlib import Path

from docx import Document
from fastapi import HTTPException
from pypdf import PdfReader


ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_RESUME_SIZE = 5 * 1024 * 1024


def extract_resume_text(
    file_name: str,
    file_bytes: bytes,
) -> str:
    extension = Path(file_name).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="Only PDF, DOCX, and TXT files are supported.",
        )

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty.",
        )

    if len(file_bytes) > MAX_RESUME_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Resume size cannot exceed 5 MB.",
        )

    try:
        if extension == ".txt":
            text = file_bytes.decode("utf-8-sig")

        elif extension == ".pdf":
            reader = PdfReader(BytesIO(file_bytes))

            if reader.is_encrypted:
                raise HTTPException(
                    status_code=422,
                    detail="Password-protected PDFs are not supported.",
                )

            text = "\n".join(
                page.extract_text() or ""
                for page in reader.pages
            )

        else:
            document = Document(BytesIO(file_bytes))
            paragraphs = [
                paragraph.text
                for paragraph in document.paragraphs
                if paragraph.text.strip()
            ]
            text = "\n".join(paragraphs)

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail="Unable to read this file. Check that it is a valid document.",
        ) from exc

    text = text.strip()

    if not text:
        raise HTTPException(
            status_code=422,
            detail=(
                "No readable text was found. Scanned PDFs and image-only "
                "documents require OCR, which will be added in a later stage."
            ),
        )

    return text
