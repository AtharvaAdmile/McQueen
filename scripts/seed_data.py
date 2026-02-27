#!/usr/bin/env python3
"""Seed the database with sample AI/ML resources for development."""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timedelta

# Ensure the app package is importable
sys.path.insert(0, "/app")

SAMPLE_RESOURCES = [
    {
        "title": "Attention Is All You Need — Transformer Architecture",
        "url": "https://arxiv.org/abs/1706.03762",
        "source": "arxiv",
        "resource_type": "paper",
        "description": "The foundational paper introducing the Transformer architecture, which revolutionized NLP and became the basis for models like GPT, BERT, and beyond.",
        "authors": "Vaswani et al.",
        "published_date": datetime(2017, 6, 12),
        "tags": ["transformers", "NLP", "attention"],
    },
    {
        "title": "LangChain — Build LLM-powered applications",
        "url": "https://github.com/langchain-ai/langchain",
        "source": "github",
        "resource_type": "framework",
        "description": "A framework for developing applications powered by language models, enabling chaining of LLM calls, tool use, and retrieval augmented generation.",
        "stars": 78000,
        "tags": ["LLM", "RAG", "agents"],
    },
    {
        "title": "meta-llama/Llama-3.3-70B-Instruct",
        "url": "https://huggingface.co/meta-llama/Llama-3.3-70B-Instruct",
        "source": "huggingface",
        "resource_type": "model",
        "description": "Meta's open-weight 70B instruction-tuned LLM optimized for dialogue, reasoning, and code generation tasks.",
        "stars": 5200,
        "tags": ["LLM", "open-weights", "instruction-tuning"],
    },
    {
        "title": "The Pile — Large-Scale Open-Source Language Modeling Dataset",
        "url": "https://pile.eleuther.ai/",
        "source": "huggingface",
        "resource_type": "dataset",
        "description": "An 825 GiB diverse, open-source language modeling dataset combining 22 smaller high-quality datasets.",
        "tags": ["dataset", "NLP", "pretraining"],
    },
    {
        "title": "Cursor — The AI Code Editor",
        "url": "https://www.cursor.com/",
        "source": "producthunt",
        "resource_type": "tool",
        "description": "An AI-native code editor built on VS Code with deep integration for LLM-assisted coding, autocomplete, and codebase understanding.",
        "tags": ["code-editor", "AI-tools", "developer-tools"],
    },
    {
        "title": "State of AI Report 2024",
        "url": "https://www.stateof.ai/2024-report",
        "source": "rss",
        "resource_type": "article",
        "description": "Annual comprehensive analysis covering breakthroughs in AI research, industry adoption, geopolitics, safety, and future predictions.",
        "authors": "Nathan Benaich, Ian Hogarth",
        "tags": ["industry-report", "AI-trends", "analysis"],
    },
]


async def main():
    from app.database import async_session_factory
    from app.models.resource import Resource
    from app.models.tag import Tag
    from sqlalchemy import select

    print("🌱 Seeding database with sample resources…\n")

    async with async_session_factory() as db:
        for i, data in enumerate(SAMPLE_RESOURCES):
            tag_names = data.pop("tags", [])

            # Skip if URL exists
            existing = await db.execute(select(Resource).where(Resource.url == data["url"]))
            if existing.scalar_one_or_none():
                print(f"  ⏭  Skipping (exists): {data['title']}")
                continue

            resource = Resource(**data)

            for tag_name in tag_names:
                result = await db.execute(select(Tag).where(Tag.name == tag_name))
                tag = result.scalar_one_or_none()
                if not tag:
                    tag = Tag(name=tag_name, category="topic")
                    db.add(tag)
                resource.tags.append(tag)

            db.add(resource)
            print(f"  ✅ Inserted: {data['title']}")

        await db.commit()

    print(f"\n🎉 Done! Seeded {len(SAMPLE_RESOURCES)} resources.")


if __name__ == "__main__":
    asyncio.run(main())
