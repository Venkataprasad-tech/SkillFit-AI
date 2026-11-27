from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class LLMProvider(ABC):
    """
    Abstract interface for the SkillFit AI LLM layer.

    Higher-level application code should depend on this interface
    instead of directly depending on a specific LLM vendor.
    """

    @abstractmethod
    async def chat_completion(
        self,
        *,
        messages: list[dict[str, Any]],
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        reasoning_effort: str | None = None,
    ) -> Any:
        """
        Generate a chat completion.

        Implementations may use Groq, another provider,
        or a future provider without changing the callers.
        """

        raise NotImplementedError