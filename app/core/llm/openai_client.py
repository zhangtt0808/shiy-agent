"""OpenAI-compatible LLM client implementation."""

from __future__ import annotations

import json
import re
from typing import Any, AsyncIterator

from openai import AsyncOpenAI

from app.core.config import settings
from app.core.llm.base import BaseLLMClient
from app.core.logger import get_logger

logger = get_logger("shiy.llm.openai")


class OpenAIClient(BaseLLMClient):
    """OpenAI-compatible client (works with SiliconFlow OpenAI-style API)."""

    def __init__(self) -> None:
        """Initialize OpenAI client from settings."""

        self._client = AsyncOpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url)
        self._model = settings.openai_model

    async def stream_chat(self, *, messages: list[dict[str, str]], **kwargs: Any) -> AsyncIterator[str]:
        """Stream assistant output chunks for a chat conversation."""

        try:
            model = kwargs.get("model") or self._model
            temperature = float(kwargs.get("temperature", 0.2))
            max_tokens = kwargs.get("max_tokens", None)

            params: dict[str, Any] = {
                "model": model,
                "messages": messages,
                "stream": True,
                "temperature": temperature,
            }
            if max_tokens is not None:
                params["max_tokens"] = int(max_tokens)

            logger.debug(
                "OpenAI-compatible stream_chat request: base_url=%s model=%s temperature=%s max_tokens=%s",
                getattr(self._client, "base_url", None),
                model,
                temperature,
                max_tokens,
            )

            stream = await self._client.chat.completions.create(**params)
            async for event in stream:
                delta = event.choices[0].delta
                chunk = getattr(delta, "content", None)
                if chunk:
                    yield chunk
        except Exception as exc:
            self._log_openai_exception("stream_chat", exc)
            raise

    async def extract_json(self, *, prompt: str, **kwargs: Any) -> dict[str, Any] | list[dict[str, Any]]:
        """Call the model and parse JSON (object or array) from its response."""

        try:
            model = kwargs.get("model") or self._model
            temperature = float(kwargs.get("temperature", 0.0))
            max_tokens = kwargs.get("max_tokens", None)

            params: dict[str, Any] = {
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": "请只输出 JSON，不要输出任何额外文本。若无法确定字段，请给出合理默认值。",
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": temperature,
            }
            if max_tokens is not None:
                params["max_tokens"] = int(max_tokens)

            logger.debug(
                "OpenAI-compatible extract_json request: base_url=%s model=%s temperature=%s max_tokens=%s",
                getattr(self._client, "base_url", None),
                model,
                temperature,
                max_tokens,
            )

            resp = await self._client.chat.completions.create(**params)
            text = (resp.choices[0].message.content or "").strip()
            return self._parse_json(text)
        except Exception as exc:
            self._log_openai_exception("extract_json", exc)
            raise

    def _parse_json(self, text: str) -> dict[str, Any] | list[dict[str, Any]]:
        """Parse JSON (object or array) from model output (supports fenced code blocks).

        Returns dict, list[dict], or raises ValueError if none found.
        """

        # 1) Try direct JSON parse (could be object or array)
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parsed
            if isinstance(parsed, list):
                # Return array if all items are dicts, otherwise return first dict
                if all(isinstance(item, dict) for item in parsed):
                    return parsed
                if len(parsed) > 0 and isinstance(parsed[0], dict):
                    return parsed[0]
        except json.JSONDecodeError:
            pass

        # 2) Extract from ```json ... ``` or ``` ... ```
        fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
        if fenced:
            candidate = fenced.group(1).strip()
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    return parsed
                if isinstance(parsed, list) and all(isinstance(item, dict) for item in parsed):
                    return parsed
                if isinstance(parsed, list) and len(parsed) > 0 and isinstance(parsed[0], dict):
                    return parsed[0]
            except json.JSONDecodeError:
                pass

        # 3) Find first complete JSON object {...} by matching braces
        start = text.find("{")
        if start != -1:
            # Try to find the matching closing brace
            brace_count = 0
            for i in range(start, len(text)):
                if text[i] == "{":
                    brace_count += 1
                elif text[i] == "}":
                    brace_count -= 1
                    if brace_count == 0:
                        candidate = text[start : i + 1]
                        try:
                            parsed = json.loads(candidate)
                            if isinstance(parsed, dict):
                                return parsed
                            if isinstance(parsed, list) and all(isinstance(item, dict) for item in parsed):
                                return parsed
                        except json.JSONDecodeError:
                            break

        # 4) Try to find JSON array [...]
        start = text.find("[")
        if start != -1:
            bracket_count = 0
            for i in range(start, len(text)):
                if text[i] == "[":
                    bracket_count += 1
                elif text[i] == "]":
                    bracket_count -= 1
                    if bracket_count == 0:
                        candidate = text[start : i + 1]
                        try:
                            parsed = json.loads(candidate)
                            if isinstance(parsed, list) and all(isinstance(item, dict) for item in parsed):
                                return parsed
                        except json.JSONDecodeError:
                            break

        raise ValueError(f"无法从模型输出解析 JSON: {text[:200]}")

    def _log_openai_exception(self, op: str, exc: Exception) -> None:
        """Log vendor exception details with hints for OpenAI-compatible providers."""

        # The OpenAI SDK exceptions often expose `status_code` and `body`.
        status_code = getattr(exc, "status_code", None)
        body = getattr(exc, "body", None)

        if status_code is not None or body is not None:
            logger.exception(
                "%s failed: %s: %s | status_code=%s body=%s",
                op,
                type(exc).__name__,
                exc,
                status_code,
                body,
            )
        else:
            logger.exception("%s failed: %s: %s", op, type(exc).__name__, exc)


