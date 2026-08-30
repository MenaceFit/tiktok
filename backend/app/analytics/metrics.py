"""Per-video and per-creator ratio metrics.

The single formula the whole product is built around is `viral_multiple`
(views / followers): a video that earns many multiples of its creator's
own audience is a far stronger niche signal than a video with more raw
views but a small multiple.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional


def safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
    return numerator / denominator if denominator else default


def viral_multiple(views: float, followers: float) -> float:
    """views / followers. Also exposed as `views_per_follower` (spec uses both names)."""
    return safe_div(views, max(followers, 1))


views_per_follower = viral_multiple


def likes_per_follower(likes: float, followers: float) -> float:
    return safe_div(likes, max(followers, 1))


def comments_per_follower(comments: float, followers: float) -> float:
    return safe_div(comments, max(followers, 1))


def shares_per_follower(shares: float, followers: float) -> float:
    return safe_div(shares, max(followers, 1))


def engagement_rate(likes: float, comments: float, shares: float, views: float) -> float:
    """(likes + comments + shares) / views — standard view-based engagement rate."""
    return safe_div(likes + comments + shares, views)


def engagement_rate_on_followers(likes: float, comments: float, shares: float, followers: float) -> float:
    return safe_div(likes + comments + shares, max(followers, 1))


def likes_per_view(likes: float, views: float) -> float:
    return safe_div(likes, views)


def comments_per_view(comments: float, views: float) -> float:
    return safe_div(comments, views)


def shares_per_view(shares: float, views: float) -> float:
    return safe_div(shares, views)


def age_in_days(posted_at: datetime, now: Optional[datetime] = None) -> float:
    now = now or datetime.now(timezone.utc)
    if posted_at.tzinfo is None:
        posted_at = posted_at.replace(tzinfo=timezone.utc)
    delta_days = (now - posted_at).total_seconds() / 86400
    return max(delta_days, 1 / 24)  # floor at 1 hour so views_per_day never spikes to infinity


def views_per_day(views: float, posted_at: datetime, now: Optional[datetime] = None) -> float:
    return safe_div(views, age_in_days(posted_at, now))


DEFAULT_VELOCITY_THRESHOLDS = {"mega_viral": 300_000, "viral": 50_000, "fast": 10_000, "rising": 1_000}


def velocity_category(views_per_day_value: float, thresholds: Optional[dict] = None) -> str:
    t = thresholds or DEFAULT_VELOCITY_THRESHOLDS
    if views_per_day_value >= t["mega_viral"]:
        return "MEGA_VIRAL"
    if views_per_day_value >= t["viral"]:
        return "VIRAL"
    if views_per_day_value >= t["fast"]:
        return "FAST"
    if views_per_day_value >= t["rising"]:
        return "RISING"
    return "STEADY"


DEFAULT_DURATION_BUCKETS = [(0, 15), (15, 30), (30, 60), (60, 90), (90, 180), (180, None)]


def duration_bucket(duration_seconds: float, buckets: Optional[list] = None) -> str:
    for lo, hi in (buckets or DEFAULT_DURATION_BUCKETS):
        if duration_seconds >= lo and (hi is None or duration_seconds < hi):
            return f"{lo}-{hi if hi is not None else '+'}"
    return "unknown"
