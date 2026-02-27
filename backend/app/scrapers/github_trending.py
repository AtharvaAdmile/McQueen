"""GitHub Trending scraper — fetches trending ML/AI repositories."""

from __future__ import annotations

import logging

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

GITHUB_TRENDING_URL = "https://github.com/trending"
TOPICS = ["machine-learning", "deep-learning", "artificial-intelligence", "nlp", "computer-vision"]


class GitHubTrendingScraper:
    """Scrape trending AI/ML repositories from GitHub."""

    async def fetch(self, max_results: int = 20) -> list[dict]:
        resources: list[dict] = []

        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            for topic in TOPICS:
                if len(resources) >= max_results:
                    break

                try:
                    url = f"{GITHUB_TRENDING_URL}/{topic}?since=weekly"
                    resp = await client.get(url)
                    resp.raise_for_status()

                    soup = BeautifulSoup(resp.text, "lxml")
                    articles = soup.select("article.Box-row")

                    for article in articles[:max_results - len(resources)]:
                        h2 = article.select_one("h2 a")
                        if not h2:
                            continue

                        repo_path = h2.get("href", "").strip("/")
                        if not repo_path:
                            continue

                        title = repo_path.replace("/", " / ")
                        repo_url = f"https://github.com/{repo_path}"

                        desc_tag = article.select_one("p")
                        description = desc_tag.get_text(strip=True) if desc_tag else ""

                        # Try to get stars count
                        stars = 0
                        star_link = article.select_one("a[href$='/stargazers']")
                        if star_link:
                            star_text = star_link.get_text(strip=True).replace(",", "")
                            try:
                                stars = int(star_text)
                            except ValueError:
                                pass

                        resources.append({
                            "title": title,
                            "url": repo_url,
                            "source": "github",
                            "resource_type": "tool",
                            "description": description,
                            "stars": stars,
                        })

                except Exception as e:
                    logger.warning("GitHub trending error for topic %s: %s", topic, e)

        logger.info("GitHub Trending: fetched %d repos", len(resources))
        return resources
