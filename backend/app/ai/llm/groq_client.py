from __future__ import annotations

from typing import Any

from groq import AsyncGroq

from app.ai.llm.provider import LLMProvider
from app.core.config import settings


class GroqClient(LLMProvider):
    """
    Low-level asynchronous client for the Groq API.

    This class is responsible only for communicating with Groq.
    Higher-level reasoning, prompts, LangChain, and LangGraph
    logic will be implemented in later stages.
    """

    def __init__(self) -> None:
        self._client = AsyncGroq(
            api_key=settings.groq_api_key,
        )

    async def chat_completion(
        self,
        *,
        messages: list[dict[str, Any]],
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        reasoning_effort: str | None = None,
        response_format: dict[str, Any] | None = None,
    ):
        """
        Send a chat-completion request to Groq.
        """

        request: dict[str, Any] = {
            "model": model or settings.groq_reasoning_model,
            "messages": messages,
        }

        if temperature is not None:
            request["temperature"] = temperature

        if max_tokens is not None:
            request["max_tokens"] = max_tokens

        if reasoning_effort is not None:
            request["reasoning_effort"] = reasoning_effort

        if response_format is not None:
            request["response_format"] = response_format

        return await self._client.chat.completions.create(
            **request,
        )

    async def transcribe_audio(
        self,
        *,
        filename: str,
        content: bytes,
        content_type: str,
        language: str,
    ) -> str:
        response = await self._client.audio.transcriptions.create(
            file=(filename, content, content_type),
            model=settings.groq_stt_model,
            language=language,
            response_format="json",
            temperature=0.0,
        )

        return response.text.strip()

    async def close(self) -> None:
        """Close the underlying HTTP client."""

        await self._client.close()


def get_groq_client() -> GroqClient:
    """
    Create and return a Groq client instance.
    """

    return GroqClient()
