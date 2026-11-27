from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

from app.ai.llm.groq_client import GroqClient
from app.core.config import settings


class VisionModel:
    """
    High-level wrapper for the SkillFit AI vision model.

    The vision model is used only when visual understanding is required.

    Supported application upload formats are handled by the ingestion
    layer. This class accepts visual image files after they reach the
    vision stage of that pipeline.
    """

    # Visual image formats supported by this vision wrapper.
    SUPPORTED_IMAGE_EXTENSIONS = {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
    }

    # File formats currently supported by the SkillFit AI ingestion layer.
    SUPPORTED_INGESTION_EXTENSIONS = {
        ".md",
        ".txt",
        ".pdf",
        ".docx",
        ".html",
        ".htm",
        ".xlsx",
        ".pptx",
    }

    MIME_TYPES = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }

    def __init__(
        self,
        client: GroqClient | None = None,
    ) -> None:
        self._client = client or GroqClient()
        self._model = settings.groq_vision_model

    @property
    def model(self) -> str:
        """Return the configured vision model name."""

        return self._model

    @classmethod
    def is_supported_upload_format(
        cls,
        file_path: str | Path,
    ) -> bool:
        """
        Check whether a file belongs to the formats currently
        supported by the SkillFit AI ingestion architecture.
        """

        path = Path(file_path)

        return path.suffix.lower() in cls.SUPPORTED_INGESTION_EXTENSIONS

    @classmethod
    def is_supported_image(
        cls,
        file_path: str | Path,
    ) -> bool:
        """
        Check whether a file can be sent directly to the
        vision model as an image.
        """

        path = Path(file_path)

        return path.suffix.lower() in cls.SUPPORTED_IMAGE_EXTENSIONS

    @classmethod
    def get_mime_type(
        cls,
        file_path: str | Path,
    ) -> str:
        """
        Return the MIME type for a supported visual image.
        """

        path = Path(file_path)
        extension = path.suffix.lower()

        mime_type = cls.MIME_TYPES.get(extension)

        if mime_type is None:
            raise ValueError(
                f"Unsupported image format: {extension}. "
                f"Supported image formats: "
                f"{', '.join(sorted(cls.SUPPORTED_IMAGE_EXTENSIONS))}"
            )

        return mime_type

    async def analyze_image(
        self,
        *,
        image_url: str,
        prompt: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ):
        """
        Analyze an image supplied through a URL or data URL.
        """

        messages: list[dict[str, Any]] = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt,
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": image_url,
                        },
                    },
                ],
            }
        ]

        return await self._client.chat_completion(
            messages=messages,
            model=self._model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    async def analyze_local_image(
        self,
        *,
        image_path: str | Path,
        prompt: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ):
        """
        Analyze a locally stored image.

        The image is converted into a base64 data URL before
        being sent to the vision model.
        """

        path = Path(image_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Image file not found: {path}"
            )

        if not path.is_file():
            raise ValueError(
                f"Image path is not a file: {path}"
            )

        if not self.is_supported_image(path):
            raise ValueError(
                f"Unsupported image format: {path.suffix}. "
                f"Supported formats: "
                f"{', '.join(sorted(self.SUPPORTED_IMAGE_EXTENSIONS))}"
            )

        mime_type = self.get_mime_type(path)

        image_bytes = path.read_bytes()

        base64_image = base64.b64encode(
            image_bytes
        ).decode("utf-8")

        data_url = (
            f"data:{mime_type};base64,{base64_image}"
        )

        return await self.analyze_image(
            image_url=data_url,
            prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    async def analyze_uploaded_file(
        self,
        *,
        file_path: str | Path,
        prompt: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ):
        """
        Route an uploaded file according to its format.

        Image files can be sent directly to the vision model.

        Other supported application formats belong to the ingestion
        pipeline and should be parsed/extracted there before visual
        analysis is requested.
        """

        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(
                f"File not found: {path}"
            )

        if not path.is_file():
            raise ValueError(
                f"Path is not a file: {path}"
            )

        extension = path.suffix.lower()

        if extension not in self.SUPPORTED_INGESTION_EXTENSIONS:
            raise ValueError(
                f"Unsupported upload format: {extension}. "
                f"Supported application formats: "
                f"{', '.join(sorted(self.SUPPORTED_INGESTION_EXTENSIONS))}"
            )

        if extension in self.SUPPORTED_IMAGE_EXTENSIONS:
            return await self.analyze_local_image(
                image_path=path,
                prompt=prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )

        raise ValueError(
            f"{extension} is a supported SkillFit AI upload format, "
            "but it should first pass through the ingestion/parser "
            "pipeline. Vision analysis should be invoked only when "
            "visual content has been extracted or rendered."
        )

    async def close(self) -> None:
        """Close the underlying Groq client."""

        await self._client.close()


def get_vision_model() -> VisionModel:
    """Return a configured vision model instance."""

    return VisionModel()