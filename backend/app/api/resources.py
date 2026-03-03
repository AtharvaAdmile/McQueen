"""Resource CRUD API endpoints."""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.resource import Resource, ResourceStatus, ResourceCategory
from app.models.tag import Tag
from app.schemas.resource import (
    ResourceCreate,
    ResourceList,
    ResourceRead,
    ResourceUpdate,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/", response_model=ResourceList)
async def list_resources(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[ResourceCategory] = None,
    status: Optional[ResourceStatus] = None,
    source: Optional[str] = None,
    tag: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """List resources with optional filters and pagination."""
    query = select(Resource).options(selectinload(Resource.tags))

    if category:
        query = query.where(Resource.category == category)
    if status:
        query = query.where(Resource.status == status)
    if source:
        query = query.where(Resource.source == source)
    if tag:
        query = query.join(Resource.tags).where(Tag.name == tag)

    # Count
    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    # Paginate
    query = query.order_by(Resource.date_added.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    resources = result.scalars().unique().all()

    return ResourceList(
        items=[ResourceRead.model_validate(r) for r in resources],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{resource_id}", response_model=ResourceRead)
async def get_resource(resource_id: str, db: AsyncSession = Depends(get_db)):
    """Get a single resource by ID."""
    result = await db.execute(
        select(Resource)
        .options(selectinload(Resource.tags), selectinload(Resource.content_ideas))
        .where(Resource.id == resource_id)
    )
    resource = result.scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    return ResourceRead.model_validate(resource)


@router.post("/", response_model=ResourceRead, status_code=201)
async def create_resource(data: ResourceCreate, db: AsyncSession = Depends(get_db)):
    """Create a new resource."""
    # Check for duplicate URL
    existing = await db.execute(select(Resource).where(Resource.url == data.url))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Resource with this URL already exists")

    resource = Resource(
        title=data.title,
        url=data.url,
        source=data.source,
        category=data.category,
        priority=data.priority,
        status=data.status,
        summary=data.summary,
        raw_content=data.raw_content,
        notes=data.notes,
        authors=data.authors,
        published_date=data.published_date,
        metadata_json=data.metadata_json,
    )

    # Resolve or create tags
    if data.tag_names:
        for tag_name in data.tag_names:
            result = await db.execute(select(Tag).where(Tag.name == tag_name))
            tag = result.scalar_one_or_none()
            if not tag:
                tag = Tag(name=tag_name)
                db.add(tag)
            resource.tags.append(tag)

    db.add(resource)
    await db.flush()
    await db.refresh(resource)
    logger.info("Created resource id=%s title='%s'", resource.id, resource.title)
    return ResourceRead.model_validate(resource)


@router.patch("/{resource_id}", response_model=ResourceRead)
async def update_resource(
    resource_id: str,
    data: ResourceUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Partially update a resource."""
    result = await db.execute(
        select(Resource).options(selectinload(Resource.tags)).where(Resource.id == resource_id)
    )
    resource = result.scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")

    update_data = data.model_dump(exclude_unset=True)
    tag_names = update_data.pop("tag_names", None)

    for field, value in update_data.items():
        setattr(resource, field, value)

    if tag_names is not None:
        resource.tags.clear()
        for tag_name in tag_names:
            result = await db.execute(select(Tag).where(Tag.name == tag_name))
            tag = result.scalar_one_or_none()
            if not tag:
                tag = Tag(name=tag_name)
                db.add(tag)
            resource.tags.append(tag)

    await db.flush()
    await db.refresh(resource)
    return ResourceRead.model_validate(resource)


@router.delete("/{resource_id}", status_code=204)
async def delete_resource(resource_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a resource."""
    result = await db.execute(select(Resource).where(Resource.id == resource_id))
    resource = result.scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    await db.delete(resource)
