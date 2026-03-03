"""Resource model — represents a tracked AI/ML resource."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector

from app.database import Base


class ResourceCategory(str, enum.Enum):
    PAPER = "paper"
    TOOL = "tool"
    MODEL = "model"
    DATASET = "dataset"
    FRAMEWORK = "framework"
    ARTICLE = "article"


class ResourcePriority(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ResourceStatus(str, enum.Enum):
    UNREAD = "unread"
    READING = "reading"
    SUMMARIZED = "summarized"
    PUBLISHED = "published"


class Resource(Base):
    __tablename__ = "resources"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(500), nullable=False, index=True)
    url = Column(String(2000), nullable=False, unique=True)
    source = Column(String(100), nullable=False)  # e.g., "arXiv", "GitHub", etc.
    category = Column(Enum(ResourceCategory), nullable=False)
    priority = Column(Enum(ResourcePriority), nullable=False, default=ResourcePriority.MEDIUM)
    status = Column(Enum(ResourceStatus), nullable=False, default=ResourceStatus.UNREAD)

    summary = Column(Text, nullable=True)
    raw_content = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)

    authors = Column(ARRAY(String), nullable=True)
    published_date = Column(DateTime(timezone=True), nullable=True)

    date_added = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)
    date_modified = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    metadata_json = Column(JSONB, nullable=True)
    embedding = Column(Vector(1536), nullable=True)

    # Relationships
    tags = relationship("ResourceTag", back_populates="resource", cascade="all, delete-orphan", lazy="selectin")
    content_ideas = relationship("ContentIdea", back_populates="resource", cascade="all, delete-orphan", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Resource(id={self.id}, title='{self.title[:40]}…')>"
