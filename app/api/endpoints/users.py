"""User endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.core.logger import get_logger
from app.crud import crud_user
from app.db.session import get_db
from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger("shiy.api.users")
router = APIRouter()


class UserCreateRequest(BaseModel):
    """User creation request."""

    user_id: uuid.UUID | None = Field(default=None, description="Optional user ID (UUID generated if not provided)")
    username: str = Field(min_length=1, max_length=64, description="Username (must be unique)")


class UserResponse(BaseModel):
    """User response model."""

    id: uuid.UUID
    username: str
    created_at: str

    class Config:
        from_attributes = True


@router.post("", response_model=UserResponse)
async def create_user(
    req: UserCreateRequest,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Create a new user."""

    try:
        user = await crud_user.create_user(session=db, user_id=req.user_id, username=req.username)
        return UserResponse(id=user.id, username=user.username, created_at=user.created_at.isoformat())
    except ValueError as exc:
        logger.warning("User creation failed: %s", exc)
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Failed to create user: %s: %s", type(exc).__name__, exc)
        raise HTTPException(status_code=500, detail="Internal Server Error") from exc


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Get user by ID."""

    try:
        user = await crud_user.get_user(session=db, user_id=user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        return UserResponse(id=user.id, username=user.username, created_at=user.created_at.isoformat())
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to get user %s: %s: %s", user_id, type(exc).__name__, exc)
        raise HTTPException(status_code=500, detail="Internal Server Error") from exc

