"""Memory entry model (extracted facts)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.models.base import Base
from app.core.config import settings


def _json_type() -> Any:
    """Return JSONB for Postgres, otherwise a generic JSON type (e.g., SQLite)."""

    if "postgresql" in settings.database_url or "postgres" in settings.database_url:
        return JSONB
    return JSON


class MemoryEntry(Base):
    """A distilled memory extracted by Shiy."""

    __tablename__ = "memory_entries"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    content: Mapped[str] = mapped_column(Text, nullable=False)
    importance: Mapped[int] = mapped_column(Integer, nullable=False)
    memory_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    meta_data: Mapped[dict[str, Any]] = mapped_column(_json_type(), nullable=False, default=dict)

    # Vector embedding for semantic search (pgvector)
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(settings.embedding_dimensions),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(backref="memory_entries")  # type: ignore[name-defined]

    __table_args__ = (
        CheckConstraint("importance >= 1 AND importance <= 10", name="ck_memory_importance_1_10"),
    )


