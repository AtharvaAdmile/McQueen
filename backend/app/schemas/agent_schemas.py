"""Pydantic schemas for validating AI agent LLM outputs."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


# ── Analyst Agent Output ─────────────────────────────────────


class ContentIdeaSuggestion(BaseModel):
    """A single content idea returned by the Analyst."""

    title: str
    platform: str = Field(description="twitter|linkedin|medium")
    type: str = Field(description="thread|post|article")
    angle: str


class AnalysisResult(BaseModel):
    """Structured output returned by the Analyst agent."""

    summary: str = Field(description="2-3 sentence summary")
    key_insights: List[str] = Field(min_length=1, max_length=10)
    tags: List[str] = Field(min_length=1, max_length=10)
    category_suggestion: str = Field(
        description="paper|tool|model|dataset|framework|article"
    )
    priority_suggestion: str = Field(description="critical|high|medium|low")
    priority_reason: str
    content_ideas: List[ContentIdeaSuggestion] = Field(default_factory=list)
    related_topics: List[str] = Field(default_factory=list)
    target_audience: str = Field(
        default="all",
        description="researchers|developers|beginners|all",
    )


# ── Classifier Agent Output ──────────────────────────────────


class ClassificationResult(BaseModel):
    """Structured output returned by the Classifier agent."""

    category: str = Field(description="paper|tool|model|dataset|framework|article")
    priority: str = Field(description="critical|high|medium|low")
    tags: List[str] = Field(min_length=1, max_length=5)


# ── Strategist Agent Output ──────────────────────────────────


class ContentPiece(BaseModel):
    """A single content suggestion in the weekly plan."""

    title: str
    platform: str = Field(description="twitter|linkedin|medium")
    format: str = Field(description="thread|post|article|tutorial|carousel")
    key_points: List[str]
    engagement_potential: str = Field(description="high|medium|low")
    reference_resource_ids: List[str] = Field(
        default_factory=list,
        description="Titles of resources to reference",
    )


class PostingScheduleEntry(BaseModel):
    """A single entry in the posting schedule."""

    day: str
    platform: str
    content_title: str


class WeeklyContentPlan(BaseModel):
    """Structured output returned by the Strategist agent."""

    trending_themes: List[str] = Field(min_length=1)
    content_gaps: List[str] = Field(default_factory=list)
    content_pieces: List[ContentPiece] = Field(min_length=1, max_length=10)
    posting_schedule: List[PostingScheduleEntry] = Field(default_factory=list)
