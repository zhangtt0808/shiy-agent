"""Embedding service for converting text to vectors using SiliconFlow/OpenAI-compatible API."""

from __future__ import annotations

from typing import Any

from openai import AsyncOpenAI

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger("shiy.services.embedding")


class EmbeddingService:
    """Service for generating text embeddings using OpenAI-compatible API."""

    def __init__(self) -> None:
        """Initialize embedding client from settings."""

        # Use embedding-specific config if provided, otherwise fall back to OpenAI config
        api_key = settings.embedding_api_key or settings.openai_api_key
        base_url = settings.embedding_base_url or settings.openai_base_url

        if not api_key:
            raise ValueError("Embedding API key is required (set EMBEDDING_API_KEY or OPENAI_API_KEY)")

        self._client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self._model = settings.embedding_model
        self._dimensions = settings.embedding_dimensions

    async def embed_text(self, text: str) -> list[float]:
        """Generate embedding vector for a single text.

        Returns a list of floats representing the embedding vector.
        """

        try:
            if not text or not text.strip():
                raise ValueError("Text cannot be empty")

            response = await self._client.embeddings.create(
                model=self._model,
                input=text.strip(),
                dimensions=self._dimensions,
            )

            embedding = response.data[0].embedding
            if len(embedding) != self._dimensions:
                logger.warning(
                    "Embedding dimensions mismatch: expected %s, got %s",
                    self._dimensions,
                    len(embedding),
                )

            return embedding
        except Exception as exc:
            logger.exception("Failed to generate embedding for text: %s: %s", type(exc).__name__, exc)
            raise

    async def embed_batch(self, texts: list[str], batch_size: int = 100) -> list[list[float]]:
        """Generate embeddings for multiple texts in batches.

        Args:
            texts: List of texts to embed
            batch_size: Number of texts to process per batch (default 100)

        Returns:
            List of embedding vectors, one per input text
        """

        results: list[list[float]] = []
        total = len(texts)

        for i in range(0, total, batch_size):
            batch = texts[i : i + batch_size]
            batch_num = (i // batch_size) + 1
            total_batches = (total + batch_size - 1) // batch_size

            logger.debug("Processing embedding batch %s/%s (%s texts)", batch_num, total_batches, len(batch))

            try:
                # Filter out empty texts
                valid_batch = [t.strip() for t in batch if t and t.strip()]
                if not valid_batch:
                    # Add empty embeddings for invalid texts
                    results.extend([[] for _ in batch])
                    continue

                response = await self._client.embeddings.create(
                    model=self._model,
                    input=valid_batch,
                    dimensions=self._dimensions,
                )

                # Map results back to original batch (handling empty texts)
                batch_results: list[list[float]] = []
                valid_idx = 0
                for text in batch:
                    if text and text.strip():
                        embedding = response.data[valid_idx].embedding
                        batch_results.append(embedding)
                        valid_idx += 1
                    else:
                        batch_results.append([])

                results.extend(batch_results)
            except Exception as exc:
                logger.exception(
                    "Failed to generate embeddings for batch %s/%s: %s: %s",
                    batch_num,
                    total_batches,
                    type(exc).__name__,
                    exc,
                )
                # Add empty embeddings for failed batch
                results.extend([[] for _ in batch])

        return results

