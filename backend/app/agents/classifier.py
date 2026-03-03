"""Classifier Agent — fast, lightweight classification during ingestion.

Uses GLM-4.7 (CLASSIFICATION model type) for quick LLM-based classification,
with a URL-pattern rule-based fallback if the LLM call fails.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.schemas.agent_schemas import ClassificationResult
from app.services.llm_service import LLMService, ModelType

logger = logging.getLogger(__name__)

# ── Prompt ───────────────────────────────────────────────────

CLASSIFICATION_SYSTEM_PROMPT = """You are a fast AI/ML resource classifier. Given a resource title, source, URL, and brief description, classify it immediately.

Always respond with valid JSON matching this exact schema — no markdown fences, no extra text:
{
  "category": "paper|tool|model|dataset|framework|article",
  "priority": "critical|high|medium|low",
  "tags": ["tag1", "tag2", "tag3"]
}

Rules for priority:
- critical: Groundbreaking work, state-of-the-art, viral (>5k stars, >100 citations)
- high: Important advancement, useful tool, notable release (>1k stars, >50 citations)
- medium: Interesting but incremental, niche audience
- low: Minor update, tangentially related, low novelty"""

CLASSIFICATION_USER_PROMPT = """Classify this resource:

Title: {title}
Source: {source}
URL: {url}
Description: {description}

Return the JSON classification."""

# ── Rule-based fallback ──────────────────────────────────────

_URL_RULES: list[tuple[str, str, list[str]]] = [
    ("arxiv.org", "paper", ["research", "machine-learning", "deep-learning"]),
    ("github.com", "tool", ["open-source", "software", "development"]),
    ("huggingface.co/datasets", "dataset", ["data", "machine-learning", "benchmark"]),
    ("huggingface.co", "model", ["machine-learning", "nlp", "transformers"]),
    ("producthunt.com", "tool", ["product", "startup", "ai-tool"]),
    ("medium.com", "article", ["blog", "tutorial", "ai"]),
    ("towardsdatascience.com", "article", ["data-science", "tutorial", "machine-learning"]),
]


def _rule_based_classify(url: str, title: str) -> ClassificationResult:
    """Fallback classification using URL patterns."""
    url_lower = url.lower()
    title_lower = title.lower()

    for pattern, category, default_tags in _URL_RULES:
        if pattern in url_lower:
            # Refine tags based on title keywords
            extra_tags = []
            if "llm" in title_lower or "language model" in title_lower:
                extra_tags.append("llm")
            if "vision" in title_lower or "image" in title_lower:
                extra_tags.append("computer-vision")
            if "diffusion" in title_lower:
                extra_tags.append("diffusion")

            tags = (extra_tags + default_tags)[:3]
            return ClassificationResult(
                category=category,
                priority="medium",
                tags=tags,
            )

    # Ultimate fallback
    return ClassificationResult(
        category="article",
        priority="low",
        tags=["ai", "general"],
    )


# ── Agent ────────────────────────────────────────────────────


class ClassifierAgent:
    """Fast classifier that runs on every new resource during ingestion.

    Uses GLM-4.7 for speed. Falls back to rule-based URL pattern matching
    if the LLM fails.
    """

    def __init__(self):
        self.llm = LLMService()

    async def classify(self, resource_data: dict) -> ClassificationResult:
        """Classify a resource and return category + priority + tags.

        Args:
            resource_data: Dict with keys ``title``, ``source``, ``url``,
                and optionally ``description``.

        Returns:
            Validated ``ClassificationResult`` instance.
        """
        title = resource_data.get("title", "")
        url = resource_data.get("url", "")

        prompt = CLASSIFICATION_USER_PROMPT.format(
            title=title,
            source=resource_data.get("source", "unknown"),
            url=url,
            description=(resource_data.get("description") or "")[:2000],
        )

        try:
            result: ClassificationResult = await self.llm.complete(
                prompt=prompt,
                model_type=ModelType.CLASSIFICATION,
                response_format=ClassificationResult,
                temperature=0.2,
                max_tokens=300,
                system_prompt=CLASSIFICATION_SYSTEM_PROMPT,
            )
            logger.info(
                "Classified '%s' → category=%s priority=%s tags=%s",
                title[:60],
                result.category,
                result.priority,
                result.tags,
            )
            return result

        except Exception as exc:
            logger.warning(
                "LLM classification failed for '%s': %s — using rule-based fallback",
                title[:60],
                exc,
            )
            result = _rule_based_classify(url, title)
            logger.info(
                "Rule-based classification for '%s' → category=%s tags=%s",
                title[:60],
                result.category,
                result.tags,
            )
            return result
