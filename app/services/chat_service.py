"""Chat service: streaming responses + memory extraction."""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any, AsyncIterator, Iterable

from app.core.events import MemoryUpdateEvent, get_event_bus
from app.core.llm.factory import get_llm_client
from app.core.logger import get_logger
from app.crud import crud_conversation, crud_memory, crud_user
from app.db.session import AsyncSessionLocal
from app.models.conversation import RoleEnum
from app.services.embedding_service import EmbeddingService

logger = get_logger("shiy.services.chat")


class ChatService:
    """Chat orchestration service for Shiy."""

    def __init__(self) -> None:
        """Initialize LLM client via factory."""

        self._client = get_llm_client()
        # Initialize embedding service (may fail if API key not configured, that's OK)
        try:
            self._embedding_service = EmbeddingService()
        except (ValueError, Exception) as exc:
            logger.warning("Embedding service not available: %s (new memories will not have embeddings)", exc)
            self._embedding_service = None

    async def retrieve_memories(
        self,
        *,
        user_id: uuid.UUID,
        query: str,
        limit: int = 10,
        min_importance: int | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve user's memories from database for context injection.

        Returns a list of memory dicts with 'content', 'importance', 'memory_type', 'meta_data' keys.
        """

        try:
            if not self._embedding_service:
                logger.warning("Embedding service unavailable; skip vector memory retrieval: user_id=%s", user_id)
                return []

            query_embedding = await self._embedding_service.embed_text(query)
            async with AsyncSessionLocal() as session:
                memories = await crud_memory.search_memories_by_vector(
                    session,
                    user_id=user_id,
                    query_embedding=query_embedding,
                    limit=limit,
                    memory_type=None,
                    min_importance=min_importance,
                )

                # Convert MemoryEntry objects to dict format expected by generate_response
                result: list[dict[str, Any]] = []
                for mem in memories:
                    result.append(
                        {
                            "content": mem.content,
                            "importance": mem.importance,
                            "memory_type": mem.memory_type,
                            "meta_data": mem.meta_data,
                        }
                    )

                if result:
                    logger.debug("检索到 %s 条记忆用于上下文注入：user_id=%s", len(result), user_id)
                return result
        except Exception as exc:
            logger.exception("检索记忆失败：user_id=%s, %s: %s", user_id, type(exc).__name__, exc)
            # Don't raise; memory retrieval failure should not break chat flow
            return []

    async def generate_response(
        self,
        *,
        user_id: uuid.UUID,
        message: str,
        context_memories: Iterable[dict[str, Any]] | None = None,
        model: str | None = None,
    ) -> AsyncIterator[str]:
        """Stream assistant response for a user message."""

        try:
            system_prompt = (
                "你叫“小拾/Shiy”，是一位记忆拾荒者。"
                "语气温润、简洁、有同理心。"
                "你会在回应中自然地融入对用户的理解与关怀。"
                "若提供了用户的过往记忆线索，请将它们自然融入回答，不要提及“记忆/上下文/检索”等术语。"
            )

            messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]

            memories_text = self._format_context_memories(context_memories)
            if memories_text:
                messages.append(
                    {
                        "role": "system",
                        "content": f"（你对用户的一些线索）\n{memories_text}",
                    }
                )

            messages.append({"role": "user", "content": message})

            async for chunk in self._client.stream_chat(messages=messages, model=model or None):
                yield chunk
        except Exception as exc:
            logger.exception("generate_response failed: %s: %s", type(exc).__name__, exc)
            raise

    async def save_conversation(
        self,
        *,
        user_id: uuid.UUID,
        user_message: str,
        assistant_message: str,
    ) -> None:
        """Save user and assistant messages to conversation history."""

        try:
            async with AsyncSessionLocal() as session:
                # Ensure user exists
                await crud_user.get_or_create_user(session, user_id=user_id)

                # Save user message
                await crud_conversation.create_conversation(
                    session,
                    user_id=user_id,
                    role=RoleEnum.user,
                    content=user_message,
                )

                # Save assistant message
                await crud_conversation.create_conversation(
                    session,
                    user_id=user_id,
                    role=RoleEnum.assistant,
                    content=assistant_message,
                )

                logger.debug("Conversation saved: user_id=%s", user_id)
        except Exception as exc:
            logger.exception("Failed to save conversation: %s: %s", type(exc).__name__, exc)
            # Don't raise; conversation saving failure should not break chat flow

    def _should_extract_memories(self, *, user_message: str, assistant_message: str) -> bool:
        """Determine if a conversation turn likely contains extractable memories.

        Uses simple heuristics to avoid unnecessary LLM calls for trivial conversations.
        """

        # # Skip if messages are too short (likely greetings or simple acknowledgments)
        # if len(user_message.strip()) < 10 or len(assistant_message.strip()) < 10:
        #     return False

        # Skip common greeting/acknowledgment patterns
        greeting_patterns = [
            "你好",
            "hello",
            "hi",
            "谢谢",
            "thanks",
            "不客气",
            "好的",
            "ok",
            "okay",
            "嗯",
            "是的",
            "对",
        ]
        user_lower = user_message.lower().strip()
        if any(pattern in user_lower for pattern in greeting_patterns) and len(user_message.strip()) < 20:
            return False

        # If message contains personal information indicators, likely worth extracting
        personal_indicators = [
            "我",
            "我的",
            "喜欢",
            "不喜欢",
            "讨厌",
            "爱",
            "习惯",
            "经常",
            "总是",
            "从不",
            "偏好",
            "prefer",
            "like",
            "dislike",
            "hate",
            "love",
        ]
        if any(indicator in user_message for indicator in personal_indicators):
            return True

        # Default: extract for longer conversations (likely contain information)
        return len(user_message.strip()) > 30 or len(assistant_message.strip()) > 50

    async def extract_and_store_memories(
        self,
        *,
        user_id: uuid.UUID,
        user_message: str,
        assistant_message: str,
    ) -> None:
        """Extract memories from a turn and store them. Failures must not impact chat reply.

        Only extracts if the conversation likely contains valuable information (see _should_extract_memories).
        """

        # Quick check: skip extraction for trivial conversations
        if not self._should_extract_memories(user_message=user_message, assistant_message=assistant_message):
            logger.debug("跳过记忆提取（对话内容可能不包含有价值信息）：user_id=%s", user_id)
            return

        try:
            if not self._embedding_service:
                logger.warning("Embedding service unavailable; skip memory storing (vector-first mode): user_id=%s", user_id)
                return

            prompt = (
                "请分析以下一轮对话，提炼出用户的可长期记忆的事实/偏好/事件。"
                "只输出严格 JSON。允许返回单个对象或对象数组。"
                "字段要求：content (string), importance (1-10), type (string: fact/preference/event), meta_data (object，可为空)。\n\n"
                f"用户：{user_message}\n"
                f"助手：{assistant_message}\n"
            )

            data = await self._client.extract_json(prompt=prompt)

            items: list[dict[str, Any]]
            if isinstance(data, list):
                items = [x for x in data if isinstance(x, dict)]
            elif isinstance(data, dict):
                items = [data]
            else:
                raise ValueError(f"Unexpected JSON payload type: {type(data).__name__}")

            async with AsyncSessionLocal() as session:
                # Ensure user exists before storing memories (fixes foreign key constraint)
                await crud_user.get_or_create_user(session, user_id=user_id)

                stored_count = 0
                skipped_count = 0

                for item in items:
                    content = str(item.get("content", "")).strip()
                    if not content:
                        continue

                    # Vector-first: compute embedding first, then use vector similarity for dedupe.
                    embedding = await self._embedding_service.embed_text(content)

                    similar = await crud_memory.find_similar_memory_by_vector(
                        session,
                        user_id=user_id,
                        embedding=embedding,
                        max_distance=0.12,
                    )
                    if similar is not None:
                        skipped_count += 1
                        logger.debug("跳过相似记忆（向量去重）：new=%s | existing_id=%s", content[:50], similar.id)
                        continue

                    importance = int(item.get("importance", 3))
                    if importance < 1:
                        importance = 1
                    if importance > 10:
                        importance = 10

                    memory_type = str(item.get("type", item.get("memory_type", "fact"))).strip() or "fact"
                    meta_data = item.get("meta_data") or {}
                    if not isinstance(meta_data, dict):
                        meta_data = {"raw": meta_data}

                    await crud_memory.create_memory_entry(
                        session,
                        user_id=user_id,
                        content=content,
                        importance=importance,
                        memory_type=memory_type,
                        meta_data=meta_data,
                        embedding=embedding,
                    )
                    stored_count += 1

            # Publish memory update event if new memories were stored
            if stored_count > 0:
                total_count = await crud_memory.count_memories_by_user(session, user_id=user_id)
                event = MemoryUpdateEvent(user_id=user_id, count=total_count)
                await get_event_bus().publish(event)
                logger.debug("Published memory update event: user_id=%s, total_count=%s", user_id, total_count)

            logger.info(
                "记忆提取完成：user_id=%s, 提取=%s, 存储=%s, 跳过重复=%s",
                user_id,
                len(items),
                stored_count,
                skipped_count,
            )

        except asyncio.TimeoutError:
            logger.warning("记忆提取超时：user_id=%s", user_id)
        except json.JSONDecodeError:
            logger.warning("记忆提取解析失败（非 JSON）：user_id=%s", user_id)
        except Exception as exc:
            logger.exception("记忆提取/入库失败：%s: %s", type(exc).__name__, exc)

    def _format_context_memories(self, memories: Iterable[dict[str, Any]] | None) -> str:
        """Format retrieved memories into natural hint text."""

        if not memories:
            return ""

        lines: list[str] = []
        for m in memories:
            if not isinstance(m, dict):
                continue
            content = str(m.get("content", "")).strip()
            if not content:
                continue
            lines.append(f"- {content}")

        return "\n".join(lines)


