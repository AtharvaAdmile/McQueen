"""Strategist Agent — generates weekly content plans from analyzed resources.

Aggregates all resources from the past 7 days with ``status == SUMMARIZED``,
sends their summaries and tags to the CONTENT_DRAFTING model, validates the
structured response against ``WeeklyContentPlan``, and persists each suggested
content piece as a ``ContentIdea`` in the database.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content_idea import ContentIdea, ContentType, IdeaStatus, Platform
from app.models.resource import Resource, ResourceStatus
from app.schemas.agent_schemas import WeeklyContentPlan
from app.services.llm_service import LLMService, ModelType

logger = logging.getLogger(__name__)

# ── Prompt ───────────────────────────────────────────────────

STRATEGIST_SYSTEM_PROMPT = """You are an AI/ML content strategist for thought leadership. You will receive summaries and tags from resources discovered over the past week. Your job is to identify trends, find content gaps, and suggest 5-7 content pieces for the upcoming week.

Always respond with valid JSON matching this exact schema — no markdown fences, no extra text:
{
  "trending_themes": ["theme1", "theme2", "theme3"],
  "content_gaps": ["gap1", "gap2"],
  "content_pieces": [
    {
      "title": "Engaging title",
      "platform": "twitter|linkedin|medium",
      "format": "thread|post|article|tutorial|carousel",
      "key_points": ["point1", "point2", "point3"],
      "engagement_potential": "high|medium|low",
      "reference_resource_ids": ["Resource title 1", "Resource title 2"]
    }
  ],
  "posting_schedule": [
    {"day": "Monday", "platform": "twitter", "content_title": "..."},
    {"day": "Wednesday", "platform": "linkedin", "content_title": "..."}
  ]
}

Guidelines:
- Suggest a mix of platforms (twitter threads, linkedin posts, medium articles)
- Each piece should reference 1-3 analyzed resources
- Prioritize trending themes and high-engagement formats
- Identify topics in the resources that haven't been covered yet (content gaps)
- Suggest an optimal posting schedule across the week"""

STRATEGIST_USER_PROMPT = """Here are the AI/ML resources analyzed this week:

{resource_summaries}

---

Based on these {count} resources, create a weekly content plan with 5-7 content pieces.
Identify trending themes, content gaps, and suggest the best formats and platforms."""

# ── Platform / format mapping ────────────────────────────────

_PLATFORM_MAP = {
    "twitter": Platform.TWITTER,
    "linkedin": Platform.LINKEDIN,
    "medium": Platform.MEDIUM,
}

_FORMAT_MAP = {
    "thread": ContentType.THREAD,
    "post": ContentType.POST,
    "article": ContentType.ARTICLE,
    "tutorial": ContentType.TUTORIAL,
    "carousel": ContentType.CAROUSEL,
}


class StrategistAgent:
    """Reviews the content backlog and suggests a weekly content strategy.

    Args:
        db: Async SQLAlchemy session for querying resources and persisting ideas.
    """

    def __init__(self, db: Optional[AsyncSession] = None):
        self.llm = LLMService()
        self.db = db

    async def generate_weekly_plan(
        self,
        resources: Optional[list[dict]] = None,
        days_back: int = 7,
    ) -> WeeklyContentPlan:
        """Generate a weekly content plan.

        If ``resources`` is not provided and ``self.db`` is set, the agent
        queries all resources from the past ``days_back`` days with status
        ``SUMMARIZED``.

        Returns:
            Validated ``WeeklyContentPlan`` instance.
        """
        if resources is None:
            resources = await self._fetch_recent_resources(days_back)

        if not resources:
            logger.warning("No summarized resources found for strategy generation")
            raise ValueError("No resources available for strategy generation")

        # Build aggregated summary text
        summaries = []
        for i, r in enumerate(resources, 1):
            tags_str = ", ".join(r.get("tags", []))
            summaries.append(
                f"{i}. **{r.get('title', 'Untitled')}** [{r.get('source', 'unknown')}]\n"
                f"   Summary: {r.get('summary', 'No summary')}\n"
                f"   Tags: {tags_str}\n"
                f"   Priority: {r.get('priority', 'medium')}"
            )

        prompt = STRATEGIST_USER_PROMPT.format(
            resource_summaries="\n\n".join(summaries),
            count=len(resources),
        )

        try:
            plan: WeeklyContentPlan = await self.llm.complete(
                prompt=prompt,
                model_type=ModelType.CONTENT_DRAFTING,
                response_format=WeeklyContentPlan,
                temperature=0.7,
                max_tokens=4000,
                system_prompt=STRATEGIST_SYSTEM_PROMPT,
            )
            logger.info(
                "Generated weekly plan: %d themes, %d pieces, %d gaps",
                len(plan.trending_themes),
                len(plan.content_pieces),
                len(plan.content_gaps),
            )
            return plan

        except Exception as exc:
            logger.error("Strategy generation failed: %s", exc, exc_info=True)
            raise

    async def generate_and_persist(self, days_back: int = 7) -> WeeklyContentPlan:
        """Generate the weekly plan and save content ideas to the database.

        Requires ``self.db`` to be set.
        """
        if self.db is None:
            raise RuntimeError("StrategistAgent.generate_and_persist requires a DB session")

        plan = await self.generate_weekly_plan(days_back=days_back)

        created_count = 0
        for piece in plan.content_pieces:
            platform = _PLATFORM_MAP.get(piece.platform.lower(), Platform.ALL)
            content_type = _FORMAT_MAP.get(piece.format.lower(), ContentType.POST)

            # Try to find a matching resource to link to
            resource_id = await self._find_resource_id(piece.reference_resource_ids)

            if resource_id is None:
                logger.debug(
                    "No matching resource for content piece '%s' — skipping DB persist",
                    piece.title,
                )
                continue

            idea = ContentIdea(
                resource_id=resource_id,
                title=piece.title,
                platform=platform,
                content_type=content_type,
                draft=f"Key points:\n" + "\n".join(f"- {p}" for p in piece.key_points),
                status=IdeaStatus.IDEA,
                ai_generated=True,
            )
            self.db.add(idea)
            created_count += 1

        await self.db.flush()
        logger.info("Persisted %d content ideas from weekly plan", created_count)

        return plan

    # ── Internal helpers ─────────────────────────────────────

    async def _fetch_recent_resources(self, days_back: int) -> list[dict]:
        """Query DB for recent summarized resources."""
        if self.db is None:
            return []

        cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)
        result = await self.db.execute(
            select(Resource)
            .where(
                Resource.status == ResourceStatus.SUMMARIZED,
                Resource.date_added >= cutoff,
            )
            .order_by(Resource.date_added.desc())
            .limit(50)
        )
        resources = result.scalars().all()

        return [
            {
                "id": str(r.id),
                "title": r.title,
                "source": r.source,
                "summary": r.summary or "",
                "tags": [
                    rt.tag.name
                    for rt in (r.tags or [])
                    if rt.tag is not None
                ],
                "priority": r.priority.value if r.priority else "medium",
            }
            for r in resources
        ]

    async def _find_resource_id(self, reference_titles: list[str]):
        """Find a resource ID by matching reference titles."""
        if not reference_titles or self.db is None:
            return None

        for title in reference_titles:
            result = await self.db.execute(
                select(Resource.id).where(
                    Resource.title.ilike(f"%{title[:100]}%")
                ).limit(1)
            )
            row = result.first()
            if row:
                return row[0]

        return None
