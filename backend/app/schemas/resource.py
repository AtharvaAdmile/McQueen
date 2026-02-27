"""Pydantic v2 schemas for Resource CRUD."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.models.resource import ResourceStatus, ResourceType


# ── Tag (nested) ──────────────────────────────────────────────
class TagBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    color: Optional[str] = "#6366f1"


# ── Resource ──────────────────────────────────────────────────
class ResourceBase(BaseModel):
    title: str = Field(..., max_length=500)
    url: str = Field(..., max_length=2048)
    source: str = Field(..., max_length=100)
    resource_type: ResourceType = ResourceType.OTHER
    description: Optional[str] = None
    authors: Optional[str] = None
    published_date: Optional[datetime] = None


class ResourceCreate(ResourceBase):
    tag_names: List[str] = Field(default_factory=list)


class ResourceUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = None
    summary: Optional[str] = None
    key_insights: Optional[str] = None
    status: Optional[ResourceStatus] = None
    resource_type: Optional[ResourceType] = None
    relevance_score: Optional[float] = None
    tag_names: Optional[List[str]] = None


class ResourceRead(ResourceBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: ResourceStatus
    summary: Optional[str] = None
    key_insights: Optional[str] = None
    relevance_score: Optional[float] = 0.0
    stars: Optional[int] = None
    discovered_at: datetime
    analyzed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    tags: List[TagBrief] = []


class ResourceList(BaseModel):
    items: List[ResourceRead]
    total: int
    page: int = 1
    page_size: int = 20
