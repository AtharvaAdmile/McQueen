"""Search API endpoints."""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.resource import Resource, ResourceType
from app.models.tag import Tag
from app.schemas.resource import ResourceList, ResourceRead

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/", response_model=ResourceList)
async def search_resources(
    q: str = Query(..., min_length=1, description="Search query"),
    resource_type: Optional[ResourceType] = None,
    source: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Full-text search across resource titles, descriptions, and summaries."""
    search_term = f"%{q}%"

    query = (
        select(Resource)
        .options(selectinload(Resource.tags))
        .where(
            or_(
                Resource.title.ilike(search_term),
                Resource.description.ilike(search_term),
                Resource.summary.ilike(search_term),
                Resource.authors.ilike(search_term),
            )
        )
    )

    if resource_type:
        query = query.where(Resource.resource_type == resource_type)
    if source:
        query = query.where(Resource.source == source)

    # Count total matches
    from sqlalchemy import func
    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    # Paginate
    query = query.order_by(Resource.relevance_score.desc().nullslast(), Resource.discovered_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    resources = result.scalars().unique().all()

    logger.info("Search q='%s' found %d results", q, total)

    return ResourceList(
        items=[ResourceRead.model_validate(r) for r in resources],
        total=total,
        page=page,
        page_size=page_size,
    )
