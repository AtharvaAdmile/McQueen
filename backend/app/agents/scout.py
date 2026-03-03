"""Scout Agent — monitors data sources and discovers new AI/ML resources.

The Scout orchestrates scraper modules, deduplicates results against
the database, assigns initial priority based on signals, and returns
validated ``ResourceCreate`` objects ready for persistence.
"""

from __future__ import annotations

import logging
from typing import Any, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.resource import Resource, ResourceCategory, ResourcePriority
from app.schemas.resource import ResourceCreate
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

# ── Priority scoring thresholds ──────────────────────────────

_PRIORITY_RULES: list[tuple[str, Any, ResourcePriority]] = [
    # (metadata key, threshold, priority)
    ("github_stars", 5000, ResourcePriority.CRITICAL),
    ("github_stars", 1000, ResourcePriority.HIGH),
    ("citation_count", 100, ResourcePriority.CRITICAL),
    ("citation_count", 50, ResourcePriority.HIGH),
    ("citation_count", 10, ResourcePriority.MEDIUM),
    ("github_stars", 100, ResourcePriority.MEDIUM),
]


def _score_priority(metadata: dict) -> ResourcePriority:
    """Assign initial priority based on signal strength."""
    for key, threshold, priority in _PRIORITY_RULES:
        value = metadata.get(key)
        if value is not None and isinstance(value, (int, float)) and value >= threshold:
            return priority
    return ResourcePriority.LOW


def _infer_category(url: str, source: str) -> ResourceCategory:
    """Rule-based category inference from URL/source."""
    url_lower = url.lower()
    if "arxiv.org" in url_lower:
        return ResourceCategory.PAPER
    if "github.com" in url_lower:
        return ResourceCategory.TOOL
    if "huggingface.co/datasets" in url_lower:
        return ResourceCategory.DATASET
    if "huggingface.co" in url_lower:
        return ResourceCategory.MODEL
    if "producthunt.com" in url_lower:
        return ResourceCategory.TOOL

    source_lower = source.lower()
    if source_lower in ("arxiv", "papers"):
        return ResourceCategory.PAPER
    if source_lower in ("github",):
        return ResourceCategory.TOOL

    return ResourceCategory.ARTICLE


class ScoutAgent:
    """Orchestrates scrapers to discover new resources from multiple sources.

    Args:
        db: Async SQLAlchemy session for deduplication checks.
        sources: List of source keys to scrape (default: all).
        max_results: Max results per scraper.
        keywords: Optional keywords to filter results.
    """

    def __init__(
        self,
        db: Optional[AsyncSession] = None,
        sources: Optional[list[str]] = None,
        max_results: int = 20,
        keywords: Optional[list[str]] = None,
    ):
        self.db = db
        self.sources = sources or list(SCRAPER_REGISTRY.keys())
        self.max_results = max_results
        self.keywords = keywords or []

    async def run(self) -> List[ResourceCreate]:
        """Execute scouting across all configured sources.

        Returns:
            Deduplicated list of ``ResourceCreate`` objects.
        """
        raw_items: list[dict] = []

        for source_name in self.sources:
            scraper_cls = SCRAPER_REGISTRY.get(source_name)
            if not scraper_cls:
                logger.warning("Unknown source: %s — skipping", source_name)
                continue

            try:
                logger.info("🔍 Scouting source: %s", source_name)
                scraper = scraper_cls()
                items = await scraper.fetch(max_results=self.max_results)
                raw_items.extend(items)
                logger.info("  → Found %d items from %s", len(items), source_name)
            except Exception as exc:
                logger.error(
                    "Error scouting %s: %s", source_name, exc, exc_info=True
                )

        # ── Keyword filtering ────────────────────────────────
        if self.keywords:
            kw_lower = [k.lower() for k in self.keywords]
            raw_items = [
                item
                for item in raw_items
                if any(
                    kw in (item.get("title", "") + " " + item.get("description", "")).lower()
                    for kw in kw_lower
                )
            ]

        # ── Deduplication against DB ─────────────────────────
        if self.db is not None:
            raw_items = await self._deduplicate(raw_items)

        # ── Convert to ResourceCreate ────────────────────────
        resources: list[ResourceCreate] = []
        seen_urls: set[str] = set()

        for item in raw_items:
            url = item.get("url", "")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)

            source = item.get("source", "unknown")
            metadata = item.get("metadata_json") or item.get("metadata") or {}

            resource = ResourceCreate(
                title=item.get("title", "Untitled"),
                url=url,
                source=source,
                category=_infer_category(url, source),
                priority=_score_priority(metadata),
                raw_content=item.get("raw_content") or item.get("description"),
                summary=item.get("description"),
                authors=item.get("authors"),
                published_date=item.get("published_date"),
                metadata_json=metadata if metadata else None,
            )
            resources.append(resource)

        logger.info(
            "Scout finished: %d resources ready for ingestion (from %d raw items)",
            len(resources),
            len(raw_items),
        )
        return resources

    async def _deduplicate(self, items: list[dict]) -> list[dict]:
        """Remove items whose URLs already exist in the database."""
        urls = [item.get("url") for item in items if item.get("url")]
        if not urls:
            return items

        result = await self.db.execute(
            select(Resource.url).where(Resource.url.in_(urls))
        )
        existing_urls = {row[0] for row in result.all()}

        before = len(items)
        items = [item for item in items if item.get("url") not in existing_urls]
        deduped = before - len(items)
        if deduped:
            logger.info("  → Deduplicated %d already-known URLs", deduped)

        return items
