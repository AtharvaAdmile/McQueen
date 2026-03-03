"""Unit tests for the Strategist agent."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from app.agents.strategist import StrategistAgent
from app.schemas.agent_schemas import (
    ContentPiece,
    PostingScheduleEntry,
    WeeklyContentPlan,
)


@pytest.fixture
def sample_plan():
    return WeeklyContentPlan(
        trending_themes=["multimodal AI", "code generation", "small language models"],
        content_gaps=["edge deployment", "AI regulation"],
        content_pieces=[
            ContentPiece(
                title="The Rise of Multimodal AI",
                platform="linkedin",
                format="article",
                key_points=["GPT-4V", "Gemini", "Unified architectures"],
                engagement_potential="high",
                reference_resource_ids=["Multimodal LLM Survey"],
            ),
            ContentPiece(
                title="Code Generation Tools Compared",
                platform="twitter",
                format="thread",
                key_points=["Copilot", "Cursor", "Devin"],
                engagement_potential="high",
                reference_resource_ids=["Devin AI Agent"],
            ),
        ],
        posting_schedule=[
            PostingScheduleEntry(day="Monday", platform="linkedin", content_title="The Rise of Multimodal AI"),
            PostingScheduleEntry(day="Wednesday", platform="twitter", content_title="Code Generation Tools Compared"),
        ],
    )


@pytest.fixture
def sample_resources():
    return [
        {
            "id": "1",
            "title": "Multimodal LLM Survey",
            "source": "arXiv",
            "summary": "A comprehensive survey of multimodal large language models.",
            "tags": ["multimodal", "llm", "survey"],
            "priority": "high",
        },
        {
            "id": "2",
            "title": "Devin AI Agent",
            "source": "Product Hunt",
            "summary": "An AI coding agent that can solve real engineering tasks.",
            "tags": ["code-generation", "ai-agent", "automation"],
            "priority": "critical",
        },
    ]


class TestStrategistAgent:
    """Test Strategist with mocked LLM."""

    @pytest.mark.asyncio
    async def test_generate_weekly_plan(self, sample_plan, sample_resources):
        agent = StrategistAgent()

        with patch.object(agent.llm, "complete", new_callable=AsyncMock) as mock:
            mock.return_value = sample_plan
            result = await agent.generate_weekly_plan(resources=sample_resources)

        assert isinstance(result, WeeklyContentPlan)
        assert len(result.trending_themes) == 3
        assert len(result.content_pieces) == 2
        assert len(result.posting_schedule) == 2
        assert result.content_pieces[0].engagement_potential == "high"

    @pytest.mark.asyncio
    async def test_no_resources_raises(self):
        agent = StrategistAgent()

        with pytest.raises(ValueError, match="No resources available"):
            await agent.generate_weekly_plan(resources=[])

    @pytest.mark.asyncio
    async def test_llm_failure_propagates(self, sample_resources):
        agent = StrategistAgent()

        with patch.object(agent.llm, "complete", new_callable=AsyncMock) as mock:
            mock.side_effect = RuntimeError("API error")
            with pytest.raises(RuntimeError):
                await agent.generate_weekly_plan(resources=sample_resources)
