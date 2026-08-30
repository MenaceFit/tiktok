"""Provider-agnostic interface for TikTok data.

Every data source (mock generator, Apify actor, a future official API
partner) implements this same interface and returns these same normalized
records, so the rest of the application never depends on a specific
scraper or vendor. Swap providers via TIKTOK_PROVIDER in .env — nothing
else changes.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class CreatorRecord(BaseModel):
    creator_id: str
    username: str
    display_name: Optional[str] = None
    followers: int = 0
    following: int = 0
    likes_total: int = 0
    videos_count: int = 0
    verified: bool = False
    bio: Optional[str] = None
    region: Optional[str] = None
    account_created_at: Optional[datetime] = None
    source: str


class VideoRecord(BaseModel):
    video_id: str
    creator_id: str
    caption: Optional[str] = None
    hook_text: Optional[str] = None
    hashtags: list[str] = Field(default_factory=list)
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    duration_seconds: float = 0.0
    posted_at: datetime
    url: Optional[str] = None
    music_name: Optional[str] = None
    language: Optional[str] = None
    region: Optional[str] = None
    source: str
    # Ground-truth labels are only ever populated by providers that can
    # observe them directly (e.g. a synthetic generator). Real-world
    # providers leave these None and the analytics layer classifies them.
    true_format: Optional[str] = None
    true_hook_type: Optional[str] = None


class HashtagRecord(BaseModel):
    tag: str
    videos_count: Optional[int] = None
    views_total: Optional[int] = None
    source: str = "unknown"


class ProviderError(RuntimeError):
    """Raised for provider-level failures (auth, quota, transport)."""


class TikTokDataProvider(ABC):
    """Abstract interface every TikTok data provider must implement."""

    name: str = "base"

    @abstractmethod
    def search_videos(self, query: str, limit: int = 50) -> list[VideoRecord]:
        """Find videos matching a keyword/topic query."""

    @abstractmethod
    def search_hashtags(self, query: str, limit: int = 20) -> list[HashtagRecord]:
        """Find hashtags related to a query, with basic volume stats."""

    @abstractmethod
    def search_creators(self, query: str, limit: int = 50) -> list[CreatorRecord]:
        """Find creators active in a topic/keyword/hashtag area."""

    @abstractmethod
    def get_creator(self, username: str) -> Optional[CreatorRecord]:
        """Fetch a single creator's public profile stats."""

    @abstractmethod
    def get_creator_videos(self, username: str, limit: int = 100) -> list[VideoRecord]:
        """Fetch a creator's recent public videos."""

    @abstractmethod
    def get_video(self, video_id: str) -> Optional[VideoRecord]:
        """Fetch a single video's public stats."""

    @abstractmethod
    def get_trending_data(self, category: Optional[str] = None, limit: int = 50) -> list[VideoRecord]:
        """Fetch currently-trending videos, optionally scoped to a category."""
