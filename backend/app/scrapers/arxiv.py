"""ArXiv scraper — fetches recent AI/ML papers via the arXiv API."""

from __future__ import annotations

import logging
from datetime import datetime
from xml.etree import ElementTree

import httpx

logger = logging.getLogger(__name__)

ARXIV_API_URL = "http://export.arxiv.org/api/query"
ARXIV_CATEGORIES = ["cs.AI", "cs.LG", "cs.CL", "cs.CV", "stat.ML"]
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}


class ArxivScraper:
    """Fetch latest AI/ML papers from arXiv."""

    async def fetch(self, max_results: int = 20) -> list[dict]:
        categories = " OR ".join(f"cat:{c}" for c in ARXIV_CATEGORIES)
        params = {
            "search_query": categories,
            "start": 0,
            "max_results": max_results,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(ARXIV_API_URL, params=params)
            resp.raise_for_status()

        root = ElementTree.fromstring(resp.text)
        entries = root.findall("atom:entry", ATOM_NS)

        resources = []
        for entry in entries:
            title = entry.findtext("atom:title", "", ATOM_NS).strip().replace("\n", " ")
            summary = entry.findtext("atom:summary", "", ATOM_NS).strip().replace("\n", " ")
            link = entry.findtext("atom:id", "", ATOM_NS)
            published = entry.findtext("atom:published", "", ATOM_NS)

            authors = [
                a.findtext("atom:name", "", ATOM_NS)
                for a in entry.findall("atom:author", ATOM_NS)
            ]

            resources.append({
                "title": title,
                "url": link,
                "source": "arxiv",
                "resource_type": "paper",
                "description": summary[:1000],
                "raw_content": summary,
                "authors": ", ".join(authors[:5]),
                "published_date": datetime.fromisoformat(published.replace("Z", "+00:00")) if published else None,
            })

        logger.info("arXiv: fetched %d papers", len(resources))
        return resources
