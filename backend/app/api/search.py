"""Search API endpoints."""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.resource import Resource, ResourceCategory
from app.models.tag import Tag
from app.schemas.resource import ResourceList, ResourceRead

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/", response_model=ResourceList)
async def search_resources(
    q: str = Query(..., min_length=1, description="Search query"),
    category: Optional[ResourceCategory] = None,
    source: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Full-text search across resource titles and summaries."""
    search_term = f"%{q}%"

    query = (
        select(Resource)
        .options(selectinload(Resource.tags))
        .where(
            or_(
                Resource.title.ilike(search_term),
                Resource.summary.ilike(search_term),
            )
        )
    )

    if category:
        query = query.where(Resource.category == category)
    if source:
        query = query.where(Resource.source == source)

    # Count total matches
    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    # Paginate
    query = query.order_by(Resource.date_added.desc())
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
