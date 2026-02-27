"""Resource model — represents a tracked AI/ML resource."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    Float,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import relationship

from app.database import Base


class ResourceType(str, enum.Enum):
    PAPER = "paper"
    TOOL = "tool"
    MODEL = "model"
    DATASET = "dataset"
    FRAMEWORK = "framework"
    ARTICLE = "article"
    OTHER = "other"


class ResourceStatus(str, enum.Enum):
    NEW = "new"
    ANALYZED = "analyzed"
    CONTENT_READY = "content_ready"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class Resource(Base):
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False, index=True)
    url = Column(String(2048), nullable=False, unique=True)
    source = Column(String(100), nullable=False, index=True)  # arxiv, github, etc.
    resource_type = Column(Enum(ResourceType), nullable=False, default=ResourceType.OTHER)
    status = Column(Enum(ResourceStatus), nullable=False, default=ResourceStatus.NEW)

    # Content fields
    description = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)  # AI-generated summary
    key_insights = Column(Text, nullable=True)  # JSON array of insights
    raw_content = Column(Text, nullable=True)

    # Metadata
    authors = Column(String(1000), nullable=True)
    published_date = Column(DateTime, nullable=True)
    relevance_score = Column(Float, nullable=True, default=0.0)
    stars = Column(Integer, nullable=True)  # GitHub stars, etc.

    # Timestamps
    discovered_at = Column(DateTime, nullable=False, server_default=func.now())
    analyzed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    tags = relationship("Tag", secondary="resource_tags", back_populates="resources", lazy="selectin")
    content_ideas = relationship("ContentIdea", back_populates="resource", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Resource(id={self.id}, title='{self.title[:40]}…', type={self.resource_type})>"
