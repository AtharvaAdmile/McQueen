"""Celery application configuration."""

from __future__ import annotations

from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery_app = Celery(
    "mcqueen",
    broker=settings.celery_broker_url,
    backend=settings.redis_url,
    include=[
        "app.tasks.scrape_tasks",
        "app.tasks.analysis_tasks",
        "app.tasks.strategy_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

# ── Periodic beat schedule ────────────────────────────────────
celery_app.conf.beat_schedule = {
    "scout-every-n-hours": {
        "task": "app.tasks.scrape_tasks.run_scout_task",
        "schedule": crontab(minute=0, hour=f"*/{settings.scrape_interval_hours}"),
        "args": [["arxiv", "github", "huggingface", "producthunt", "rss"], 30],
    },
    "analyze-new-resources": {
        "task": "app.tasks.analysis_tasks.run_analysis_task",
        "schedule": crontab(minute=30, hour=f"*/{settings.scrape_interval_hours}"),
        "args": [[]],  # empty list = all new resources
    },
    "weekly-content-strategy": {
        "task": "app.tasks.strategy_tasks.run_strategy_task",
        "schedule": crontab(minute=0, hour=9, day_of_week="monday"),
        "args": [7],  # look back 7 days
    },
}
