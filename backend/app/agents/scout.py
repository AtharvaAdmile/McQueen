"""Scout Agent — monitors data sources and discovers new AI/ML resources."""

from __future__ import annotations

import logging
from typing import Any

from app.scrapers.arxiv import ArxivScraper
from app.scrapers.github_trending import GitHubTrendingScraper
from app.scrapers.huggingface import HuggingFaceScraper
from app.scrapers.producthunt import ProductHuntScraper
from app.scrapers.rss_feeds import RSSFeedScraper

logger = logging.getLogger(__name__)

SCRAPER_REGISTRY: dict[str, Any] = {
    "arxiv": ArxivScraper,
    "github": GitHubTrendingScraper,
    "huggingface": HuggingFaceScraper,
    "producthunt": ProductHuntScraper,
    "rss": RSSFeedScraper,
}


class ScoutAgent:
    """Orchestrates scrapers to discover new resources from multiple sources."""

    def __init__(self, sources: list[str] | None = None, max_results: int = 20):
        self.sources = sources or list(SCRAPER_REGISTRY.keys())
        self.max_results = max_results

    async def run(self) -> list[dict]:
        """Execute scouting across all configured sources."""
        all_resources: list[dict] = []

        for source_name in self.sources:
            scraper_cls = SCRAPER_REGISTRY.get(source_name)
            if not scraper_cls:
                logger.warning("Unknown source: %s — skipping", source_name)
                continue

            try:
                logger.info("🔍 Scouting source: %s", source_name)
                scraper = scraper_cls()
                resources = await scraper.fetch(max_results=self.max_results)
                all_resources.extend(resources)
                logger.info("  → Found %d resources from %s", len(resources), source_name)
            except Exception as e:
                logger.error("Error scouting %s: %s", source_name, e, exc_info=True)

        logger.info("Scout finished: %d total resources discovered", len(all_resources))
        return all_resources
