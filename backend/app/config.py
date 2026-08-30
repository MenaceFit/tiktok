"""Application settings and static taxonomy/config loading.

Runtime secrets and tunables come from the environment (.env). Niche
taxonomy, scoring weights and thresholds live in config.yaml at the repo
root so they can be edited without touching code.
"""
from __future__ import annotations

import functools
from pathlib import Path
from typing import Any, Optional

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(REPO_ROOT / ".env"), extra="ignore")

    app_env: str = "local"
    log_level: str = "INFO"
    secret_key: str = "change-me-to-a-random-value"

    database_url: str = f"sqlite:///{REPO_ROOT / 'data' / 'viral_niches.db'}"

    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 21600
    celery_task_always_eager: bool = True

    tiktok_provider: str = "mock"
    apify_api_token: str = ""
    apify_tiktok_scraper_actor_id: str = "clockworks/tiktok-scraper"
    apify_base_url: str = "https://api.apify.com/v2"

    min_followers: int = 10_000
    max_followers: int = 50_000
    min_views: int = 100_000
    viral_threshold: int = 1_000_000
    data_lookback_days: int = 90
    max_creators_per_niche: int = 500
    max_videos_per_creator: int = 100

    provider_max_concurrency: int = 5
    provider_requests_per_minute: int = 60
    provider_max_retries: int = 4
    provider_backoff_base_seconds: float = 2.0

    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-5"

    config_yaml_path: Optional[str] = None


@functools.lru_cache
def get_settings() -> Settings:
    return Settings()


@functools.lru_cache
def get_taxonomy() -> dict[str, Any]:
    """Load config.yaml (niche taxonomy, buckets, thresholds, weights)."""
    settings = get_settings()
    path = Path(settings.config_yaml_path) if settings.config_yaml_path else REPO_ROOT / "config.yaml"
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def follower_bucket(followers: int) -> str:
    buckets = get_taxonomy()["follower_buckets"]
    for name, bounds in buckets.items():
        lo = bounds.get("min", 0) or 0
        hi = bounds.get("max")
        if followers >= lo and (hi is None or followers < hi):
            return name
    return "UNKNOWN"
