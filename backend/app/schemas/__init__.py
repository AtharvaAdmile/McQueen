"""Schemas init module."""

from .common import FilterParams, PaginatedResponse
from .content import ContentIdeaCreate, ContentIdeaResponse, ContentIdeaUpdate
from .resource import ResourceCreate, ResourceResponse, ResourceUpdate
from .tag import TagCreate, TagResponse

ResourceListResponse = PaginatedResponse[ResourceResponse]

__all__ = [
    "FilterParams",
    "PaginatedResponse",
    "ContentIdeaCreate",
    "ContentIdeaUpdate",
    "ContentIdeaResponse",
    "ResourceCreate",
    "ResourceUpdate",
    "ResourceResponse",
    "ResourceListResponse",
    "TagCreate",
    "TagResponse",
]
