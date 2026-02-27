"""Strategist Agent — generates platform-specific content ideas from resources."""

from __future__ import annotations

import json
import logging
from typing import Optional

from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)

STRATEGY_PROMPT = """You are a content strategist for AI/ML thought leadership.
Given the following resource, generate content ideas for the specified platforms.

Resource:
Title: {title}
Summary: {summary}
Key Insights: {key_insights}

Target platforms: {platforms}
Tone: {tone}
{additional_instructions}

For EACH platform, generate a content idea with:
- title: Engaging headline
- hook: Opening line that grabs attention
- body: Full draft content appropriate for the platform
- hashtags: Relevant hashtags (comma-separated)

Platform guidelines:
- twitter: Max 280 chars for hook, punchy and concise, thread-friendly
- linkedin: Professional, thought-leadership, 1000-1500 words
- medium: Long-form, tutorial-style, 2000+ words with headers

Respond in this JSON format:
{{
  "ideas": [
    {{
      "platform": "twitter",
      "title": "...",
      "hook": "...",
      "body": "...",
      "hashtags": "#AI, #ML, ..."
    }}
  ]
}}"""


class StrategistAgent:
    """Generates platform-specific content ideas from analyzed resources."""

    def __init__(self):
        self.llm = LLMService()

    async def generate_ideas(
        self,
        resource_data: dict,
        platforms: list[str] | None = None,
        tone: str = "professional",
        additional_instructions: Optional[str] = None,
    ) -> list[dict]:
        """Generate content ideas for given platforms."""
        platforms = platforms or ["twitter", "linkedin", "medium"]

        prompt = STRATEGY_PROMPT.format(
            title=resource_data.get("title", ""),
            summary=resource_data.get("summary", ""),
            key_insights=resource_data.get("key_insights", ""),
            platforms=", ".join(platforms),
            tone=tone,
            additional_instructions=f"Additional instructions: {additional_instructions}" if additional_instructions else "",
        )

        try:
            response = await self.llm.generate(
                prompt=prompt,
                model_key="content",
                temperature=0.7,
                max_tokens=4000,
            )

            result = json.loads(response)
            ideas = result.get("ideas", [])
            logger.info("Generated %d content ideas for '%s'", len(ideas), resource_data.get("title"))
            return ideas
        except Exception as e:
            logger.error("Content generation failed for '%s': %s", resource_data.get("title"), e, exc_info=True)
            raise
