"""Celery tasks for LLM-powered analysis and content generation."""

from __future__ import annotations

import asyncio
import logging
from typing import Optional

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name="app.tasks.analysis_tasks.run_analysis_task", bind=True, max_retries=2)
def run_analysis_task(self, resource_ids: list[int] | None = None):
    """Analyze resources: summarize + classify + tag."""
    logger.info("🧠 Analysis task started (ids=%s)", resource_ids or "ALL NEW")

    async def _analyze():
        from app.agents.analyst import AnalystAgent
        from app.agents.classifier import ClassifierAgent
        from app.database import async_session_factory
        from app.models.resource import Resource, ResourceStatus
        from app.services.resource_service import ResourceService
        from sqlalchemy import select

        analyst = AnalystAgent()
        classifier = ClassifierAgent()

        async with async_session_factory() as db:
            service = ResourceService(db)

            if resource_ids:
                result = await db.execute(
                    select(Resource).where(Resource.id.in_(resource_ids))
                )
                resources = list(result.scalars().all())
            else:
                resources = await service.get_new_resources(limit=20)

            analyzed = 0
            for resource in resources:
                try:
                    # Analyze
                    analysis = await analyst.analyze({
                        "title": resource.title,
                        "source": resource.source,
                        "description": resource.description or "",
                        "raw_content": resource.raw_content or resource.description or "",
                    })
                    await service.update_analysis(resource.id, analysis)

                    # Classify and tag
                    classification = await classifier.classify({
                        "title": resource.title,
                        "source": resource.source,
                        "description": resource.description or "",
                    })
                    await service.set_tags(resource.id, classification.get("tags", []))

                    analyzed += 1
                except Exception as e:
                    logger.warning("Failed to analyze resource %s: %s", resource.id, e)

            await db.commit()

        return {"analyzed": analyzed, "total": len(resources)}

    try:
        result = _run_async(_analyze())
        logger.info("Analysis task completed: %s", result)
        return result
    except Exception as exc:
        logger.error("Analysis task failed: %s", exc, exc_info=True)
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(name="app.tasks.analysis_tasks.generate_content_task", bind=True, max_retries=2)
def generate_content_task(
    self,
    resource_id: int,
    platforms: list[str] | None = None,
    tone: str = "professional",
    additional_instructions: Optional[str] = None,
):
    """Generate content ideas for a resource."""
    logger.info("✍️  Content generation task for resource %s", resource_id)

    async def _generate():
        from app.agents.strategist import StrategistAgent
        from app.database import async_session_factory
        from app.models.content_idea import ContentIdea
        from app.models.resource import Resource, ResourceStatus
        from sqlalchemy import select

        strategist = StrategistAgent()

        async with async_session_factory() as db:
            result = await db.execute(select(Resource).where(Resource.id == resource_id))
            resource = result.scalar_one_or_none()
            if not resource:
                return {"error": f"Resource {resource_id} not found"}

            ideas = await strategist.generate_ideas(
                resource_data={
                    "title": resource.title,
                    "summary": resource.summary or resource.description or "",
                    "key_insights": resource.key_insights or "",
                },
                platforms=platforms,
                tone=tone,
                additional_instructions=additional_instructions,
            )

            created = 0
            for idea_data in ideas:
                idea = ContentIdea(
                    resource_id=resource.id,
                    platform=idea_data.get("platform", "twitter"),
                    title=idea_data.get("title", ""),
                    hook=idea_data.get("hook"),
                    body=idea_data.get("body"),
                    hashtags=idea_data.get("hashtags"),
                )
                db.add(idea)
                created += 1

            resource.status = ResourceStatus.CONTENT_READY
            await db.commit()

        return {"resource_id": resource_id, "ideas_created": created}

    try:
        result = _run_async(_generate())
        logger.info("Content generation completed: %s", result)
        return result
    except Exception as exc:
        logger.error("Content generation failed: %s", exc, exc_info=True)
        raise self.retry(exc=exc, countdown=60)
