"""Pydantic v2 schemas for Content Ideas."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.content_idea import ContentStatus, Platform


class ContentIdeaBase(BaseModel):
    platform: Platform
    title: str = Field(..., max_length=500)
    hook: Optional[str] = None
    body: Optional[str] = None
    hashtags: Optional[str] = None


class ContentIdeaCreate(ContentIdeaBase):
    resource_id: int


class ContentIdeaUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=500)
    hook: Optional[str] = None
    body: Optional[str] = None
    hashtags: Optional[str] = None
    status: Optional[ContentStatus] = None


class ContentIdeaRead(ContentIdeaBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resource_id: int
    status: ContentStatus
    created_at: datetime
    updated_at: datetime


class ContentIdeaList(BaseModel):
    items: List[ContentIdeaRead]
    total: int


class ContentGenerateRequest(BaseModel):
    resource_id: int
    platforms: List[Platform] = Field(
        default=[Platform.TWITTER, Platform.LINKEDIN, Platform.MEDIUM]
    )
    tone: Optional[str] = "professional"
    additional_instructions: Optional[str] = None
