"""Pydantic schemas for Content Idea models."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.content_idea import ContentType, IdeaStatus, Platform


class ContentIdeaCreate(BaseModel):
    resource_id: uuid.UUID
    title: str
    platform: Platform
    content_type: ContentType
    draft: Optional[str] = None
    status: Optional[IdeaStatus] = IdeaStatus.IDEA
    scheduled_date: Optional[datetime] = None
    published_url: Optional[str] = None
    ai_generated: Optional[bool] = False


class ContentIdeaUpdate(BaseModel):
    title: Optional[str] = None
    platform: Optional[Platform] = None
    content_type: Optional[ContentType] = None
    draft: Optional[str] = None
    status: Optional[IdeaStatus] = None
    scheduled_date: Optional[datetime] = None
    published_url: Optional[str] = None


class ContentIdeaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    resource_id: uuid.UUID
    title: str
    platform: Platform
    content_type: ContentType
    draft: Optional[str]
    status: IdeaStatus
    scheduled_date: Optional[datetime]
    published_url: Optional[str]
    ai_generated: bool
    created_at: datetime
    updated_at: datetime
