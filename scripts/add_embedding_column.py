"""Database migration: Add embedding column to memory_entries table.

This script adds the embedding column (vector type) to the existing memory_entries table.

Usage:
    python -m scripts.add_embedding_column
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
from app.db.session import create_engine
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

logger = get_logger("shiy.migration")


async def add_embedding_column() -> None:
    """Add embedding column to memory_entries table if it doesn't exist."""

    setup_logging()
    logger.info("开始数据库迁移：为 memory_entries 表添加 embedding 列...")

    # Check if using Postgres
    if "postgresql" not in settings.database_url and "postgres" not in settings.database_url:
        logger.warning("当前数据库不是 Postgres，跳过迁移（SQLite 不支持 pgvector）")
        return

    engine: AsyncEngine | None = None
    try:
        engine = create_engine()

        async with engine.begin() as conn:
            # Enable pgvector extension if not already enabled
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            logger.info("pgvector 扩展已启用")

            # Check if column already exists
            check_query = text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'memory_entries' 
                AND column_name = 'embedding'
            """)
            result = await conn.execute(check_query)
            exists = result.scalar_one_or_none() is not None

            if exists:
                logger.info("embedding 列已存在，跳过迁移")
                return

            # Add embedding column
            dimensions = settings.embedding_dimensions
            alter_query = text(f"""
                ALTER TABLE memory_entries 
                ADD COLUMN embedding vector({dimensions})
            """)
            await conn.execute(alter_query)
            logger.info("成功添加 embedding 列（维度: %s）", dimensions)

            # Create index for vector similarity search (optional but recommended)
            try:
                index_query = text("""
                    CREATE INDEX IF NOT EXISTS memory_entries_embedding_idx 
                    ON memory_entries 
                    USING ivfflat (embedding vector_cosine_ops)
                    WITH (lists = 100)
                """)
                await conn.execute(index_query)
                logger.info("成功创建向量索引（用于相似度搜索）")
            except Exception as exc:
                logger.warning("创建向量索引失败（可选，不影响功能）：%s: %s", type(exc).__name__, exc)

        logger.info("数据库迁移完成！")

    except Exception as exc:
        logger.exception("数据库迁移失败：%s: %s", type(exc).__name__, exc)
        raise
    finally:
        if engine:
            await engine.dispose()


if __name__ == "__main__":
    asyncio.run(add_embedding_column())

