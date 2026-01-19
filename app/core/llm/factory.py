"""LLM client factory."""

from __future__ import annotations

from app.core.config import settings
from app.core.llm.base import BaseLLMClient
from app.core.llm.openai_client import OpenAIClient


def get_llm_client() -> BaseLLMClient:
    """Return an LLM client instance based on settings."""

    provider = (settings.llm_provider or "").lower().strip()
    if provider in {"openai", "siliconflow"}:
        return OpenAIClient()
    raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")


