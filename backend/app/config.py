"""Application settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration sourced from env / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Database ──────────────────────────────────────────────
    database_url: str = "postgresql+asyncpg://user:pass@db:5432/research_hub"

    # ── Redis ─────────────────────────────────────────────────
    redis_url: str = "redis://redis:6379/0"
    celery_broker_url: str = "redis://redis:6379/1"

    # ── NVIDIA NIM API ────────────────────────────────────────
    nvidia_api_key: str = ""
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    primary_model: str = "moonshotai/kimi-k2.5"
    fallback_model: str = "z-ai/glm-4.7"
    analysis_model: str = "deepseek-ai/deepseek-r1"
    content_model: str = "meta/llama-3.3-70b-instruct"
    llm_cache_ttl_seconds: int = 3600
    llm_max_concurrent: int = 5

    # ── Scraping ──────────────────────────────────────────────
    scrape_interval_hours: int = 6

    # ── App ───────────────────────────────────────────────────
    app_env: str = "development"
    log_level: str = "INFO"
    backend_cors_origins: List[str] = Field(
        default=["http://localhost:5173", "http://localhost:80", "http://localhost"]
    )

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
