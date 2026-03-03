"""LLM Service — production-grade wrapper for NVIDIA NIM API (OpenAI-compatible).

Features:
- Model routing by task type (SUMMARIZATION, CLASSIFICATION, DEEP_ANALYSIS, CONTENT_DRAFTING)
- Automatic retry with exponential backoff (3 retries)
- Fallback model chain per task type
- Rate limiting via async semaphore
- Redis response caching with 1-hour TTL
- Structured JSON output parsing with Pydantic validation
- Streaming support for long responses
- Token usage tracking and logging
"""

from __future__ import annotations

import asyncio
import enum
import hashlib
import json
import logging
import time
from typing import Any, AsyncGenerator, Dict, Optional, Type, TypeVar

import httpx
from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


# ── Model Routing ────────────────────────────────────────────


class ModelType(str, enum.Enum):
    """Task-specific model routing."""

    SUMMARIZATION = "SUMMARIZATION"
    CLASSIFICATION = "CLASSIFICATION"
    DEEP_ANALYSIS = "DEEP_ANALYSIS"
    CONTENT_DRAFTING = "CONTENT_DRAFTING"


# Primary model + ordered fallback chain for each task type.
MODEL_CHAINS: Dict[ModelType, list[str]] = {
    ModelType.SUMMARIZATION: [
        settings.primary_model,        # moonshotai/kimi-k2.5
        settings.analysis_model,       # deepseek-ai/deepseek-r1
        settings.fallback_model,       # z-ai/glm-4.7
    ],
    ModelType.CLASSIFICATION: [
        settings.fallback_model,       # z-ai/glm-4.7  (fast)
        settings.primary_model,        # moonshotai/kimi-k2.5
    ],
    ModelType.DEEP_ANALYSIS: [
        settings.analysis_model,       # deepseek-ai/deepseek-r1
        settings.primary_model,        # moonshotai/kimi-k2.5
        settings.fallback_model,       # z-ai/glm-4.7
    ],
    ModelType.CONTENT_DRAFTING: [
        settings.content_model,        # meta/llama-3.3-70b-instruct
        settings.primary_model,        # moonshotai/kimi-k2.5
        settings.fallback_model,       # z-ai/glm-4.7
    ],
}


# ── Helpers ──────────────────────────────────────────────────


def _cache_key(model: str, prompt: str, temperature: float) -> str:
    """Deterministic cache key from request parameters."""
    raw = f"{model}:{prompt}:{temperature}"
    return f"llm:cache:{hashlib.sha256(raw.encode()).hexdigest()}"


def _extract_json(text: str) -> str:
    """Extract the first JSON object or array from text that may contain markdown fences."""
    text = text.strip()

    # Strip markdown code fences
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first line (```json or ```) and last line (```)
        start = 1
        end = len(lines)
        for i in range(len(lines) - 1, 0, -1):
            if lines[i].strip() == "```":
                end = i
                break
        text = "\n".join(lines[start:end]).strip()

    # Find first { or [
    for i, ch in enumerate(text):
        if ch in ("{", "["):
            # Find matching closing bracket
            depth = 0
            open_ch = ch
            close_ch = "}" if ch == "{" else "]"
            for j in range(i, len(text)):
                if text[j] == open_ch:
                    depth += 1
                elif text[j] == close_ch:
                    depth -= 1
                    if depth == 0:
                        return text[i : j + 1]
            # If no matching close found, return from opening bracket
            return text[i:]

    return text


# ── Token Usage Tracker ──────────────────────────────────────


class _TokenTracker:
    """Simple in-memory token usage tracker."""

    def __init__(self):
        self._total_prompt = 0
        self._total_completion = 0
        self._call_count = 0

    def record(self, prompt_tokens: int, completion_tokens: int, model: str):
        self._total_prompt += prompt_tokens
        self._total_completion += completion_tokens
        self._call_count += 1
        logger.info(
            "Token usage [%s] prompt=%d completion=%d (cumulative: %d calls, %d total tokens)",
            model,
            prompt_tokens,
            completion_tokens,
            self._call_count,
            self._total_prompt + self._total_completion,
        )

    @property
    def stats(self) -> Dict[str, int]:
        return {
            "total_prompt_tokens": self._total_prompt,
            "total_completion_tokens": self._total_completion,
            "total_tokens": self._total_prompt + self._total_completion,
            "total_calls": self._call_count,
        }


# ── Redis Cache Wrapper ──────────────────────────────────────


class _RedisCache:
    """Async Redis cache wrapper. Degrades gracefully if Redis is unavailable."""

    def __init__(self):
        self._redis = None
        self._available = True

    async def _get_redis(self):
        if not self._available:
            return None
        if self._redis is None:
            try:
                import redis.asyncio as aioredis

                self._redis = aioredis.from_url(
                    settings.redis_url,
                    decode_responses=True,
                    socket_connect_timeout=2,
                )
                await self._redis.ping()
            except Exception as exc:
                logger.warning("Redis not available for LLM caching: %s", exc)
                self._available = False
                self._redis = None
                return None
        return self._redis

    async def get(self, key: str) -> Optional[str]:
        r = await self._get_redis()
        if r is None:
            return None
        try:
            return await r.get(key)
        except Exception:
            return None

    async def set(self, key: str, value: str, ttl: int) -> None:
        r = await self._get_redis()
        if r is None:
            return
        try:
            await r.set(key, value, ex=ttl)
        except Exception:
            pass


# ── LLM Service ──────────────────────────────────────────────


class LLMService:
    """Production-grade OpenAI-compatible client for NVIDIA NIM API.

    Usage::

        llm = LLMService()

        # Simple text completion
        text = await llm.complete("Summarize this paper: ...")

        # Structured output with Pydantic validation
        from app.schemas.agent_schemas import AnalysisResult
        result = await llm.complete(
            prompt="...",
            model_type=ModelType.SUMMARIZATION,
            response_format=AnalysisResult,
        )

        # Streaming
        async for chunk in llm.stream("Generate a long article about..."):
            print(chunk, end="")
    """

    def __init__(self):
        self._client = AsyncOpenAI(
            api_key=settings.nvidia_api_key,
            base_url=settings.nvidia_base_url,
            http_client=httpx.AsyncClient(timeout=120),
        )
        self._semaphore = asyncio.Semaphore(settings.llm_max_concurrent)
        self._cache = _RedisCache()
        self._tokens = _TokenTracker()

    # ── Public API ───────────────────────────────────────────

    async def complete(
        self,
        prompt: str,
        model_type: ModelType = ModelType.SUMMARIZATION,
        response_format: Optional[Type[T]] = None,
        temperature: float = 0.3,
        max_tokens: int = 2000,
        system_prompt: Optional[str] = None,
        use_cache: bool = True,
    ) -> Any:
        """Generate a completion, optionally validated against a Pydantic model.

        Returns:
            - If ``response_format`` is provided: a validated Pydantic instance.
            - Otherwise: the raw response string.
        """
        chain = MODEL_CHAINS.get(model_type, MODEL_CHAINS[ModelType.SUMMARIZATION])

        last_error: Optional[Exception] = None
        for model in chain:
            try:
                text = await self._call_with_retry(
                    prompt=prompt,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    system_prompt=system_prompt,
                    use_cache=use_cache,
                )

                if response_format is not None:
                    return self._parse_structured(text, response_format)

                return text

            except Exception as exc:
                last_error = exc
                logger.warning(
                    "Model %s failed for %s: %s — trying next in chain",
                    model,
                    model_type.value,
                    exc,
                )

        raise RuntimeError(
            f"All models in {model_type.value} chain exhausted. "
            f"Last error: {last_error}"
        )

    async def stream(
        self,
        prompt: str,
        model_type: ModelType = ModelType.CONTENT_DRAFTING,
        temperature: float = 0.7,
        max_tokens: int = 4000,
        system_prompt: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """Stream tokens for long-form generation."""
        model = MODEL_CHAINS[model_type][0]
        messages = self._build_messages(prompt, system_prompt)

        async with self._semaphore:
            response = await self._client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )

            async for chunk in response:
                delta = chunk.choices[0].delta
                if delta and delta.content:
                    yield delta.content

    @property
    def token_stats(self) -> Dict[str, int]:
        """Return cumulative token usage statistics."""
        return self._tokens.stats

    # ── Internal Helpers ─────────────────────────────────────

    @staticmethod
    def _build_messages(
        prompt: str, system_prompt: Optional[str] = None
    ) -> list[dict]:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        return messages

    async def _call_with_retry(
        self,
        prompt: str,
        model: str,
        temperature: float,
        max_tokens: int,
        system_prompt: Optional[str],
        use_cache: bool,
    ) -> str:
        """Single-model call with caching, rate-limiting, and retry."""

        # ── Cache check ──────────────────────────────────────
        key = _cache_key(model, prompt, temperature)
        if use_cache:
            cached = await self._cache.get(key)
            if cached is not None:
                logger.debug("Cache HIT for model=%s", model)
                return cached

        # ── Rate-limited API call with retries ───────────────
        text = await self._api_call(prompt, model, temperature, max_tokens, system_prompt)

        # ── Cache store ──────────────────────────────────────
        if use_cache:
            await self._cache.set(key, text, settings.llm_cache_ttl_seconds)

        return text

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((Exception,)),
        reraise=True,
    )
    async def _api_call(
        self,
        prompt: str,
        model: str,
        temperature: float,
        max_tokens: int,
        system_prompt: Optional[str],
    ) -> str:
        """Raw OpenAI-compatible API call with semaphore rate-limiting."""
        messages = self._build_messages(prompt, system_prompt)

        async with self._semaphore:
            t0 = time.perf_counter()
            response = await self._client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            elapsed = time.perf_counter() - t0

        content = (response.choices[0].message.content or "").strip()

        # ── Token tracking ───────────────────────────────────
        if response.usage:
            self._tokens.record(
                prompt_tokens=response.usage.prompt_tokens or 0,
                completion_tokens=response.usage.completion_tokens or 0,
                model=model,
            )

        logger.debug(
            "LLM OK model=%s elapsed=%.1fs tokens=%d",
            model,
            elapsed,
            len(content),
        )

        return content

    @staticmethod
    def _parse_structured(text: str, schema: Type[T]) -> T:
        """Parse and validate JSON output against a Pydantic schema."""
        json_str = _extract_json(text)
        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"LLM response is not valid JSON: {exc}\nRaw: {text[:500]}"
            ) from exc

        try:
            return schema.model_validate(data)
        except ValidationError as exc:
            raise ValueError(
                f"LLM JSON does not match {schema.__name__}: {exc}\nData: {json.dumps(data)[:500]}"
            ) from exc
