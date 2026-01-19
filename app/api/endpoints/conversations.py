"""Conversation endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.core.logger import get_logger
from app.crud import crud_conversation
from app.db.session import get_db
from app.models.conversation import RoleEnum
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger("shiy.api.conversations")
router = APIRouter()


class ConversationResponse(BaseModel):
    """Conversation message response model."""

    id: int
    user_id: uuid.UUID
    role: str
    content: str
    created_at: str

    class Config:
        from_attributes = True


class ConversationListResponse(BaseModel):
    """Paginated conversation list response."""

    items: list[ConversationResponse]
    total: int
    limit: int
    offset: int


@router.get("/{user_id}", response_model=ConversationListResponse)
async def get_conversations(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=100, description="Number of items per page"),
    offset: int = Query(default=0, ge=0, description="Offset for pagination"),
    before: datetime | None = Query(default=None, description="Only return conversations before this timestamp"),
) -> ConversationListResponse:
    """Get conversation history for a user with pagination."""

    try:
        conversations = await crud_conversation.get_conversations_by_user(
            session=db,
            user_id=user_id,
            limit=limit,
            offset=offset,
            before=before,
        )

        items = [
            ConversationResponse(
                id=c.id,
                user_id=c.user_id,
                role=c.role.value,
                content=c.content,
                created_at=c.created_at.isoformat(),
            )
            for c in conversations
        ]

        return ConversationListResponse(items=items, total=len(items), limit=limit, offset=offset)
    except Exception as exc:
        logger.exception("Failed to get conversations for user %s: %s: %s", user_id, type(exc).__name__, exc)
        raise HTTPException(status_code=500, detail="Internal Server Error") from exc


@router.get("/{user_id}/{conversation_id}", response_model=ConversationResponse)
async def get_conversation_detail(
    user_id: uuid.UUID,
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
) -> ConversationResponse:
    """Get a single conversation message by ID."""

    try:
        conversation = await crud_conversation.get_conversations_by_user_and_id(
            session=db,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found or access denied")

        return ConversationResponse(
            id=conversation.id,
            user_id=conversation.user_id,
            role=conversation.role.value,
            content=conversation.content,
            created_at=conversation.created_at.isoformat(),
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to get conversation %s: %s: %s", conversation_id, type(exc).__name__, exc)
        raise HTTPException(status_code=500, detail="Internal Server Error") from exc

