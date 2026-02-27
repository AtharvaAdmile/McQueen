"""Resource Service — business logic for managing resources."""

from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.resource import Resource, ResourceStatus
from app.models.tag import Tag

logger = logging.getLogger(__name__)


class ResourceService:
    """Encapsulates resource business logic used by tasks and agents."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def upsert_resource(self, data: dict) -> Resource:
        """Insert a new resource or skip if URL already exists."""
        result = await self.db.execute(
            select(Resource).where(Resource.url == data["url"])
        )
        existing = result.scalar_one_or_none()
        if existing:
            logger.debug("Resource already exists: %s", data["url"])
            return existing

        resource = Resource(
            title=data["title"],
            url=data["url"],
            source=data.get("source", "unknown"),
            resource_type=data.get("resource_type", "other"),
            description=data.get("description"),
            raw_content=data.get("raw_content"),
            authors=data.get("authors"),
            published_date=data.get("published_date"),
            stars=data.get("stars"),
        )
        self.db.add(resource)
        await self.db.flush()
        logger.info("Inserted resource id=%s: %s", resource.id, resource.title)
        return resource

    async def update_analysis(self, resource_id: int, analysis: dict) -> Resource:
        """Update a resource with analysis results."""
        from datetime import datetime

        result = await self.db.execute(
            select(Resource).where(Resource.id == resource_id)
        )
        resource = result.scalar_one_or_none()
        if not resource:
            raise ValueError(f"Resource {resource_id} not found")

        resource.summary = analysis.get("summary")
        resource.key_insights = analysis.get("key_insights")
        resource.relevance_score = analysis.get("relevance_score", 0.5)
        resource.status = ResourceStatus.ANALYZED
        resource.analyzed_at = datetime.utcnow()

        await self.db.flush()
        logger.info("Updated analysis for resource id=%s", resource_id)
        return resource

    async def set_tags(self, resource_id: int, tags_data: list[dict]) -> None:
        """Set tags for a resource from classifier output."""
        result = await self.db.execute(
            select(Resource).options(selectinload(Resource.tags)).where(Resource.id == resource_id)
        )
        resource = result.scalar_one_or_none()
        if not resource:
            return

        resource.tags.clear()
        for tag_info in tags_data:
            tag_name = tag_info.get("name", "")
            if not tag_name:
                continue

            tag_result = await self.db.execute(select(Tag).where(Tag.name == tag_name))
            tag = tag_result.scalar_one_or_none()
            if not tag:
                tag = Tag(name=tag_name, category=tag_info.get("category"))
                self.db.add(tag)
            resource.tags.append(tag)

        await self.db.flush()

    async def get_new_resources(self, limit: int = 50) -> list[Resource]:
        """Get resources with NEW status for processing."""
        result = await self.db.execute(
            select(Resource)
            .where(Resource.status == ResourceStatus.NEW)
            .order_by(Resource.discovered_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
