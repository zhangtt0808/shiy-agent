"""LLM service layer (decoupled from vendor SDK)."""

from __future__ import annotations

from typing import Any, AsyncIterator

from app.core.llm.factory import get_llm_client
from app.core.logger import get_logger

logger = get_logger("shiy.services.llm")


class LLMService:
    """High-level LLM orchestration service."""

    def __init__(self) -> None:
        """Create service with LLM client from factory."""

        self._client = get_llm_client()

    async def stream_chat(self, *, messages: list[dict[str, str]], **kwargs: Any) -> AsyncIterator[str]:
        """Stream chat output."""

        try:
            async for chunk in self._client.stream_chat(messages=messages, **kwargs):
                yield chunk
        except Exception as exc:
            logger.exception("LLMService.stream_chat failed: %s: %s", type(exc).__name__, exc)
            raise

    async def extract_json(self, *, prompt: str, **kwargs: Any) -> dict[str, Any]:
        """Extract JSON from model response."""

        try:
            return await self._client.extract_json(prompt=prompt, **kwargs)
        except Exception as exc:
            logger.exception("LLMService.extract_json failed: %s: %s", type(exc).__name__, exc)
            raise


