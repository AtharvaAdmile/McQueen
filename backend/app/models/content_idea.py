"""ContentIdea model — content pipeline tracker."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Enum, ForeignKey, String, Text, Boolean, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Platform(str, enum.Enum):
    TWITTER = "twitter"
    LINKEDIN = "linkedin"
    MEDIUM = "medium"
    ALL = "all"


class ContentType(str, enum.Enum):
    THREAD = "thread"
    POST = "post"
    ARTICLE = "article"
    CAROUSEL = "carousel"
    TUTORIAL = "tutorial"


class IdeaStatus(str, enum.Enum):
    IDEA = "idea"
    DRAFTING = "drafting"
    REVIEW = "review"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"


class ContentIdea(Base):
    __tablename__ = "content_ideas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resource_id = Column(UUID(as_uuid=True), ForeignKey("resources.id", ondelete="CASCADE"), nullable=False)
    
    title = Column(String(500), nullable=False)
    platform = Column(Enum(Platform), nullable=False)
    content_type = Column(Enum(ContentType), nullable=False)
    draft = Column(Text, nullable=True)
    status = Column(Enum(IdeaStatus), nullable=False, default=IdeaStatus.IDEA)
    scheduled_date = Column(DateTime(timezone=True), nullable=True)
    published_url = Column(String(2000), nullable=True)
    ai_generated = Column(Boolean, nullable=False, default=False)
    
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    resource = relationship("Resource", back_populates="content_ideas")

    def __repr__(self) -> str:
        return f"<ContentIdea(id={self.id}, title='{self.title[:30]}…')>"
