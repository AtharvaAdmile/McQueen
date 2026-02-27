"""Classifier Agent — auto-tags and categorizes resources using LLM."""

from __future__ import annotations

import json
import logging

from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)

CLASSIFICATION_PROMPT = """You are an AI/ML resource classifier. Classify the following resource.

Resource:
Title: {title}
Source: {source}
Description: {description}

Determine:
1. resource_type: one of [paper, tool, model, dataset, framework, article, other]
2. tags: list of relevant topic tags (e.g. "NLP", "computer-vision", "reinforcement-learning", "LLM", "diffusion", "transformers")
3. categories: broader categories for the tags (e.g. "topic", "tech", "use-case")

Respond in this exact JSON format:
{{
  "resource_type": "paper",
  "tags": [
    {{"name": "NLP", "category": "topic"}},
    {{"name": "transformers", "category": "tech"}}
  ]
}}"""


class ClassifierAgent:
    """Uses LLM to classify and tag resources."""

    def __init__(self):
        self.llm = LLMService()

    async def classify(self, resource_data: dict) -> dict:
        """Classify a resource and return type + tags."""
        prompt = CLASSIFICATION_PROMPT.format(
            title=resource_data.get("title", ""),
            source=resource_data.get("source", ""),
            description=resource_data.get("description", "")[:2000],
        )

        try:
            response = await self.llm.generate(
                prompt=prompt,
                model_key="primary",
                temperature=0.2,
                max_tokens=500,
            )

            result = json.loads(response)
            logger.info(
                "Classified '%s' as type=%s with %d tags",
                resource_data.get("title"),
                result.get("resource_type"),
                len(result.get("tags", [])),
            )
            return result
        except (json.JSONDecodeError, KeyError) as e:
            logger.error("Classification parse error for '%s': %s", resource_data.get("title"), e)
            return {"resource_type": "other", "tags": []}
        except Exception as e:
            logger.error("Classification failed for '%s': %s", resource_data.get("title"), e, exc_info=True)
            raise
