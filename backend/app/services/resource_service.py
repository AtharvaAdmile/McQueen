"""Resource Service — business logic for managing resources."""

from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func, or_, select, update, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.resource import Resource, ResourceCategory, ResourcePriority, ResourceStatus
from app.models.tag import Tag, ResourceTag
from app.schemas.common import FilterParams
from app.schemas.resource import ResourceCreate, ResourceUpdate

logger = logging.getLogger(__name__)


class ResourceService:
    """Encapsulates resource business logic."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_resource(self, data: ResourceCreate) -> Resource:
        """Create a new resource with duplicate URL detection."""
        # Check for duplicate URL
        result = await self.db.execute(select(Resource).where(Resource.url == data.url))
        if existing := result.scalar_one_or_none():
            logger.warning(f"Resource with URL {data.url} already exists.")
            return existing

        resource_data = data.model_dump(exclude={"tag_names"})
        resource = Resource(**resource_data)
        
        self.db.add(resource)
        await self.db.flush()

        # Handle tags
        if data.tag_names:
            await self._set_tags(resource, data.tag_names)

        await self.db.commit()
        await self.db.refresh(resource)
        logger.info(f"Created resource id={resource.id}: {resource.title}")
        return resource

    async def get_resource(self, resource_id: uuid.UUID) -> Optional[Resource]:
        """Fetch a single resource by ID with tags and content ideas loaded."""
        result = await self.db.execute(
            select(Resource)
            .options(selectinload(Resource.tags).selectinload(ResourceTag.tag))
            .options(selectinload(Resource.content_ideas))
            .where(Resource.id == resource_id)
        )
        return result.scalar_one_or_none()

    async def list_resources(self, filters: FilterParams, page: int = 1, page_size: int = 20) -> Tuple[List[Resource], int]:
        """List resources with full filtering, sorting, and pagination."""
        stmt = select(Resource).options(
            selectinload(Resource.tags).selectinload(ResourceTag.tag),
            selectinload(Resource.content_ideas)
        )

        # Apply filters
        if filters.category:
            stmt = stmt.where(Resource.category == filters.category)
        if filters.priority:
            stmt = stmt.where(Resource.priority == filters.priority)
        if filters.status:
            stmt = stmt.where(Resource.status == filters.status)
        if filters.date_range_start:
            stmt = stmt.where(Resource.date_added >= filters.date_range_start)
        if filters.date_range_end:
            stmt = stmt.where(Resource.date_added <= filters.date_range_end)
        if filters.search_query:
            search = f"%{filters.search_query}%"
            stmt = stmt.where(
                or_(
                    Resource.title.ilike(search),
                    Resource.summary.ilike(search),
                    Resource.notes.ilike(search)
                )
            )
        if filters.tags:
            # Match resources that have all specified tags
            for tag_name in filters.tags:
                stmt = stmt.where(
                    Resource.tags.any(
                        ResourceTag.tag.has(Tag.name == tag_name)
                    )
                )

        # Sorting
        if filters.sort_by:
            if filters.sort_by.startswith("-"):
                col = getattr(Resource, filters.sort_by[1:], Resource.date_added)
                stmt = stmt.order_by(desc(col))
            else:
                col = getattr(Resource, filters.sort_by, Resource.date_added)
                stmt = stmt.order_by(asc(col))
        else:
            stmt = stmt.order_by(desc(Resource.date_added))

        # Count total
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar_one()

        # Pagination
        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size)

        result = await self.db.execute(stmt)
        items = list(result.scalars().all())

        return items, total

    async def update_resource(self, resource_id: uuid.UUID, data: ResourceUpdate) -> Optional[Resource]:
        """Update a resource."""
        resource = await self.get_resource(resource_id)
        if not resource:
            return None

        update_data = data.model_dump(exclude_unset=True, exclude={"tag_names"})
        for field, value in update_data.items():
            setattr(resource, field, value)

        if data.tag_names is not None:
            await self._set_tags(resource, data.tag_names)

        await self.db.commit()
        await self.db.refresh(resource)
        logger.info(f"Updated resource id={resource_id}")
        return resource

    async def delete_resource(self, resource_id: uuid.UUID) -> bool:
        """Delete a resource."""
        resource = await self.get_resource(resource_id)
        if not resource:
            return False

        await self.db.delete(resource)
        await self.db.commit()
        logger.info(f"Deleted resource id={resource_id}")
        return True

    async def search_resources(self, query: str, limit: int = 10) -> List[Resource]:
        """Full-text search across title, summary, notes, and tags."""
        search = f"%{query}%"
        stmt = (
            select(Resource)
            .options(
                selectinload(Resource.tags).selectinload(ResourceTag.tag),
                selectinload(Resource.content_ideas)
            )
            .outerjoin(Resource.tags)
            .outerjoin(ResourceTag.tag)
            .where(
                or_(
                    Resource.title.ilike(search),
                    Resource.summary.ilike(search),
                    Resource.notes.ilike(search),
                    Tag.name.ilike(search)
                )
            )
            .distinct()
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_stats(self) -> Dict[str, Any]:
        """Return dashboard statistics."""
        def row_to_dict(rows):
            return {row[0].value if hasattr(row[0], 'value') else row[0]: row[1] for row in rows}

        # Categories
        cat_result = await self.db.execute(select(Resource.category, func.count()).group_by(Resource.category))
        categories = row_to_dict(cat_result.all())

        # Priorities
        prio_result = await self.db.execute(select(Resource.priority, func.count()).group_by(Resource.priority))
        priorities = row_to_dict(prio_result.all())

        # Statuses
        status_result = await self.db.execute(select(Resource.status, func.count()).group_by(Resource.status))
        statuses = row_to_dict(status_result.all())

        # Total count
        total_result = await self.db.execute(select(func.count(Resource.id)))
        total = total_result.scalar_one()

        return {
            "total": total,
            "by_category": categories,
            "by_priority": priorities,
            "by_status": statuses,
        }

    async def bulk_import(self, resources_data: List[ResourceCreate]) -> Dict[str, int]:
        """Batch ingestion of resources from scrapers."""
        imported = 0
        skipped = 0

        for data in resources_data:
            # Check duplicate
            result = await self.db.execute(select(Resource.id).where(Resource.url == data.url))
            if result.scalar_one_or_none():
                skipped += 1
                continue

            resource_dict = data.model_dump(exclude={"tag_names"})
            resource = Resource(**resource_dict)
            self.db.add(resource)
            await self.db.flush()

            if data.tag_names:
                await self._set_tags(resource, data.tag_names)
            
            imported += 1

        await self.db.commit()
        logger.info(f"Bulk import complete: {imported} imported, {skipped} skipped.")
        return {"imported": imported, "skipped": skipped}

    async def _set_tags(self, resource: Resource, tag_names: List[str]) -> None:
        """Helper to set tags on a resource."""
        # Clear existing tags
        await self.db.execute(
            select(ResourceTag).where(ResourceTag.resource_id == resource.id)
        ) # just to load them if needed, but we can manage them directly via ORM
        
        # We need to make sure the tags exist
        # Remove old tags via ORM
        resource.tags.clear()
        
        for name in tag_names:
            name = name.strip().lower()
            if not name:
                continue

            # Find or create tag
            tag_result = await self.db.execute(select(Tag).where(Tag.name == name))
            tag = tag_result.scalar_one_or_none()
            if not tag:
                tag = Tag(name=name)
                self.db.add(tag)
                await self.db.flush()
            
            # Associate
            rt = ResourceTag(resource_id=resource.id, tag_id=tag.id)
            resource.tags.append(rt)
        
        await self.db.flush()
