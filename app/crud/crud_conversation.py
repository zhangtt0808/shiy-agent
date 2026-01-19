"""CRUD operations for conversations."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.logger import get_logger
from app.models.conversation import Conversation, RoleEnum

logger = get_logger("shiy.crud.conversation")


async def create_conversation(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    role: RoleEnum,
    content: str,
) -> Conversation:
    """Create and persist a conversation message."""

    conv = Conversation(user_id=user_id, role=role, content=content)
    session.add(conv)
    await session.commit()
    await session.refresh(conv)
    return conv


async def get_conversations_by_user(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    limit: int = 50,
    offset: int = 0,
    before: datetime | None = None,
) -> list[Conversation]:
    """Get conversation history for a user with pagination."""

    query = select(Conversation).where(Conversation.user_id == user_id).order_by(Conversation.created_at.desc())

    if before:
        query = query.where(Conversation.created_at < before)

    query = query.limit(limit).offset(offset)

    result = await session.execute(query)
    return list(result.scalars().all())


async def get_conversation_by_id(session: AsyncSession, *, conversation_id: int) -> Conversation | None:
    """Get a single conversation by ID."""

    result = await session.execute(select(Conversation).where(Conversation.id == conversation_id))
    return result.scalar_one_or_none()


async def get_conversations_by_user_and_id(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    conversation_id: int,
) -> Conversation | None:
    """Get a conversation by ID, ensuring it belongs to the specified user."""

    result = await session.execute(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user_id)
    )
    return result.scalar_one_or_none()

