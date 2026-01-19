"""Memory endpoints."""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from app.core.events import MemoryUpdateEvent, get_event_bus
from app.core.logger import get_logger
from app.crud import crud_memory
from app.db.session import get_db
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger("shiy.api.memories")
router = APIRouter()


class MemoryResponse(BaseModel):
    """Memory entry response model."""

    id: int
    user_id: uuid.UUID
    content: str
    importance: int
    memory_type: str
    meta_data: dict[str, Any]
    created_at: str

    class Config:
        from_attributes = True


class MemoryListResponse(BaseModel):
    """Paginated memory list response."""

    items: list[MemoryResponse]
    total: int
    limit: int
    offset: int


@router.get("/{user_id}", response_model=MemoryListResponse)
async def get_memories(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=100, description="Number of items per page"),
    offset: int = Query(default=0, ge=0, description="Offset for pagination"),
    memory_type: str | None = Query(default=None, description="Filter by memory type"),
    min_importance: int | None = Query(default=None, ge=1, le=10, description="Minimum importance level"),
) -> MemoryListResponse:
    """Get memory entries for a user with optional filtering and pagination."""

    try:
        memories = await crud_memory.get_memories_by_user(
            session=db,
            user_id=user_id,
            limit=limit,
            offset=offset,
            memory_type=memory_type,
            min_importance=min_importance,
        )

        items = [
            MemoryResponse(
                id=m.id,
                user_id=m.user_id,
                content=m.content,
                importance=m.importance,
                memory_type=m.memory_type,
                meta_data=m.meta_data,
                created_at=m.created_at.isoformat(),
            )
            for m in memories
        ]

        return MemoryListResponse(items=items, total=len(items), limit=limit, offset=offset)
    except Exception as exc:
        logger.exception("Failed to get memories for user %s: %s: %s", user_id, type(exc).__name__, exc)
        raise HTTPException(status_code=500, detail="Internal Server Error") from exc


@router.delete("/{memory_id}")
async def delete_memory(
    memory_id: int,
    user_id: uuid.UUID = Query(..., description="User ID to verify ownership"),
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    """Delete a memory entry."""

    try:
        deleted = await crud_memory.delete_memory_entry(session=db, memory_id=memory_id, user_id=user_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Memory entry not found or access denied")

        return JSONResponse(status_code=200, content={"message": "Memory deleted successfully"})
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to delete memory %s: %s: %s", memory_id, type(exc).__name__, exc)
        raise HTTPException(status_code=500, detail="Internal Server Error") from exc


@router.get("/{user_id}/events")
async def memory_events(user_id: uuid.UUID) -> StreamingResponse:
    """Server-Sent Events endpoint for memory update notifications."""

    async def event_stream() -> Any:
        """Stream memory update events to client."""
        event_bus = get_event_bus()
        queue = await event_bus.subscribe(user_id)

        try:
            # Send initial connection message
            yield "event: connected\ndata: {\"user_id\": \"" + str(user_id) + "\"}\n\n"

            while True:
                try:
                    # Wait for event with timeout to allow periodic keep-alive
                    event = await asyncio.wait_for(queue.get(), timeout=30.0)
                    yield f"event: memory_updated\ndata: {event.to_sse_data()}\n\n"
                except asyncio.TimeoutError:
                    # Send keep-alive comment
                    yield ": keep-alive\n\n"
        except asyncio.CancelledError:
            logger.debug("SSE connection cancelled for user %s", user_id)
        except Exception as exc:
            logger.exception("SSE stream error for user %s: %s: %s", user_id, type(exc).__name__, exc)
            yield f"event: error\ndata: {{\"message\": \"{str(exc)}\"}}\n\n"
        finally:
            await event_bus.unsubscribe(user_id)
            logger.debug("SSE connection closed for user %s", user_id)

    return StreamingResponse(event_stream(), media_type="text/event-stream")

