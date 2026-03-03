"""Celery tasks for scraping / scouting resources."""

from __future__ import annotations

import asyncio
import logging

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


def _run_async(coro):
    """Helper to run an async coroutine from a sync Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(
    name="app.tasks.scrape_tasks.run_scout_task",
    bind=True,
    max_retries=2,
)
def run_scout_task(
    self,
    sources: list[str] | None = None,
    max_results: int = 20,
    keywords: list[str] | None = None,
):
    """Run the Scout agent to discover new resources, then persist them."""
    logger.info(
        "🔍 Scout task started (sources=%s, max=%d, keywords=%s)",
        sources,
        max_results,
        keywords,
    )

    async def _scout():
        from app.agents.scout import ScoutAgent
        from app.database import async_session_factory
        from app.services.resource_service import ResourceService

        async with async_session_factory() as db:
            agent = ScoutAgent(
                db=db,
                sources=sources,
                max_results=max_results,
                keywords=keywords,
            )
            discovered = await agent.run()

            service = ResourceService(db)
            inserted = 0

            for resource_create in discovered:
                try:
                    await service.create_resource(resource_create)
                    inserted += 1
                except Exception as exc:
                    logger.warning(
                        "Failed to insert resource '%s': %s",
                        resource_create.url,
                        exc,
                    )

            await db.commit()

        return {"discovered": len(discovered), "inserted": inserted}

    try:
        result = _run_async(_scout())
        logger.info("Scout task completed: %s", result)
        return result
    except Exception as exc:
        logger.error("Scout task failed: %s", exc, exc_info=True)
        raise self.retry(exc=exc, countdown=60)
