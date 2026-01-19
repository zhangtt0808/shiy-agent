"""Async SQLAlchemy engine/session and FastAPI dependency."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.core.logger import get_logger
from app.models.base import Base

logger = get_logger("shiy.db")


def create_engine() -> AsyncEngine:
    """Create the application's async SQLAlchemy engine.

    Configured with connection pool settings optimized for Docker Postgres:
    - pool_pre_ping: Auto-detect and recycle stale connections
    - connect_args: Connection timeout and keepalive settings for asyncpg
    - pool_size: Limit concurrent connections
    - max_overflow: Allow temporary connection bursts
    """

    connect_args: dict[str, Any] = {}
    # For asyncpg (Postgres), add timeouts / settings that behave well on Windows + Docker Desktop
    if "postgresql" in settings.database_url or "postgres" in settings.database_url:
        connect_args = {
            "server_settings": {
                "application_name": "shiy",
            },
            "command_timeout": 10,  # seconds per command
            "timeout": 10,  # seconds to establish the connection
            "ssl": False,
        }

    return create_async_engine(
        settings.database_url,
        echo=False,
        future=True,
        pool_pre_ping=True,  # Automatically detect and recycle stale connections
        pool_size=5,  # Base pool size
        max_overflow=10,  # Allow temporary connection bursts
        pool_timeout=30,  # Wait up to 30s for a connection from pool
        connect_args=connect_args,
    )


engine: AsyncEngine = create_engine()
AsyncSessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


def _connect_args_for_url(database_url: str) -> dict[str, Any]:
    """Build asyncpg connect_args suitable for Windows + Docker Desktop."""

    if "postgresql" not in database_url and "postgres" not in database_url:
        return {}

    return {
        "server_settings": {"application_name": "shiy"},
        "command_timeout": 10,  # seconds per command
        "timeout": 10,  # seconds to establish the connection
        "ssl": False,
    }


async def init_db() -> None:
    """Initialize database tables based on SQLAlchemy models metadata.

    Implements retry logic (max 5 attempts, 2s delay) to handle transient connection errors,
    especially when Postgres container is still starting up.
    """

    max_attempts = 10  # Increased retries for Docker Postgres startup
    delay_seconds = 3  # Increased delay to allow Postgres to fully initialize

    # Import models to ensure they are registered on Base.metadata before create_all().
    # noqa: F401 is intentional; side-effect import.
    import app.models  # noqa: F401

    for attempt in range(1, max_attempts + 1):
        init_engine: AsyncEngine | None = None
        try:
            # Use a dedicated engine with NullPool for initialization.
            # This avoids reusing stale/broken pooled connections during startup.
            init_engine = create_async_engine(
                settings.database_url,
                echo=False,
                future=True,
                pool_pre_ping=True,
                poolclass=NullPool,
                connect_args=_connect_args_for_url(settings.database_url),
            )

            async with init_engine.begin() as conn:
                # Enable pgvector extension if using Postgres
                if "postgresql" in settings.database_url or "postgres" in settings.database_url:
                    await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                    logger.debug("pgvector extension enabled")

                await conn.run_sync(Base.metadata.create_all)
            logger.info("数据库初始化完成（自动建表成功）。")
            return
        except (OperationalError, DBAPIError) as exc:
            # DBAPIError covers asyncpg-level connection drops, including ConnectionDoesNotExistError
            # and ConnectionResetError wrapped by SQLAlchemy
            orig = getattr(exc, "orig", None)
            if orig is not None:
                logger.exception(
                    "数据库连接/初始化失败（第 %s/%s 次），异常类型: %s，异常信息: %s，底层异常: %s: %s",
                    attempt,
                    max_attempts,
                    type(exc).__name__,
                    str(exc),
                    type(orig).__name__,
                    str(orig),
                )
            else:
                logger.exception(
                    "数据库连接/初始化失败（第 %s/%s 次），异常类型: %s，异常信息: %s",
                    attempt,
                    max_attempts,
                    type(exc).__name__,
                    str(exc),
                )
        except Exception as exc:
            # Catch any other unexpected exceptions (e.g., ConnectionResetError from asyncio)
            logger.exception(
                "数据库初始化发生未预期异常（第 %s/%s 次），异常类型: %s，异常信息: %s",
                attempt,
                max_attempts,
                type(exc).__name__,
                str(exc),
            )
        finally:
            if init_engine is not None:
                try:
                    await init_engine.dispose()
                except Exception:
                    logger.debug("init_engine.dispose() failed; continue retrying.", exc_info=True)

        if attempt < max_attempts:
            logger.warning("将在 %s 秒后重试数据库初始化...", delay_seconds)
            await asyncio.sleep(delay_seconds)

    raise RuntimeError(f"数据库初始化失败：超过最大重试次数（{max_attempts} 次）。")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an AsyncSession for request-scoped DB access."""

    async with AsyncSessionLocal() as session:
        yield session


