"""Search Service — full-text and filtered search over resources."""

from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.resource import Resource, ResourceCategory
from app.models.tag import Tag

logger = logging.getLogger(__name__)


class SearchService:
    """Encapsulates search logic for resources."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def search(
        self,
        query: str,
        category: Optional[ResourceCategory] = None,
        source: Optional[str] = None,
        tags: Optional[list[str]] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Resource], int]:
        """Full-text search with filters. Returns (resources, total_count)."""
        search_term = f"%{query}%"

        stmt = (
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
            stmt = stmt.where(Resource.category == category)
        if source:
            stmt = stmt.where(Resource.source == source)
        if tags:
            stmt = stmt.join(Resource.tags).where(Tag.name.in_(tags))

        # Total count
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.db.execute(count_stmt)).scalar() or 0

        # Paginate
        stmt = stmt.order_by(
            Resource.date_added.desc(),
        )
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(stmt)
        resources = list(result.scalars().unique().all())

        return resources, total
