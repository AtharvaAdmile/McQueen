"""Content pipeline API endpoints."""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.content_idea import ContentIdea, ContentStatus, Platform
from app.schemas.content import (
    ContentGenerateRequest,
    ContentIdeaCreate,
    ContentIdeaList,
    ContentIdeaRead,
    ContentIdeaUpdate,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/ideas", response_model=ContentIdeaList)
async def list_content_ideas(
    platform: Optional[Platform] = None,
    status: Optional[ContentStatus] = None,
    resource_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List content ideas with filters."""
    query = select(ContentIdea)

    if platform:
        query = query.where(ContentIdea.platform == platform)
    if status:
        query = query.where(ContentIdea.status == status)
    if resource_id:
        query = query.where(ContentIdea.resource_id == resource_id)

    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    query = query.order_by(ContentIdea.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    ideas = result.scalars().all()

    return ContentIdeaList(
        items=[ContentIdeaRead.model_validate(i) for i in ideas],
        total=total,
    )


@router.post("/ideas", response_model=ContentIdeaRead, status_code=201)
async def create_content_idea(data: ContentIdeaCreate, db: AsyncSession = Depends(get_db)):
    """Manually create a content idea."""
    idea = ContentIdea(**data.model_dump())
    db.add(idea)
    await db.flush()
    await db.refresh(idea)
    return ContentIdeaRead.model_validate(idea)


@router.patch("/ideas/{idea_id}", response_model=ContentIdeaRead)
async def update_content_idea(
    idea_id: int,
    data: ContentIdeaUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a content idea."""
    result = await db.execute(select(ContentIdea).where(ContentIdea.id == idea_id))
    idea = result.scalar_one_or_none()
    if not idea:
        raise HTTPException(status_code=404, detail="Content idea not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(idea, field, value)

    await db.flush()
    await db.refresh(idea)
    return ContentIdeaRead.model_validate(idea)


@router.post("/generate")
async def generate_content(request: ContentGenerateRequest):
    """Trigger AI content generation for a resource across platforms."""
    from app.tasks.analysis_tasks import generate_content_task

    task = generate_content_task.delay(
        request.resource_id,
        [p.value for p in request.platforms],
        request.tone,
        request.additional_instructions,
    )
    logger.info("Content generation task dispatched: %s", task.id)
    return {
        "task_id": task.id,
        "status": "queued",
        "message": f"Generating content for resource {request.resource_id}",
    }
