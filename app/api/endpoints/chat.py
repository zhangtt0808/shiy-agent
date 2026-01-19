"""Chat endpoints."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

from app.core.logger import get_logger
from app.services.chat_service import ChatService

logger = get_logger("shiy.api.chat")
router = APIRouter()


class ChatRequest(BaseModel):
    """Chat request payload."""

    user_id: uuid.UUID
    message: str = Field(min_length=1, max_length=8000)
    context_memories: list[dict[str, Any]] | None = None


@router.post("", response_model=None)
async def chat(req: ChatRequest, background: BackgroundTasks) -> Response:
    """Test chat endpoint with streaming reply and background memory extraction."""

    try:
        service = ChatService()
        buffer: dict[str, str] = {"text": ""}

        # Retrieve user's memories from database using vector similarity (automatic context injection)
        db_memories = await service.retrieve_memories(
            user_id=req.user_id,
            query=req.message,
            limit=4,
            min_importance=None,
        )

        # Merge with manually provided context_memories (manual ones take precedence if duplicates)
        # Convert both to comparable format for deduplication
        all_memories: list[dict[str, Any]] = []
        seen_contents: set[str] = set()

        # First add manually provided memories (higher priority)
        if req.context_memories:
            for mem in req.context_memories:
                if isinstance(mem, dict):
                    content = str(mem.get("content", "")).strip()
                    if content and content not in seen_contents:
                        all_memories.append(mem)
                        seen_contents.add(content)

        # Then add database memories (avoid duplicates)
        for mem in db_memories:
            content = str(mem.get("content", "")).strip()
            if content and content not in seen_contents:
                all_memories.append(mem)
                seen_contents.add(content)

        logger.debug(
            "记忆上下文：手动提供=%s, 数据库检索=%s, 合并后=%s",
            len(req.context_memories) if req.context_memories else 0,
            len(db_memories),
            len(all_memories),
        )

        async def stream() -> Any:
            try:
                async for chunk in service.generate_response(
                    user_id=req.user_id,
                    message=req.message,
                    context_memories=all_memories if all_memories else None,
                ):
                    buffer["text"] += chunk
                    yield chunk
            except Exception as exc:
                logger.exception("Streaming chat failed: %s: %s", type(exc).__name__, exc)
                yield "\n（小拾暂时捡不到合适的回应了，我们稍后再试。）"

        async def background_task() -> None:
            """Background task: save conversation and extract memories."""
            # Save conversation first
            await service.save_conversation(
                user_id=req.user_id,
                user_message=req.message,
                assistant_message=buffer["text"],
            )
            # Then extract and store memories
            await service.extract_and_store_memories(
                user_id=req.user_id,
                user_message=req.message,
                assistant_message=buffer["text"],
            )

        background.add_task(background_task)
        return StreamingResponse(stream(), media_type="text/plain; charset=utf-8", background=background)
    except Exception as exc:
        logger.exception("Chat endpoint failed: %s: %s", type(exc).__name__, exc)
        return JSONResponse(
            status_code=500,
            content={"error": {"message": "Internal Server Error", "type": "internal_error"}},
        )


