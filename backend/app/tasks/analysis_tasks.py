"""Celery tasks for LLM-powered analysis and content generation."""

from __future__ import annotations

import asyncio
import logging
from typing import Optional

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


def _run_async(coro):
    """Run an async coroutine from a sync Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(
    name="app.tasks.analysis_tasks.run_analysis_task",
    bind=True,
    max_retries=2,
)
def run_analysis_task(self, resource_ids: list[str] | None = None):
    """Analyze resources: classify (fast) → deep analysis → tag → persist.

    If ``resource_ids`` is provided, only those resources are analyzed.
    Otherwise, processes all resources with status ``UNREAD`` (up to 20).
    """
    logger.info("🧠 Analysis task started (ids=%s)", resource_ids or "ALL_NEW")

    async def _analyze():
        from sqlalchemy import select

        from app.agents.analyst import AnalystAgent
        from app.agents.classifier import ClassifierAgent
        from app.database import async_session_factory
        from app.models.resource import Resource, ResourceCategory, ResourcePriority, ResourceStatus

        async with async_session_factory() as db:
            analyst = AnalystAgent(db=db)
            classifier = ClassifierAgent()

            # ── Fetch target resources ───────────────────────
            if resource_ids:
                result = await db.execute(
                    select(Resource).where(Resource.id.in_(resource_ids))
                )
                resources = list(result.scalars().all())
            else:
                result = await db.execute(
                    select(Resource)
                    .where(Resource.status == ResourceStatus.UNREAD)
                    .order_by(Resource.date_added.desc())
                    .limit(20)
                )
                resources = list(result.scalars().all())

            analyzed = 0
            classified = 0

            for resource in resources:
                # ── Step 1: Fast classification ──────────────
                try:
                    classification = await classifier.classify({
                        "title": resource.title,
                        "source": resource.source,
                        "url": resource.url,
                        "description": resource.summary or resource.raw_content or "",
                    })

                    # Apply classification results
                    cat_map = {v.value: v for v in ResourceCategory}
                    if classification.category in cat_map:
                        resource.category = cat_map[classification.category]

                    prio_map = {v.value: v for v in ResourcePriority}
                    if classification.priority in prio_map:
                        resource.priority = prio_map[classification.priority]

                    classified += 1
                except Exception as exc:
                    logger.warning(
                        "Classification failed for %s: %s", resource.id, exc
                    )

                # ── Step 2: Deep analysis ────────────────────
                try:
                    await analyst.analyze_and_persist(resource)
                    analyzed += 1
                except Exception as exc:
                    logger.warning(
                        "Analysis failed for %s: %s", resource.id, exc
                    )

            await db.commit()

        return {
            "classified": classified,
            "analyzed": analyzed,
            "total": len(resources),
        }

    try:
        result = _run_async(_analyze())
        logger.info("Analysis task completed: %s", result)
        return result
    except Exception as exc:
        logger.error("Analysis task failed: %s", exc, exc_info=True)
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(
    name="app.tasks.analysis_tasks.classify_resource_task",
    bind=True,
    max_retries=2,
)
def classify_resource_task(self, resource_id: str):
    """Lightweight classification task for a single resource (runs during ingestion)."""
    logger.info("⚡ Classify task for resource %s", resource_id)

    async def _classify():
        from sqlalchemy import select

        from app.agents.classifier import ClassifierAgent
        from app.database import async_session_factory
        from app.models.resource import Resource, ResourceCategory, ResourcePriority

        classifier = ClassifierAgent()

        async with async_session_factory() as db:
            result = await db.execute(
                select(Resource).where(Resource.id == resource_id)
            )
            resource = result.scalar_one_or_none()
            if not resource:
                return {"error": f"Resource {resource_id} not found"}

            classification = await classifier.classify({
                "title": resource.title,
                "source": resource.source,
                "url": resource.url,
                "description": resource.summary or resource.raw_content or "",
            })

            cat_map = {v.value: v for v in ResourceCategory}
            if classification.category in cat_map:
                resource.category = cat_map[classification.category]

            prio_map = {v.value: v for v in ResourcePriority}
            if classification.priority in prio_map:
                resource.priority = prio_map[classification.priority]

            await db.commit()

        return {
            "resource_id": resource_id,
            "category": classification.category,
            "priority": classification.priority,
            "tags": classification.tags,
        }

    try:
        result = _run_async(_classify())
        logger.info("Classify task completed: %s", result)
        return result
    except Exception as exc:
        logger.error("Classify task failed: %s", exc, exc_info=True)
        raise self.retry(exc=exc, countdown=30)
