"""RSS Feed scraper — aggregates AI/ML content from curated RSS feeds."""

from __future__ import annotations

import logging
from datetime import datetime
from email.utils import parsedate_to_datetime

import feedparser
import httpx

logger = logging.getLogger(__name__)

DEFAULT_FEEDS = [
    "https://blog.google/technology/ai/rss/",
    "https://openai.com/blog/rss.xml",
    "https://ai.meta.com/blog/rss/",
    "https://deepmind.google/blog/rss.xml",
    "https://huggingface.co/blog/feed.xml",
    "https://www.microsoft.com/en-us/research/feed/",
    "https://machinelearningmastery.com/feed/",
]


class RSSFeedScraper:
    """Aggregates resources from curated AI/ML RSS feeds."""

    def __init__(self, feeds: list[str] | None = None):
        self.feeds = feeds or DEFAULT_FEEDS

    async def fetch(self, max_results: int = 20) -> list[dict]:
        resources: list[dict] = []

        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            for feed_url in self.feeds:
                if len(resources) >= max_results:
                    break

                try:
                    resp = await client.get(feed_url)
                    resp.raise_for_status()

                    feed = feedparser.parse(resp.text)
                    feed_title = feed.feed.get("title", feed_url)

                    for entry in feed.entries[: max_results - len(resources)]:
                        pub_date = None
                        if hasattr(entry, "published"):
                            try:
                                pub_date = parsedate_to_datetime(entry.published)
                            except (ValueError, TypeError):
                                pass

                        description = entry.get("summary", entry.get("description", ""))
                        # Strip HTML tags from description
                        if "<" in description:
                            from bs4 import BeautifulSoup
                            description = BeautifulSoup(description, "lxml").get_text(strip=True)

                        resources.append({
                            "title": entry.get("title", "Untitled"),
                            "url": entry.get("link", ""),
                            "source": "rss",
                            "resource_type": "article",
                            "description": description[:1000],
                            "authors": feed_title,
                            "published_date": pub_date,
                        })

                except Exception as e:
                    logger.warning("RSS feed error for %s: %s", feed_url, e)

        logger.info("RSS: fetched %d articles from %d feeds", len(resources), len(self.feeds))
        return resources
