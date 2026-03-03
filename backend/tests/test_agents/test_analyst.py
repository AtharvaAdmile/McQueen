"""Unit tests for the Analyst agent."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

import pytest

from app.agents.analyst import AnalystAgent
from app.schemas.agent_schemas import AnalysisResult


@pytest.fixture
def sample_analysis_result():
    return AnalysisResult(
        summary="A groundbreaking paper on attention mechanisms.",
        key_insights=[
            "Replaces recurrence with self-attention",
            "Achieves SOTA on machine translation",
            "Introduces multi-head attention",
        ],
        tags=["nlp", "transformers", "attention", "machine-translation", "deep-learning"],
        category_suggestion="paper",
        priority_suggestion="critical",
        priority_reason="Foundational paper that changed NLP",
        content_ideas=[
            {
                "title": "Why Transformers Changed Everything",
                "platform": "twitter",
                "type": "thread",
                "angle": "Explain the key innovation in simple terms",
            }
        ],
        related_topics=["bert", "gpt", "self-attention"],
        target_audience="researchers",
    )


class TestAnalystAgent:
    """Test Analyst with mocked LLM."""

    @pytest.mark.asyncio
    async def test_analyze_returns_validated_result(self, sample_analysis_result):
        agent = AnalystAgent()

        with patch.object(agent.llm, "complete", new_callable=AsyncMock) as mock:
            mock.return_value = sample_analysis_result
            result = await agent.analyze({
                "title": "Attention Is All You Need",
                "source": "arXiv",
                "raw_content": "We propose a new simple network architecture, the Transformer...",
            })

        assert isinstance(result, AnalysisResult)
        assert result.priority_suggestion == "critical"
        assert len(result.tags) == 5
        assert len(result.content_ideas) == 1

    @pytest.mark.asyncio
    async def test_analyze_truncates_long_content(self, sample_analysis_result):
        agent = AnalystAgent()

        long_content = "x" * 50000

        with patch.object(agent.llm, "complete", new_callable=AsyncMock) as mock:
            mock.return_value = sample_analysis_result
            result = await agent.analyze({
                "title": "Long Paper",
                "source": "arXiv",
                "raw_content": long_content,
            })

        # The prompt should be called with truncated content
        call_args = mock.call_args
        prompt = call_args[1]["prompt"] if "prompt" in call_args[1] else call_args[0][0]
        assert len(prompt) < len(long_content)

    @pytest.mark.asyncio
    async def test_analyze_failure_propagates(self):
        agent = AnalystAgent()

        with patch.object(agent.llm, "complete", new_callable=AsyncMock) as mock:
            mock.side_effect = RuntimeError("All models exhausted")
            with pytest.raises(RuntimeError):
                await agent.analyze({
                    "title": "Test",
                    "source": "test",
                    "raw_content": "test content",
                })
