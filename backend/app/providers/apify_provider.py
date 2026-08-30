"""Apify-backed TikTok data provider.

Uses Apify's public REST API (https://docs.apify.com/api/v2) to run a
TikTok scraper Actor and read back its dataset — a ToS-compliant,
maintained third-party access path, instead of a hand-rolled scraper
embedded in this codebase. The default actor id (clockworks/tiktok-scraper)
is a commonly used public actor; swap APIFY_TIKTOK_SCRAPER_ACTOR_ID for
any compatible actor without touching the rest of the app.

Field mapping is defensive: different actors/versions name fields
differently, so every read tries a short list of likely keys and skips
(with a logged warning) any item it cannot confidently normalize, rather
than guessing at data that was not actually returned.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from app.config import get_settings
from app.providers.base import CreatorRecord, HashtagRecord, ProviderError, TikTokDataProvider, VideoRecord
from app.providers.rate_limit import RateLimiter, build_retry_decorator

logger = logging.getLogger("viral_niches.providers.apify")


def _actor_path(actor_id: str) -> str:
    return actor_id.replace("/", "~")


def _first(item: dict, *keys: str, default: Any = None) -> Any:
    for key in keys:
        if key in item and item[key] is not None:
            return item[key]
    return default


def _parse_datetime(item: dict) -> datetime:
    iso = _first(item, "createTimeISO", "createdAtISO")
    if iso:
        try:
            return datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        except ValueError:
            pass
    epoch = _first(item, "createTime", "createdAt")
    if epoch:
        try:
            return datetime.fromtimestamp(float(epoch), tz=timezone.utc)
        except (ValueError, OSError):
            pass
    return datetime.now(timezone.utc)


class ApifyTikTokProvider(TikTokDataProvider):
    name = "apify"

    def __init__(self):
        settings = get_settings()
        if not settings.apify_api_token:
            raise ProviderError(
                "APIFY_API_TOKEN is not set. Add it to .env, or set TIKTOK_PROVIDER=mock to use "
                "the built-in synthetic provider instead."
            )
        self.token = settings.apify_api_token
        self.actor_id = settings.apify_tiktok_scraper_actor_id
        self.base_url = settings.apify_base_url.rstrip("/")
        self._client = httpx.Client(timeout=120.0)
        self._limiter = RateLimiter(settings.provider_requests_per_minute)

    def close(self) -> None:
        self._client.close()

    @build_retry_decorator()
    def _run_actor(self, actor_input: dict) -> list[dict]:
        self._limiter.acquire()
        url = f"{self.base_url}/acts/{_actor_path(self.actor_id)}/run-sync-get-dataset-items"
        try:
            response = self._client.post(url, params={"token": self.token}, json=actor_input)
        except httpx.HTTPError as exc:
            raise ProviderError(f"Apify request failed: {exc}") from exc
        if response.status_code >= 400:
            raise ProviderError(f"Apify actor run failed ({response.status_code}): {response.text[:500]}")
        try:
            data = response.json()
        except ValueError as exc:
            raise ProviderError(f"Apify returned non-JSON response: {exc}") from exc
        return data if isinstance(data, list) else []

    def _normalize_video(self, item: dict) -> Optional[VideoRecord]:
        video_id = _first(item, "id", "videoId", "webVideoUrl")
        author = item.get("authorMeta") or {}
        creator_id = _first(author, "id", "secUid") or _first(item, "authorId")
        username = _first(author, "name", "uniqueId") or _first(item, "authorName")
        if not video_id or not creator_id or not username:
            logger.warning("Skipping Apify item missing id/author fields: keys=%s", list(item.keys()))
            return None

        hashtags_raw = item.get("hashtags") or []
        hashtags = [f"#{h['name']}" if isinstance(h, dict) and "name" in h else f"#{h}" for h in hashtags_raw]
        music = item.get("musicMeta") or {}
        video_meta = item.get("videoMeta") or {}

        return VideoRecord(
            video_id=str(video_id),
            creator_id=f"apify:{creator_id}",
            caption=_first(item, "text", "desc"),
            hashtags=hashtags,
            views=int(_first(item, "playCount", "views", default=0) or 0),
            likes=int(_first(item, "diggCount", "likes", default=0) or 0),
            comments=int(_first(item, "commentCount", "comments", default=0) or 0),
            shares=int(_first(item, "shareCount", "shares", default=0) or 0),
            duration_seconds=float(_first(video_meta, "duration", default=0) or _first(item, "duration", default=0) or 0),
            posted_at=_parse_datetime(item),
            url=_first(item, "webVideoUrl", "url"),
            music_name=_first(music, "musicName") or _first(item, "musicName"),
            language=_first(item, "textLanguage", "language"),
            region=_first(author, "region") or _first(item, "region"),
            source="apify",
        )

    def _normalize_creator(self, author: dict) -> Optional[CreatorRecord]:
        creator_id = _first(author, "id", "secUid")
        username = _first(author, "name", "uniqueId")
        if not creator_id or not username:
            return None
        return CreatorRecord(
            creator_id=f"apify:{creator_id}",
            username=str(username),
            display_name=_first(author, "nickName", "nickname"),
            followers=int(_first(author, "fans", "followerCount", default=0) or 0),
            following=int(_first(author, "following", default=0) or 0),
            likes_total=int(_first(author, "heart", "heartCount", default=0) or 0),
            videos_count=int(_first(author, "video", "videoCount", default=0) or 0),
            verified=bool(_first(author, "verified", default=False)),
            bio=_first(author, "signature"),
            region=_first(author, "region"),
            source="apify",
        )

    def search_videos(self, query: str, limit: int = 50) -> list[VideoRecord]:
        items = self._run_actor({"searchQueries": [query], "resultsPerPage": limit, "shouldDownloadVideos": False})
        return [v for v in (self._normalize_video(i) for i in items[:limit]) if v]

    def search_hashtags(self, query: str, limit: int = 20) -> list[HashtagRecord]:
        tag = query.lstrip("#")
        items = self._run_actor({"hashtags": [tag], "resultsPerPage": max(limit * 5, 50)})
        videos = [v for v in (self._normalize_video(i) for i in items) if v]
        views_total = sum(v.views for v in videos)
        return [HashtagRecord(tag=f"#{tag}", videos_count=len(videos), views_total=views_total, source="apify")]

    def search_creators(self, query: str, limit: int = 50) -> list[CreatorRecord]:
        items = self._run_actor({"searchQueries": [query], "resultsPerPage": max(limit * 3, 50)})
        seen: dict[str, CreatorRecord] = {}
        for item in items:
            author = item.get("authorMeta") or {}
            creator = self._normalize_creator(author)
            if creator:
                seen[creator.creator_id] = creator
            if len(seen) >= limit:
                break
        return list(seen.values())[:limit]

    def get_creator(self, username: str) -> Optional[CreatorRecord]:
        items = self._run_actor({"profiles": [username], "resultsPerPage": 1})
        for item in items:
            creator = self._normalize_creator(item.get("authorMeta") or {})
            if creator:
                return creator
        return None

    def get_creator_videos(self, username: str, limit: int = 100) -> list[VideoRecord]:
        items = self._run_actor({"profiles": [username], "resultsPerPage": limit})
        return [v for v in (self._normalize_video(i) for i in items[:limit]) if v]

    def get_video(self, video_id: str) -> Optional[VideoRecord]:
        target = video_id if video_id.startswith("http") else None
        if not target:
            raise ProviderError(
                "ApifyTikTokProvider.get_video requires a full video URL (the underlying actor cannot "
                "resolve a bare numeric id without the author's username)."
            )
        items = self._run_actor({"postURLs": [target], "resultsPerPage": 1})
        for item in items:
            video = self._normalize_video(item)
            if video:
                return video
        return None

    def get_trending_data(self, category: Optional[str] = None, limit: int = 50) -> list[VideoRecord]:
        query = category or "fyp"
        items = self._run_actor({"searchQueries": [query], "resultsPerPage": limit})
        return [v for v in (self._normalize_video(i) for i in items[:limit]) if v]
