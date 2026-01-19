"""Migration script: Convert existing memory entries' content to embeddings.

This script:
1. Retrieves all memory entries without embeddings
2. Generates embeddings using the embedding service
3. Updates the database with the generated embeddings

Usage:
    python -m scripts.migrate_memories_to_vectors
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.core.config import settings
from app.core.logger import get_logger, setup_logging
from app.crud import crud_memory
from app.db.session import AsyncSessionLocal
from app.models.memory import MemoryEntry
from app.services.embedding_service import EmbeddingService
from sqlalchemy import select

logger = get_logger("shiy.migration")


async def migrate_memories_to_vectors() -> None:
    """Migrate all existing memory entries to include embeddings."""

    setup_logging()
    logger.info("开始迁移记忆库：将现有 content 转换为向量...")

    try:
        embedding_service = EmbeddingService()
    except ValueError as exc:
        logger.error("无法初始化 Embedding Service: %s", exc)
        logger.error("请确保 .env 中配置了 EMBEDDING_API_KEY 或 OPENAI_API_KEY")
        return

    async with AsyncSessionLocal() as session:
        # Find all memories without embeddings
        result = await session.execute(
            select(MemoryEntry).where(MemoryEntry.embedding.is_(None)).order_by(MemoryEntry.id)
        )
        memories = list(result.scalars().all())

        if not memories:
            logger.info("没有需要迁移的记忆（所有记忆都已包含向量）。")
            return

        logger.info("找到 %s 条需要迁移的记忆", len(memories))

        # Process in batches to avoid overwhelming the API
        batch_size = 50
        total_batches = (len(memories) + batch_size - 1) // batch_size
        success_count = 0
        error_count = 0

        for batch_num in range(total_batches):
            start_idx = batch_num * batch_size
            end_idx = min(start_idx + batch_size, len(memories))
            batch = memories[start_idx:end_idx]

            logger.info("处理批次 %s/%s (%s 条记忆)", batch_num + 1, total_batches, len(batch))

            # Extract texts
            texts = [mem.content for mem in batch]

            try:
                # Generate embeddings
                embeddings = await embedding_service.embed_batch(texts, batch_size=len(texts))

                # Update database
                for mem, embedding in zip(batch, embeddings):
                    if not embedding:
                        logger.warning("记忆 ID=%s 的向量生成失败，跳过", mem.id)
                        error_count += 1
                        continue

                    mem.embedding = embedding
                    success_count += 1

                # Commit batch
                await session.commit()
                logger.info("批次 %s/%s 完成：成功 %s 条", batch_num + 1, total_batches, len([e for e in embeddings if e]))

            except Exception as exc:
                logger.exception("批次 %s/%s 处理失败：%s: %s", batch_num + 1, total_batches, type(exc).__name__, exc)
                await session.rollback()
                error_count += len(batch)

        logger.info("迁移完成：成功 %s 条，失败 %s 条", success_count, error_count)


if __name__ == "__main__":
    asyncio.run(migrate_memories_to_vectors())

