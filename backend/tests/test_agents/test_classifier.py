"""Unit tests for the Classifier agent."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

import pytest

from app.agents.classifier import ClassifierAgent, _rule_based_classify
from app.schemas.agent_schemas import ClassificationResult


class TestRuleBasedClassify:
    """Test URL-pattern rule-based fallback."""

    def test_arxiv_url(self):
        result = _rule_based_classify("https://arxiv.org/abs/2401.123", "Attention Is All You Need")
        assert result.category == "paper"

    def test_github_url(self):
        result = _rule_based_classify("https://github.com/openai/whisper", "Whisper")
        assert result.category == "tool"

    def test_huggingface_dataset(self):
        result = _rule_based_classify("https://huggingface.co/datasets/squad", "SQuAD")
        assert result.category == "dataset"

    def test_huggingface_model(self):
        result = _rule_based_classify("https://huggingface.co/meta-llama/Llama-3", "Llama 3")
        assert result.category == "model"

    def test_unknown_url(self):
        result = _rule_based_classify("https://example.com/something", "Some Resource")
        assert result.category == "article"
        assert result.priority == "low"

    def test_llm_keyword_enrichment(self):
        result = _rule_based_classify("https://arxiv.org/abs/1234", "Large Language Model for Code")
        assert "llm" in result.tags


class TestClassifierAgent:
    """Test the full Classifier agent with mocked LLM."""

    @pytest.mark.asyncio
    async def test_successful_classification(self):
        agent = ClassifierAgent()
        expected = ClassificationResult(
            category="paper",
            priority="high",
            tags=["nlp", "transformers", "attention"],
        )

        with patch.object(agent.llm, "complete", new_callable=AsyncMock) as mock:
            mock.return_value = expected
            result = await agent.classify({
                "title": "Attention Is All You Need",
                "source": "arXiv",
                "url": "https://arxiv.org/abs/1706.03762",
                "description": "A new architecture...",
            })

        assert result.category == "paper"
        assert result.priority == "high"

    @pytest.mark.asyncio
    async def test_llm_failure_uses_rule_fallback(self):
        agent = ClassifierAgent()

        with patch.object(agent.llm, "complete", new_callable=AsyncMock) as mock:
            mock.side_effect = RuntimeError("API error")
            result = await agent.classify({
                "title": "New Vision Transformer",
                "source": "arXiv",
                "url": "https://arxiv.org/abs/2401.99999",
                "description": "",
            })

        # Should fall back to rule-based
        assert result.category == "paper"
        assert "computer-vision" in result.tags
