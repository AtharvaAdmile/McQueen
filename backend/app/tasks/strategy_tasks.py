"""Celery task for weekly content strategy generation."""

from __future__ import annotations

import asyncio
import logging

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
    name="app.tasks.strategy_tasks.run_strategy_task",
    bind=True,
    max_retries=1,
)
def run_strategy_task(self, days_back: int = 7):
    """Generate a weekly content plan from summarized resources.

    Queries all resources from the past ``days_back`` days with status
    ``SUMMARIZED``, runs the Strategist agent, and persists content ideas.
    """
    logger.info("📋 Strategy task started (days_back=%d)", days_back)

    async def _strategize():
        from app.agents.strategist import StrategistAgent
        from app.database import async_session_factory

        async with async_session_factory() as db:
            agent = StrategistAgent(db=db)

            try:
                plan = await agent.generate_and_persist(days_back=days_back)
                await db.commit()

                return {
                    "trending_themes": plan.trending_themes,
                    "content_gaps": plan.content_gaps,
                    "pieces_generated": len(plan.content_pieces),
                    "schedule_entries": len(plan.posting_schedule),
                }
            except ValueError as exc:
                # No resources available — not an error worth retrying
                logger.warning("Strategy skipped: %s", exc)
                return {"skipped": True, "reason": str(exc)}

    try:
        result = _run_async(_strategize())
        logger.info("Strategy task completed: %s", result)
        return result
    except Exception as exc:
        logger.error("Strategy task failed: %s", exc, exc_info=True)
        raise self.retry(exc=exc, countdown=120)
