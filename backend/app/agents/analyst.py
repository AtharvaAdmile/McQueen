"""Analyst Agent — enriches resources with LLM-powered deep analysis.

Sends title + truncated raw_content to Kimi K2.5 (SUMMARIZATION model),
validates the structured JSON response against ``AnalysisResult``,
auto-creates missing tags, and updates the resource in the database.
"""

from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.resource import Resource, ResourceCategory, ResourcePriority, ResourceStatus
from app.models.tag import Tag, ResourceTag
from app.schemas.agent_schemas import AnalysisResult
from app.services.llm_service import LLMService, ModelType

logger = logging.getLogger(__name__)

# ── Prompt ───────────────────────────────────────────────────

ANALYSIS_SYSTEM_PROMPT = """You are an expert AI/ML research analyst. You will be given a resource (paper, tool, model, dataset, article, etc.) and must produce a structured analysis.

Always respond with valid JSON matching this exact schema — no markdown fences, no extra text:
{
  "summary": "2-3 sentence summary of what this is and why it matters",
  "key_insights": ["insight1", "insight2", "insight3"],
  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
  "category_suggestion": "paper|tool|model|dataset|framework|article",
  "priority_suggestion": "critical|high|medium|low",
  "priority_reason": "why this priority level",
  "content_ideas": [
    {"title": "...", "platform": "twitter|linkedin|medium", "type": "thread|post|article", "angle": "..."}
  ],
  "related_topics": ["topic1", "topic2"],
  "target_audience": "researchers|developers|beginners|all"
}"""

ANALYSIS_USER_PROMPT = """Analyze this resource:

Title: {title}
Source: {source}
Content:
{content}

Provide your analysis as the specified JSON object."""

# Maximum characters to send (roughly ~4000 tokens)
_MAX_CONTENT_CHARS = 12000


class AnalystAgent:
    """Uses LLM to analyze, summarize, tag, and enrich resources.

    Can operate in two modes:
    - **Standalone** (no DB): returns a validated ``AnalysisResult``.
    - **With DB session**: also persists tags and updates the resource record.
    """

    def __init__(self, db: Optional[AsyncSession] = None):
        self.llm = LLMService()
        self.db = db

    async def analyze(self, resource_data: dict) -> AnalysisResult:
        """Analyze a resource and return a validated AnalysisResult.

        Args:
            resource_data: Dict with keys ``title``, ``source``, ``raw_content``
                (or ``description``).

        Returns:
            Validated ``AnalysisResult`` instance.
        """
        content = (
            resource_data.get("raw_content")
            or resource_data.get("description")
            or ""
        )[:_MAX_CONTENT_CHARS]

        prompt = ANALYSIS_USER_PROMPT.format(
            title=resource_data.get("title", "Untitled"),
            source=resource_data.get("source", "unknown"),
            content=content,
        )

        try:
            result: AnalysisResult = await self.llm.complete(
                prompt=prompt,
                model_type=ModelType.SUMMARIZATION,
                response_format=AnalysisResult,
                temperature=0.3,
                max_tokens=2000,
                system_prompt=ANALYSIS_SYSTEM_PROMPT,
            )
            logger.info(
                "Analyzed resource: '%s' → priority=%s, %d tags",
                resource_data.get("title"),
                result.priority_suggestion,
                len(result.tags),
            )
            return result

        except Exception as exc:
            logger.error(
                "Analysis failed for '%s': %s",
                resource_data.get("title"),
                exc,
                exc_info=True,
            )
            raise

    async def analyze_and_persist(self, resource: Resource) -> AnalysisResult:
        """Analyze a resource and persist the results to the database.

        Requires ``self.db`` to be set.
        """
        if self.db is None:
            raise RuntimeError("AnalystAgent.analyze_and_persist requires a DB session")

        result = await self.analyze({
            "title": resource.title,
            "source": resource.source,
            "raw_content": resource.raw_content or resource.summary or "",
        })

        # ── Update resource fields ───────────────────────────
        resource.summary = result.summary
        resource.status = ResourceStatus.SUMMARIZED

        # Map category suggestion
        cat_map = {v.value: v for v in ResourceCategory}
        if result.category_suggestion in cat_map:
            resource.category = cat_map[result.category_suggestion]

        # Map priority suggestion
        prio_map = {v.value: v for v in ResourcePriority}
        if result.priority_suggestion in prio_map:
            resource.priority = prio_map[result.priority_suggestion]

        # Store insights and content ideas in metadata
        resource.metadata_json = resource.metadata_json or {}
        resource.metadata_json["key_insights"] = result.key_insights
        resource.metadata_json["content_ideas"] = [
            idea.model_dump() for idea in result.content_ideas
        ]
        resource.metadata_json["related_topics"] = result.related_topics
        resource.metadata_json["target_audience"] = result.target_audience
        resource.metadata_json["priority_reason"] = result.priority_reason

        # ── Auto-create tags ─────────────────────────────────
        await self._set_tags(resource, result.tags)

        await self.db.flush()
        logger.info(
            "Persisted analysis for resource %s (%s)",
            resource.id,
            resource.title[:50],
        )

        return result

    async def _set_tags(self, resource: Resource, tag_names: list[str]) -> None:
        """Create or find tags and associate them with the resource."""
        for name in tag_names:
            name = name.strip().lower()
            if not name:
                continue

            # Find or create
            tag_result = await self.db.execute(
                select(Tag).where(Tag.name == name)
            )
            tag = tag_result.scalar_one_or_none()
            if tag is None:
                tag = Tag(name=name)
                self.db.add(tag)
                await self.db.flush()

            # Check if association already exists
            exists = await self.db.execute(
                select(ResourceTag).where(
                    ResourceTag.resource_id == resource.id,
                    ResourceTag.tag_id == tag.id,
                )
            )
            if exists.scalar_one_or_none() is None:
                rt = ResourceTag(
                    resource_id=resource.id,
                    tag_id=tag.id,
                    auto_generated=True,
                    confidence=0.85,
                )
                self.db.add(rt)

            # Bump usage count
            tag.usage_count = (tag.usage_count or 0) + 1
