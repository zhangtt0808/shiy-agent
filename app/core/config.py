"""Application configuration (Pydantic Settings)."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized configuration loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    project_name: str = "小拾 (Shiy)"
    version: str = "0.1.0"
    anthropic_api_key: str = ""
    database_url: str = "sqlite+aiosqlite:///./shiy.db"

    # LLM provider routing
    llm_provider: str = "openai"  # e.g. "openai"

    # OpenAI-compatible configuration (also works for SiliconFlow, etc.)
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    openai_timeout_seconds: float = 60.0

    # Embedding configuration (for SiliconFlow or OpenAI)
    embedding_api_key: str = ""  # Defaults to openai_api_key if not set
    embedding_base_url: str = ""  # Defaults to openai_base_url if not set
    embedding_model: str = "text-embedding-3-small"  # OpenAI embedding model
    embedding_dimensions: int = 1536  # Default embedding dimensions


settings = Settings()


