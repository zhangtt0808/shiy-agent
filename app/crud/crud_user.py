"""CRUD operations for users."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logger import get_logger
from app.models.user import User

logger = get_logger("shiy.crud.user")


async def get_user(session: AsyncSession, *, user_id: uuid.UUID) -> User | None:
    """Get a user by ID."""

    result = await session.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def get_or_create_user(session: AsyncSession, *, user_id: uuid.UUID, username: str | None = None) -> User:
    """Get existing user or create a new one.

    If username is not provided, generates a default username from user_id.
    """

    user = await get_user(session, user_id=user_id)
    if user:
        return user

    if username is None:
        # username = f"user_{str(user_id)[:8]}"
        # 使用 user_id 的后缀（如 UUID 最后 8 位）生成用户名，确保唯一。冲突时递增数字后缀。
        base_suffix = str(user_id).replace("-", "")[-8:]
        base_username = f"user_{base_suffix}"
        username = base_username
        i = 1
        while True:
            exists = await session.execute(select(User).where(User.username == username))
            if exists.scalar_one_or_none() is None:
                break
            username = f"{base_username}_{i}"
            i += 1

    user = User(id=user_id, username=username)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    logger.info("Created new user: %s (id: %s)", username, user_id)
    return user


async def create_user(session: AsyncSession, *, user_id: uuid.UUID | None = None, username: str) -> User:
    """Create a new user explicitly.

    If user_id is not provided, generates a new UUID.
    """

    if user_id is None:
        user_id = uuid.uuid4()

    # Check if user_id already exists
    existing = await get_user(session, user_id=user_id)
    if existing:
        raise ValueError(f"User with id {user_id} already exists")

    # Check if username already exists
    from sqlalchemy import select
    existing_username = await session.execute(select(User).where(User.username == username))
    if existing_username.scalar_one_or_none() is not None:
        raise ValueError(f"Username '{username}' already exists")

    user = User(id=user_id, username=username)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    logger.info("Created user: %s (id: %s)", username, user_id)
    return user

