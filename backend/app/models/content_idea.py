"""ContentIdea model — AI-generated content suggestions tied to resources."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship

from app.database import Base


class Platform(str, enum.Enum):
    TWITTER = "twitter"
    LINKEDIN = "linkedin"
    MEDIUM = "medium"


class ContentStatus(str, enum.Enum):
    DRAFT = "draft"
    READY = "ready"
    PUBLISHED = "published"
    DISCARDED = "discarded"


class ContentIdea(Base):
    __tablename__ = "content_ideas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    resource_id = Column(Integer, ForeignKey("resources.id", ondelete="CASCADE"), nullable=False)

    platform = Column(Enum(Platform), nullable=False)
    status = Column(Enum(ContentStatus), nullable=False, default=ContentStatus.DRAFT)

    title = Column(String(500), nullable=False)
    hook = Column(Text, nullable=True)  # Opening line / hook
    body = Column(Text, nullable=True)  # Full draft content
    hashtags = Column(String(500), nullable=True)

    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    # Relationships
    resource = relationship("Resource", back_populates="content_ideas")

    def __repr__(self) -> str:
        return f"<ContentIdea(id={self.id}, platform={self.platform}, title='{self.title[:30]}…')>"
