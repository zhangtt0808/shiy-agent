"""Root API router."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.endpoints import chat, conversations, memories, users

api_router = APIRouter()

api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(memories.router, prefix="/memories", tags=["memories"])
api_router.include_router(conversations.router, prefix="/conversations", tags=["conversations"])


