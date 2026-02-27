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


@celery_app.task(name="app.tasks.scrape_tasks.run_scout_task", bind=True, max_retries=2)
def run_scout_task(self, sources: list[str] | None = None, max_results: int = 20):
    """Run the Scout agent to discover new resources, then persist them."""
    logger.info("🔍 Scout task started (sources=%s, max=%d)", sources, max_results)

    async def _scout():
        from app.agents.scout import ScoutAgent
        from app.database import async_session_factory
        from app.services.resource_service import ResourceService

        agent = ScoutAgent(sources=sources, max_results=max_results)
        discovered = await agent.run()

        inserted = 0
        async with async_session_factory() as db:
            service = ResourceService(db)
            for item in discovered:
                try:
                    await service.upsert_resource(item)
                    inserted += 1
                except Exception as e:
                    logger.warning("Failed to insert resource '%s': %s", item.get("url"), e)
            await db.commit()

        return {"discovered": len(discovered), "inserted": inserted}

    try:
        result = _run_async(_scout())
        logger.info("Scout task completed: %s", result)
        return result
    except Exception as exc:
        logger.error("Scout task failed: %s", exc, exc_info=True)
        raise self.retry(exc=exc, countdown=60)
