"""Agent control API endpoints — trigger AI agents manually."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)
router = APIRouter()


class AgentRunRequest(BaseModel):
    sources: list[str] = Field(
        default=["arxiv", "github", "huggingface", "producthunt", "rss"],
        description="Which sources to scout",
    )
    max_results: int = Field(default=20, ge=1, le=100)


class AgentRunResponse(BaseModel):
    task_id: str
    status: str
    message: str


class AnalyzeRequest(BaseModel):
    resource_ids: list[int] = Field(default_factory=list, description="IDs to analyze (empty = all NEW)")


@router.post("/scout", response_model=AgentRunResponse)
async def trigger_scout(request: AgentRunRequest):
    """Trigger the Scout agent to discover new resources."""
    from app.tasks.scrape_tasks import run_scout_task

    task = run_scout_task.delay(request.sources, request.max_results)
    logger.info("Scout task dispatched: %s", task.id)
    return AgentRunResponse(
        task_id=task.id,
        status="queued",
        message=f"Scout dispatched for sources: {', '.join(request.sources)}",
    )


@router.post("/analyze", response_model=AgentRunResponse)
async def trigger_analysis(request: AnalyzeRequest):
    """Trigger the Analyst agent to summarize resources."""
    from app.tasks.analysis_tasks import run_analysis_task

    task = run_analysis_task.delay(request.resource_ids)
    logger.info("Analysis task dispatched: %s", task.id)
    return AgentRunResponse(
        task_id=task.id,
        status="queued",
        message=f"Analyst dispatched for {len(request.resource_ids) or 'all new'} resources",
    )


@router.get("/status/{task_id}")
async def get_task_status(task_id: str):
    """Check the status of a Celery task."""
    from app.tasks.celery_app import celery_app

    result = celery_app.AsyncResult(task_id)
    return {
        "task_id": task_id,
        "status": result.status,
        "result": result.result if result.ready() else None,
    }
