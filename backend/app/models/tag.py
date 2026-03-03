"""Tag and ResourceTag models."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Boolean, Float, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


class Tag(Base):
    __tablename__ = "tags"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False, unique=True, index=True)
    category = Column(String(50), nullable=True)  # e.g., "topic", "technique", "domain"
    color = Column(String(7), nullable=True)
    usage_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # Relationships
    resources = relationship("ResourceTag", back_populates="tag", cascade="all, delete-orphan", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Tag(id={self.id}, name='{self.name}')>"


class ResourceTag(Base):
    __tablename__ = "resource_tags"

    resource_id = Column(UUID(as_uuid=True), ForeignKey("resources.id", ondelete="CASCADE"), primary_key=True)
    tag_id = Column(UUID(as_uuid=True), ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True)
    
    auto_generated = Column(Boolean, nullable=False, default=False)
    confidence = Column(Float, nullable=True)

    # Relationships
    resource = relationship("Resource", back_populates="tags")
    tag = relationship("Tag", back_populates="resources")

    def __repr__(self) -> str:
        return f"<ResourceTag(resource_id={self.resource_id}, tag_id={self.tag_id})>"
