"""Base abstractions for LLM clients."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any, AsyncIterator


class BaseLLMClient(ABC):
    """Abstract base class for LLM clients."""

    @abstractmethod
    async def stream_chat(self, *, messages: list[dict[str, str]], **kwargs: Any) -> AsyncIterator[str]:
        """Stream assistant output tokens/chunks for a chat conversation."""

        raise NotImplementedError

    @abstractmethod
    async def extract_json(self, *, prompt: str, **kwargs: Any) -> dict[str, Any]:
        """Return a JSON object extracted from the model output."""

        raise NotImplementedError

    @staticmethod
    def _safe_json_loads(text: str) -> dict[str, Any]:
        """Best-effort JSON parsing helper."""

        return json.loads(text)


