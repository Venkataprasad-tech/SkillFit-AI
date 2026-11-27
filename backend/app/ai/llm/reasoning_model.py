from __future__ import annotations

from typing import Any

from app.ai.llm.groq_client import GroqClient
from app.core.config import settings


class ReasoningModel:
    """
    High-level wrapper for the main SkillFit AI reasoning model.

    Current model:
        openai/gpt-oss-120b

    This class keeps model-specific configuration out of
    LangGraph, chains, and application services.
    """

    def __init__(
        self,
        client: GroqClient | None = None,
    ) -> None:
        self._client = client or GroqClient()
        self._model = settings.groq_reasoning_model

    @property
    def model(self) -> str:
        """Return the configured reasoning model name."""

        return self._model

    async def generate(
        self,
        *,
        messages: list[dict[str, Any]],
        reasoning_effort: str = "medium",
        temperature: float | None = None,
        max_tokens: int | None = None,
    ):
        """
        Generate a reasoning response using the configured model.
        """

        return await self._client.chat_completion(
            messages=messages,
            model=self._model,
            reasoning_effort=reasoning_effort,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    async def close(self) -> None:
        """Close the underlying Groq client."""

        await self._client.close()


def get_reasoning_model() -> ReasoningModel:
    """Return a configured reasoning model instance."""

    return ReasoningModel()