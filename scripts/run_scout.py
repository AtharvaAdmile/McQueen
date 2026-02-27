#!/usr/bin/env python3
"""CLI runner — manually execute the Scout agent to discover resources."""

from __future__ import annotations

import argparse
import asyncio
import sys

sys.path.insert(0, "/app")


async def main(sources: list[str], max_results: int):
    from app.agents.scout import ScoutAgent
    from app.database import async_session_factory
    from app.services.resource_service import ResourceService

    print(f"🔍 Running Scout agent…")
    print(f"   Sources: {', '.join(sources)}")
    print(f"   Max results per source: {max_results}\n")

    agent = ScoutAgent(sources=sources, max_results=max_results)
    discovered = await agent.run()

    print(f"\n📦 Discovered {len(discovered)} resources. Saving to database…\n")

    inserted = 0
    async with async_session_factory() as db:
        service = ResourceService(db)
        for item in discovered:
            try:
                resource = await service.upsert_resource(item)
                if resource.id:
                    inserted += 1
                    print(f"  ✅ {item['title'][:60]}…")
            except Exception as e:
                print(f"  ❌ Error: {item.get('title', 'unknown')}: {e}")
        await db.commit()

    print(f"\n🎉 Done! Inserted {inserted} new resources.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the McQueen Scout agent")
    parser.add_argument(
        "--sources",
        nargs="+",
        default=["arxiv", "github", "huggingface", "producthunt", "rss"],
        help="Sources to scout (default: all)",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=20,
        help="Max results per source (default: 20)",
    )
    args = parser.parse_args()
    asyncio.run(main(args.sources, args.max_results))
