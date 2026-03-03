"""Pydantic schemas for Resource models."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict

from app.models.resource import ResourceCategory, ResourcePriority, ResourceStatus
from app.schemas.content import ContentIdeaResponse
from app.schemas.tag import TagResponse


class ResourceTagResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tag: TagResponse
    auto_generated: bool
    confidence: Optional[float]


class ResourceCreate(BaseModel):
    title: str
    url: str
    source: str
    category: ResourceCategory
    priority: Optional[ResourcePriority] = ResourcePriority.MEDIUM
    status: Optional[ResourceStatus] = ResourceStatus.UNREAD
    summary: Optional[str] = None
    raw_content: Optional[str] = None
    notes: Optional[str] = None
    authors: Optional[List[str]] = None
    published_date: Optional[datetime] = None
    metadata_json: Optional[Dict[str, Any]] = None
    embedding: Optional[List[float]] = None
    
    tag_names: Optional[List[str]] = None


class ResourceUpdate(BaseModel):
    title: Optional[str] = None
    url: Optional[str] = None
    source: Optional[str] = None
    category: Optional[ResourceCategory] = None
    priority: Optional[ResourcePriority] = None
    status: Optional[ResourceStatus] = None
    summary: Optional[str] = None
    raw_content: Optional[str] = None
    notes: Optional[str] = None
    authors: Optional[List[str]] = None
    published_date: Optional[datetime] = None
    metadata_json: Optional[Dict[str, Any]] = None
    embedding: Optional[List[float]] = None
    
    tag_names: Optional[List[str]] = None


class ResourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    url: str
    source: str
    category: ResourceCategory
    priority: ResourcePriority
    status: ResourceStatus
    summary: Optional[str]
    raw_content: Optional[str]
    notes: Optional[str]
    authors: Optional[List[str]]
    published_date: Optional[datetime]
    date_added: datetime
    date_modified: datetime
    metadata_json: Optional[Dict[str, Any]]
    
    tags: List[ResourceTagResponse] = []
    content_ideas: List[ContentIdeaResponse] = []


# Alias used by API endpoints
ResourceRead = ResourceResponse


class ResourceList(BaseModel):
    items: List[ResourceResponse] = []
    total: int = 0
    page: int = 1
    page_size: int = 20
