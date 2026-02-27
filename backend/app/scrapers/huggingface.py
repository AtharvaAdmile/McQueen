"""HuggingFace scraper — fetches trending models and datasets."""

from __future__ import annotations

import logging

import httpx

logger = logging.getLogger(__name__)

HF_API_BASE = "https://huggingface.co/api"


class HuggingFaceScraper:
    """Fetch trending models and datasets from HuggingFace Hub API."""

    async def fetch(self, max_results: int = 20) -> list[dict]:
        resources: list[dict] = []
        per_type = max_results // 2

        async with httpx.AsyncClient(timeout=30) as client:
            # Trending models
            try:
                resp = await client.get(
                    f"{HF_API_BASE}/models",
                    params={"sort": "trending", "limit": per_type, "direction": -1},
                )
                resp.raise_for_status()
                models = resp.json()

                for m in models:
                    model_id = m.get("modelId", m.get("id", ""))
                    resources.append({
                        "title": model_id,
                        "url": f"https://huggingface.co/{model_id}",
                        "source": "huggingface",
                        "resource_type": "model",
                        "description": m.get("description", m.get("pipeline_tag", "")),
                        "stars": m.get("likes", 0),
                        "authors": m.get("author", ""),
                    })
            except Exception as e:
                logger.warning("HuggingFace models error: %s", e)

            # Trending datasets
            try:
                resp = await client.get(
                    f"{HF_API_BASE}/datasets",
                    params={"sort": "trending", "limit": per_type, "direction": -1},
                )
                resp.raise_for_status()
                datasets = resp.json()

                for d in datasets:
                    dataset_id = d.get("id", "")
                    resources.append({
                        "title": dataset_id,
                        "url": f"https://huggingface.co/datasets/{dataset_id}",
                        "source": "huggingface",
                        "resource_type": "dataset",
                        "description": d.get("description", ""),
                        "stars": d.get("likes", 0),
                        "authors": d.get("author", ""),
                    })
            except Exception as e:
                logger.warning("HuggingFace datasets error: %s", e)

        logger.info("HuggingFace: fetched %d resources", len(resources))
        return resources
