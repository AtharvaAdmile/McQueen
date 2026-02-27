"""Tag model — categorization labels for resources."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, func
from sqlalchemy.orm import relationship

from app.database import Base

# Association table for many-to-many Resource ↔ Tag
resource_tags = Table(
    "resource_tags",
    Base.metadata,
    Column("resource_id", Integer, ForeignKey("resources.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


class Tag(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    category = Column(String(50), nullable=True)  # e.g. "topic", "tech", "use-case"
    color = Column(String(7), nullable=True, default="#6366f1")  # hex color for UI

    created_at = Column(DateTime, nullable=False, server_default=func.now())

    # Relationships
    resources = relationship("Resource", secondary=resource_tags, back_populates="tags", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Tag(id={self.id}, name='{self.name}')>"
