"""LLM Service — wrapper for NVIDIA NIM API (OpenAI-compatible)."""

from __future__ import annotations

import logging
from typing import Optional

import httpx
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings

logger = logging.getLogger(__name__)

MODEL_MAP = {
    "primary": settings.primary_model,
    "fallback": settings.fallback_model,
    "analysis": settings.analysis_model,
    "content": settings.content_model,
}


class LLMService:
    """OpenAI-compatible client for NVIDIA NIM API with retry and fallback."""

    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=settings.nvidia_api_key,
            base_url=settings.nvidia_base_url,
            http_client=httpx.AsyncClient(timeout=120),
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def generate(
        self,
        prompt: str,
        model_key: str = "primary",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        system_prompt: Optional[str] = None,
    ) -> str:
        """Generate text using NVIDIA NIM API with automatic retry."""
        model = MODEL_MAP.get(model_key, settings.primary_model)

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            response = await self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            content = response.choices[0].message.content or ""
            logger.debug("LLM response (model=%s, tokens=%d): %s…", model, len(content), content[:100])
            return content.strip()

        except Exception as e:
            logger.warning("LLM call failed (model=%s): %s — trying fallback", model, e)
            # Fallback to secondary model
            if model_key != "fallback":
                return await self._fallback_generate(prompt, temperature, max_tokens, system_prompt)
            raise

    async def _fallback_generate(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int,
        system_prompt: Optional[str],
    ) -> str:
        """Fallback to the secondary model."""
        fallback_model = settings.fallback_model
        logger.info("Falling back to model: %s", fallback_model)

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = await self.client.chat.completions.create(
            model=fallback_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return (response.choices[0].message.content or "").strip()
