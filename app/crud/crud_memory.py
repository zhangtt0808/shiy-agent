"""CRUD operations for memory entries."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.memory import MemoryEntry


async def create_memory_entry(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    content: str,
    importance: int,
    memory_type: str,
    meta_data: dict[str, Any] | None = None,
    embedding: list[float] | None = None,
) -> MemoryEntry:
    """Create and persist a MemoryEntry with optional embedding."""

    entry = MemoryEntry(
        user_id=user_id,
        content=content,
        importance=importance,
        memory_type=memory_type,
        meta_data=meta_data or {},
        embedding=embedding,
    )
    session.add(entry)
    await session.commit()
    await session.refresh(entry)
    return entry


async def get_memories_by_user(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    limit: int = 50,
    offset: int = 0,
    memory_type: str | None = None,
    min_importance: int | None = None,
) -> list[MemoryEntry]:
    """Get memory entries for a user with optional filtering and pagination."""

    query = select(MemoryEntry).where(MemoryEntry.user_id == user_id)

    if memory_type:
        query = query.where(MemoryEntry.memory_type == memory_type)

    if min_importance is not None:
        query = query.where(MemoryEntry.importance >= min_importance)

    query = query.order_by(MemoryEntry.importance.desc(), MemoryEntry.created_at.desc()).limit(limit).offset(offset)

    result = await session.execute(query)
    return list(result.scalars().all())


async def search_memories_by_vector(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    query_embedding: list[float],
    limit: int = 10,
    memory_type: str | None = None,
    min_importance: int | None = None,
    max_distance: float | None = None,
) -> list[MemoryEntry]:
    """Search memories by vector similarity (cosine distance) using pgvector.

    Notes:
    - Requires Postgres + pgvector.
    - Lower distance means more similar.
    """

    # pgvector SQLAlchemy provides distance methods on the Vector column.
    distance = MemoryEntry.embedding.cosine_distance(query_embedding)  # type: ignore[union-attr]

    query = (
        select(MemoryEntry)
        .where(MemoryEntry.user_id == user_id)
        .where(MemoryEntry.embedding.is_not(None))
    )

    if memory_type:
        query = query.where(MemoryEntry.memory_type == memory_type)

    if min_importance is not None:
        query = query.where(MemoryEntry.importance >= min_importance)

    if max_distance is not None:
        query = query.where(distance <= max_distance)

    query = query.order_by(distance.asc()).limit(limit)

    result = await session.execute(query)
    return list(result.scalars().all())


async def find_similar_memory_by_vector(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    embedding: list[float],
    max_distance: float = 0.15,
) -> MemoryEntry | None:
    """Return the most similar memory for a user if within max_distance."""

    matches = await search_memories_by_vector(
        session,
        user_id=user_id,
        query_embedding=embedding,
        limit=1,
        max_distance=max_distance,
    )
    return matches[0] if matches else None


async def get_memory_by_id(session: AsyncSession, *, memory_id: int) -> MemoryEntry | None:
    """Get a single memory entry by ID."""

    result = await session.execute(select(MemoryEntry).where(MemoryEntry.id == memory_id))
    return result.scalar_one_or_none()


async def delete_memory_entry(session: AsyncSession, *, memory_id: int, user_id: uuid.UUID) -> bool:
    """Delete a memory entry, ensuring it belongs to the specified user."""

    entry = await session.execute(
        select(MemoryEntry).where(MemoryEntry.id == memory_id, MemoryEntry.user_id == user_id)
    )
    entry = entry.scalar_one_or_none()
    if not entry:
        return False

    await session.delete(entry)
    await session.commit()
    return True


async def count_memories_by_user(session: AsyncSession, *, user_id: uuid.UUID) -> int:
    """Get total count of memory entries for a user."""

    result = await session.execute(select(func.count(MemoryEntry.id)).where(MemoryEntry.user_id == user_id))
    return result.scalar() or 0


