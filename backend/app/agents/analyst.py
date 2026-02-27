"""Analyst Agent — summarizes and extracts insights from resources using LLM."""

from __future__ import annotations

import json
import logging

from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)

ANALYSIS_PROMPT = """You are an AI/ML research analyst. Analyze the following resource and provide:
1. A concise summary (2-3 sentences)
2. Key insights (3-5 bullet points)
3. A relevance score from 0.0 to 1.0 (how relevant is this for AI/ML practitioners)

Resource:
Title: {title}
Source: {source}
Description: {description}
Content: {content}

Respond in this exact JSON format:
{{
  "summary": "...",
  "key_insights": ["insight1", "insight2", ...],
  "relevance_score": 0.85
}}"""


class AnalystAgent:
    """Uses LLM to analyze and summarize resources."""

    def __init__(self):
        self.llm = LLMService()

    async def analyze(self, resource_data: dict) -> dict:
        """Analyze a single resource and return summary/insights."""
        prompt = ANALYSIS_PROMPT.format(
            title=resource_data.get("title", ""),
            source=resource_data.get("source", ""),
            description=resource_data.get("description", ""),
            content=resource_data.get("raw_content", resource_data.get("description", ""))[:4000],
        )

        try:
            response = await self.llm.generate(
                prompt=prompt,
                model_key="analysis",
                temperature=0.3,
                max_tokens=1000,
            )

            result = json.loads(response)
            logger.info("Analyzed resource: '%s' → score=%.2f", resource_data.get("title"), result.get("relevance_score", 0))
            return {
                "summary": result.get("summary", ""),
                "key_insights": json.dumps(result.get("key_insights", [])),
                "relevance_score": result.get("relevance_score", 0.5),
            }
        except (json.JSONDecodeError, KeyError) as e:
            logger.error("Failed to parse LLM response for '%s': %s", resource_data.get("title"), e)
            return {
                "summary": "Analysis failed — raw LLM response could not be parsed.",
                "key_insights": "[]",
                "relevance_score": 0.5,
            }
        except Exception as e:
            logger.error("Analysis failed for '%s': %s", resource_data.get("title"), e, exc_info=True)
            raise
