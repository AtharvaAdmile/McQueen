"""Unit tests for LLM service — model routing, caching, fallback, structured output."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.agent_schemas import AnalysisResult, ClassificationResult
from app.services.llm_service import (
    LLMService,
    ModelType,
    _cache_key,
    _extract_json,
)


# ── Helper fixtures ──────────────────────────────────────────


def _mock_chat_response(content: str, prompt_tokens: int = 10, completion_tokens: int = 20):
    """Build a mock OpenAI ChatCompletion response."""
    choice = MagicMock()
    choice.message.content = content

    usage = MagicMock()
    usage.prompt_tokens = prompt_tokens
    usage.completion_tokens = completion_tokens

    response = MagicMock()
    response.choices = [choice]
    response.usage = usage
    return response


@pytest.fixture
def llm():
    """Construct an LLMService with mocked OpenAI client."""
    service = LLMService()
    return service


# ── Unit Tests ───────────────────────────────────────────────


class TestExtractJson:
    """Test the JSON extraction helper."""

    def test_plain_json(self):
        assert json.loads(_extract_json('{"key": "value"}')) == {"key": "value"}

    def test_markdown_fenced(self):
        text = '```json\n{"key": "value"}\n```'
        assert json.loads(_extract_json(text)) == {"key": "value"}

    def test_text_before_json(self):
        text = 'Here is the result:\n{"key": "value"}'
        assert json.loads(_extract_json(text)) == {"key": "value"}

    def test_array(self):
        text = '[1, 2, 3]'
        assert json.loads(_extract_json(text)) == [1, 2, 3]


class TestCacheKey:
    """Test cache key generation."""

    def test_deterministic(self):
        k1 = _cache_key("model-a", "hello", 0.3)
        k2 = _cache_key("model-a", "hello", 0.3)
        assert k1 == k2

    def test_different_params(self):
        k1 = _cache_key("model-a", "hello", 0.3)
        k2 = _cache_key("model-a", "hello", 0.7)
        assert k1 != k2


class TestModelRouting:
    """Test that model routing selects the correct primary model."""

    @pytest.mark.asyncio
    async def test_summarization_uses_primary(self, llm):
        """SUMMARIZATION should try kimi-k2.5 first."""
        mock_response = _mock_chat_response("Summary text")

        with patch.object(llm._client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_response
            result = await llm.complete("test prompt", model_type=ModelType.SUMMARIZATION, use_cache=False)

        assert result == "Summary text"
        call_kwargs = mock_create.call_args[1]
        assert "kimi" in call_kwargs["model"] or "moonshotai" in call_kwargs["model"]

    @pytest.mark.asyncio
    async def test_classification_uses_glm(self, llm):
        """CLASSIFICATION should try glm-4.7 first."""
        mock_response = _mock_chat_response('{"category":"paper","priority":"high","tags":["ai"]}')

        with patch.object(llm._client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_response
            result = await llm.complete(
                "classify this",
                model_type=ModelType.CLASSIFICATION,
                response_format=ClassificationResult,
                use_cache=False,
            )

        assert isinstance(result, ClassificationResult)
        assert result.category == "paper"
        call_kwargs = mock_create.call_args[1]
        assert "glm" in call_kwargs["model"] or "z-ai" in call_kwargs["model"]


class TestFallbackChain:
    """Test that the fallback chain works when primary fails."""

    @pytest.mark.asyncio
    async def test_fallback_on_error(self, llm):
        """If the primary model fails, the next model in chain should be tried."""
        fail_response = Exception("rate limited")
        success_response = _mock_chat_response("fallback result")

        with patch.object(llm._client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
            # Fail 3 times (retry exhaustion for primary), then succeed on fallback
            mock_create.side_effect = [
                fail_response, fail_response, fail_response,  # primary retries
                success_response,  # fallback model
            ]
            result = await llm.complete("test", model_type=ModelType.SUMMARIZATION, use_cache=False)

        assert result == "fallback result"
        assert mock_create.call_count == 4


class TestStructuredOutput:
    """Test Pydantic validation of structured LLM output."""

    @pytest.mark.asyncio
    async def test_valid_analysis_result(self, llm):
        """Valid JSON matching AnalysisResult schema should parse correctly."""
        analysis_json = json.dumps({
            "summary": "This is a test summary.",
            "key_insights": ["insight1", "insight2"],
            "tags": ["ai", "ml"],
            "category_suggestion": "paper",
            "priority_suggestion": "high",
            "priority_reason": "Important paper",
            "content_ideas": [],
            "related_topics": ["deep-learning"],
            "target_audience": "researchers",
        })
        mock_response = _mock_chat_response(analysis_json)

        with patch.object(llm._client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_response
            result = await llm.complete(
                "analyze this",
                model_type=ModelType.SUMMARIZATION,
                response_format=AnalysisResult,
                use_cache=False,
            )

        assert isinstance(result, AnalysisResult)
        assert result.summary == "This is a test summary."
        assert result.priority_suggestion == "high"
        assert len(result.tags) == 2

    @pytest.mark.asyncio
    async def test_invalid_json_raises(self, llm):
        """Invalid JSON should raise after exhausting all models in the chain."""
        mock_response = _mock_chat_response("not json at all!")

        with patch.object(llm._client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_response
            with pytest.raises(RuntimeError, match="chain exhausted"):
                await llm.complete(
                    "test",
                    model_type=ModelType.CLASSIFICATION,
                    response_format=ClassificationResult,
                    use_cache=False,
                )


class TestTokenTracking:
    """Test token usage tracking."""

    @pytest.mark.asyncio
    async def test_tokens_recorded(self, llm):
        """Token stats should update after a call."""
        mock_response = _mock_chat_response("result", prompt_tokens=50, completion_tokens=100)

        with patch.object(llm._client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_response
            await llm.complete("test", use_cache=False)

        stats = llm.token_stats
        assert stats["total_prompt_tokens"] == 50
        assert stats["total_completion_tokens"] == 100
        assert stats["total_calls"] == 1
