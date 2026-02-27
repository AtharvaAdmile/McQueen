"""ProductHunt scraper — fetches AI/ML product launches."""

from __future__ import annotations

import logging

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

PH_URL = "https://www.producthunt.com/topics/artificial-intelligence"


class ProductHuntScraper:
    """Scrape AI product launches from ProductHunt."""

    async def fetch(self, max_results: int = 20) -> list[dict]:
        resources: list[dict] = []

        async with httpx.AsyncClient(
            timeout=30,
            follow_redirects=True,
            headers={"User-Agent": "McQueen-Research-Hub/0.1"},
        ) as client:
            try:
                resp = await client.get(PH_URL)
                resp.raise_for_status()

                soup = BeautifulSoup(resp.text, "lxml")

                # ProductHunt uses dynamic rendering, so we parse what's available
                # in the SSR HTML. Links in the topic page.
                links = soup.select("a[href*='/posts/']")
                seen_urls: set[str] = set()

                for link in links:
                    if len(resources) >= max_results:
                        break

                    href = link.get("href", "")
                    if not href or href in seen_urls:
                        continue
                    seen_urls.add(href)

                    full_url = f"https://www.producthunt.com{href}" if href.startswith("/") else href
                    title = link.get_text(strip=True) or href.split("/")[-1].replace("-", " ").title()

                    if not title or len(title) < 3:
                        continue

                    resources.append({
                        "title": title,
                        "url": full_url,
                        "source": "producthunt",
                        "resource_type": "tool",
                        "description": f"AI product launch: {title}",
                    })

            except Exception as e:
                logger.warning("ProductHunt scrape error: %s", e)

        logger.info("ProductHunt: fetched %d products", len(resources))
        return resources
