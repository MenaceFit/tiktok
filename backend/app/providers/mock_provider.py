"""Deterministic synthetic TikTok data provider.

Ships as the default provider (TIKTOK_PROVIDER=mock) so the entire
pipeline — ingestion, statistics, scoring, API, dashboard — runs and can
be tested with zero external credentials and zero network calls.

This is a *statistically plausible synthetic generator*, not real TikTok
data: every record has source="mock" and every report built from it is
labeled accordingly. It deliberately encodes the phenomena the product
exists to detect (a long tail of small accounts, a minority of "hidden
winner" creators whose views far outstrip their followers, occasional
single-video outliers, and format/hook patterns), so the analytics layer
downstream has real, reproducible signal to find rather than a fake
"success" hardcoded in.

Swap TIKTOK_PROVIDER=apify (or a future provider) to replace this with
real data — nothing outside app/providers changes.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional

import numpy as np

from app.config import get_settings, get_taxonomy
from app.providers.base import CreatorRecord, HashtagRecord, TikTokDataProvider, VideoRecord
from app.taxonomy import NicheContext, resolve_niche_context

FORMATS = [
    "facecam", "slideshow", "before_after", "tutorial", "storytelling", "reaction",
    "ranking", "listicle", "screen_recording", "montage", "interview", "podcast_clip",
    "transformation", "product_showcase", "text_only", "voice_over",
]

HOOKS = [
    "question", "contradiction", "curiosity_gap", "transformation", "shocking_statement",
    "list", "before_after", "story", "controversy", "educational", "challenge", "comparison",
]

HOOK_TEMPLATES: dict[str, list[str]] = {
    "question": ["Why does nobody talk about {topic}?", "What if {topic} was easier than you think?", "Are you making this {topic} mistake?"],
    "contradiction": ["Everyone is wrong about {topic}.", "Stop doing {topic} the way you were taught.", "The {topic} advice you've heard is backwards."],
    "curiosity_gap": ["The {topic} secret nobody tells you.", "I wish I knew this about {topic} sooner.", "Watch what happens when you fix {topic}."],
    "transformation": ["My {topic} transformation in 90 days.", "From zero to hero: my {topic} glow up.", "Before vs after: my {topic} results."],
    "shocking_statement": ["This {topic} habit is ruining you.", "Nobody warned me {topic} could do this.", "The truth about {topic} shocked me."],
    "list": ["5 things ruining your {topic}.", "3 {topic} tips that actually work.", "7 {topic} mistakes to stop today."],
    "before_after": ["Before and after: 30 days of {topic}.", "My {topic} before/after went viral.", "Watch my {topic} before/after."],
    "story": ["POV: you finally fix your {topic}.", "Story time: how I fixed my {topic}.", "So this happened with my {topic}..."],
    "controversy": ["Unpopular opinion about {topic}.", "This {topic} take might get me cancelled.", "Debate: is {topic} overrated?"],
    "educational": ["How to actually improve your {topic}.", "A beginner's guide to {topic}.", "Everything you need to know about {topic}."],
    "challenge": ["Day 1 of fixing my {topic}.", "30-day {topic} challenge, day 7.", "I tried a {topic} challenge for a week."],
    "comparison": ["{topic} routine: cheap vs expensive.", "Comparing two {topic} methods.", "{topic}: option A vs option B."],
}

FORMAT_BODY: dict[str, str] = {
    "facecam": "Talking straight to camera about {topic}, quick tips and reactions.",
    "slideshow": "Photo slideshow breaking down {topic} step by step.",
    "before_after": "Side by side before/after showing {topic} progress.",
    "tutorial": "Step-by-step tutorial on {topic}.",
    "storytelling": "Personal story about my {topic} journey.",
    "reaction": "Reacting to a {topic} video and giving my take.",
    "ranking": "Ranking the best {topic} options from worst to best.",
    "listicle": "Quick list of {topic} tips, one after another.",
    "screen_recording": "Screen recording showing how I handle {topic}.",
    "montage": "Fast montage of {topic} clips set to music.",
    "interview": "Interview clip discussing {topic}.",
    "podcast_clip": "Clip from a podcast talking about {topic}.",
    "transformation": "Documenting a {topic} transformation over time.",
    "product_showcase": "Showcasing products that help with {topic}.",
    "text_only": "On-screen text explaining {topic}, no talking.",
    "voice_over": "Voice-over explaining {topic} over b-roll footage.",
}

FORMAT_DURATION_RANGE: dict[str, tuple[float, float]] = {
    "facecam": (20, 60), "slideshow": (15, 45), "before_after": (20, 45), "tutorial": (30, 90),
    "storytelling": (30, 90), "reaction": (20, 60), "ranking": (30, 75), "listicle": (20, 45),
    "screen_recording": (30, 90), "montage": (15, 40), "interview": (45, 150), "podcast_clip": (60, 180),
    "transformation": (20, 50), "product_showcase": (15, 40), "text_only": (10, 25), "voice_over": (25, 70),
}

CTA_OPTIONS = ["Follow for part 2", "Save this for later", "Comment your results", "Follow for more {topic} tips", ""]
GENERIC_HASHTAGS = ["#fyp", "#viral", "#foryou", "#trending", "#tiktok"]
MUSIC_POOL = ["original sound", "trending sound - remix", "viral audio", "original sound - creator", "popular beat"]
REGIONS = ["US", "GB", "CA", "AU", "FR", "DE", "BR"]
ADJECTIVES = ["real", "the", "its", "daily", "official", "just", "your"]

BUCKET_ORDER = ["MICRO", "SMALL", "MEDIUM", "LARGE", "HUGE"]
BUCKET_WEIGHTS = [0.32, 0.30, 0.22, 0.11, 0.05]
BASE_MULTIPLE_BY_BUCKET = {"MICRO": 1.2, "SMALL": 0.9, "MEDIUM": 0.5, "LARGE": 0.25, "HUGE": 0.12}
HIDDEN_WINNER_PROB = {"MICRO": 0.05, "SMALL": 0.08, "MEDIUM": 0.03, "LARGE": 0.01, "HUGE": 0.0}


def _stable_seed(text: str) -> int:
    return int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _random_username(rng: np.random.Generator, niche: NicheContext, idx: int) -> str:
    base = "".join(ch for ch in (niche.keywords[0] if niche.keywords else niche.key).lower() if ch.isalnum())[:10] or niche.key[:10]
    adj = str(rng.choice(ADJECTIVES))
    num = int(rng.integers(1, 999))
    return f"{adj}{base}{idx}{num}"


def _generate_video(
    rng: np.random.Generator, creator_id: str, niche: NicheContext, v_idx: int, lookback_days: int,
    followers: int, virality_factor: float, likes_rate: float, comments_rate: float, shares_rate: float,
) -> VideoRecord:
    fmt = str(rng.choice(FORMATS))
    hook = str(rng.choice(HOOKS))
    topic = str(rng.choice(niche.keywords)) if niche.keywords else niche.label
    hook_line = str(rng.choice(HOOK_TEMPLATES[hook])).format(topic=topic)
    body = FORMAT_BODY[fmt].format(topic=topic)
    cta_template = str(rng.choice(CTA_OPTIONS))
    cta_text = cta_template.format(topic=topic) if cta_template else ""

    tag_pool = niche.hashtags or [f"#{niche.key}"]
    n_tags = min(len(tag_pool), int(rng.integers(2, 5)))
    tags = [str(t) for t in rng.choice(tag_pool, size=n_tags, replace=False)] if n_tags > 0 else []
    tags += [str(t) for t in rng.choice(GENERIC_HASHTAGS, size=2, replace=False)]

    caption = " ".join([p for p in [hook_line, body, cta_text] if p]) + " " + " ".join(tags)

    lo_d, hi_d = FORMAT_DURATION_RANGE[fmt]
    duration = float(rng.uniform(lo_d, hi_d))

    age_days = float(rng.uniform(0.1, max(lookback_days, 1)))
    posted_at = _utcnow() - timedelta(days=age_days)

    per_video_noise = float(rng.lognormal(0.0, 0.8))
    breakout = 1.0
    if rng.random() < 0.03:
        breakout = float(rng.uniform(8, 40))
    views = max(30, int(followers * virality_factor * per_video_noise * breakout))

    likes = max(0, int(views * likes_rate * float(rng.uniform(0.8, 1.2))))
    comments = max(0, int(views * comments_rate * float(rng.uniform(0.8, 1.2))))
    shares = max(0, int(views * shares_rate * float(rng.uniform(0.8, 1.2)) * (breakout ** 0.5)))

    video_id = f"{creator_id}:{v_idx:04d}"  # creator_id already carries the "mock:" prefix
    username = creator_id.split(":")[-1]
    return VideoRecord(
        video_id=video_id,
        creator_id=creator_id,
        caption=caption,
        hook_text=hook_line,
        hashtags=tags,
        views=views,
        likes=likes,
        comments=comments,
        shares=shares,
        duration_seconds=round(duration, 1),
        posted_at=posted_at,
        url=f"https://www.tiktok.com/@{username}/video/{v_idx}",
        music_name=str(rng.choice(MUSIC_POOL)),
        language="en",
        region=None,
        source="mock",
        true_format=fmt,
        true_hook_type=hook,
    )


def _generate_creator_with_videos(
    rng: np.random.Generator, niche: NicheContext, idx: int, bucket: str,
    max_videos_per_creator: int, lookback_days: int,
) -> tuple[CreatorRecord, list[VideoRecord]]:
    bounds = get_taxonomy()["follower_buckets"][bucket]
    lo = max(bounds.get("min") or 0, 50)
    hi = bounds.get("max") or lo * 40
    followers = int(np.exp(rng.uniform(np.log(lo), np.log(max(hi, lo * 1.5)))))

    hidden_prob = HIDDEN_WINNER_PROB.get(bucket, 0.0)
    is_hidden_winner_seed = rng.random() < hidden_prob
    virality_factor = BASE_MULTIPLE_BY_BUCKET[bucket] * float(rng.lognormal(0.0, 0.5))
    if is_hidden_winner_seed:
        virality_factor *= float(rng.uniform(6, 20))

    likes_rate = float(rng.uniform(0.03, 0.12))
    comments_rate = float(rng.uniform(0.002, 0.02))
    shares_rate = float(rng.uniform(0.001, 0.03))

    username = _random_username(rng, niche, idx)
    creator_id = f"mock:{niche.key}:{idx:05d}"
    n_videos = max(1, int(rng.integers(15, max(max_videos_per_creator, 16))))
    account_age_days = int(rng.integers(100, 1500))
    account_created_at = _utcnow() - timedelta(days=account_age_days)
    region = str(rng.choice(REGIONS)) if rng.random() > 0.4 else None

    videos = [
        _generate_video(rng, creator_id, niche, v_idx, lookback_days, followers, virality_factor,
                         likes_rate, comments_rate, shares_rate)
        for v_idx in range(n_videos)
    ]

    videos_count_total = n_videos + int(rng.integers(0, 40))
    likes_total = int(followers * rng.uniform(3, 15))
    creator = CreatorRecord(
        creator_id=creator_id,
        username=username,
        display_name=username.replace(".", " ").title(),
        followers=followers,
        following=int(rng.integers(50, 2000)),
        likes_total=likes_total,
        videos_count=videos_count_total,
        verified=bool(bucket == "HUGE" and rng.random() < 0.15),
        bio=f"{niche.label} content | daily posts",
        region=region,
        account_created_at=account_created_at,
        source="mock",
    )
    return creator, videos


_POPULATION_CACHE: dict[str, list[tuple[CreatorRecord, list[VideoRecord]]]] = {}
_USERNAME_INDEX: dict[str, tuple[CreatorRecord, list[VideoRecord]]] = {}
_VIDEO_INDEX: dict[str, VideoRecord] = {}


def generate_population(
    niche: NicheContext, n_creators: int, max_videos_per_creator: int, lookback_days: int,
) -> list[tuple[CreatorRecord, list[VideoRecord]]]:
    """Generate (or fetch from the in-process cache) a synthetic creator
    population for a niche. Caching keeps repeated calls for the same
    niche+params deterministic and avoids redoing the generation work,
    mirroring the "never re-scrape unnecessarily" principle for real
    providers.
    """
    cache_key = f"{niche.key}:{n_creators}:{max_videos_per_creator}:{lookback_days}"
    if cache_key in _POPULATION_CACHE:
        return _POPULATION_CACHE[cache_key]

    rng = np.random.default_rng(_stable_seed(cache_key))
    weights = np.array(BUCKET_WEIGHTS) / sum(BUCKET_WEIGHTS)
    bucket_choices = rng.choice(BUCKET_ORDER, size=n_creators, p=weights)

    population = []
    for i in range(n_creators):
        creator, videos = _generate_creator_with_videos(
            rng, niche, i, str(bucket_choices[i]), max_videos_per_creator, lookback_days
        )
        population.append((creator, videos))
        _USERNAME_INDEX[creator.username] = (creator, videos)
        for v in videos:
            _VIDEO_INDEX[v.video_id] = v

    _POPULATION_CACHE[cache_key] = population
    return population


class MockTikTokProvider(TikTokDataProvider):
    """Synthetic, deterministic, zero-credential default provider."""

    name = "mock"

    def __init__(self, n_creators: Optional[int] = None, max_videos_per_creator: Optional[int] = None):
        settings = get_settings()
        self.n_creators = n_creators or min(settings.max_creators_per_niche, 150)
        self.max_videos_per_creator = max_videos_per_creator or min(settings.max_videos_per_creator, 60)
        self.lookback_days = settings.data_lookback_days

    def _population(self, query: str) -> list[tuple[CreatorRecord, list[VideoRecord]]]:
        niche = resolve_niche_context(query)
        return generate_population(niche, self.n_creators, self.max_videos_per_creator, self.lookback_days)

    def search_videos(self, query: str, limit: int = 50) -> list[VideoRecord]:
        videos = [v for _, vids in self._population(query) for v in vids]
        videos.sort(key=lambda v: v.views, reverse=True)
        return videos[:limit]

    def search_hashtags(self, query: str, limit: int = 20) -> list[HashtagRecord]:
        counts: dict[str, list[int]] = {}
        for _, vids in self._population(query):
            for v in vids:
                for tag in v.hashtags:
                    counts.setdefault(tag, []).append(v.views)
        records = [
            HashtagRecord(tag=tag, videos_count=len(views), views_total=int(sum(views)), source="mock")
            for tag, views in counts.items()
        ]
        records.sort(key=lambda h: h.views_total or 0, reverse=True)
        return records[:limit]

    def search_creators(self, query: str, limit: int = 50) -> list[CreatorRecord]:
        creators = [c for c, _ in self._population(query)]
        creators.sort(key=lambda c: c.followers, reverse=True)
        return creators[:limit]

    def get_creator(self, username: str) -> Optional[CreatorRecord]:
        if username in _USERNAME_INDEX:
            return _USERNAME_INDEX[username][0]
        niche = resolve_niche_context(username)
        rng = np.random.default_rng(_stable_seed(f"solo:{username}"))
        creator, videos = _generate_creator_with_videos(
            rng, niche, 0, "SMALL", self.max_videos_per_creator, self.lookback_days
        )
        new_creator_id = f"mock:solo:{username}"
        creator = creator.model_copy(update={"username": username, "creator_id": new_creator_id})
        videos = [v.model_copy(update={"creator_id": new_creator_id}) for v in videos]
        _USERNAME_INDEX[username] = (creator, videos)
        for v in videos:
            _VIDEO_INDEX[v.video_id] = v
        return creator

    def get_creator_videos(self, username: str, limit: int = 100) -> list[VideoRecord]:
        creator = self.get_creator(username)
        if not creator:
            return []
        _, videos = _USERNAME_INDEX[username]
        return sorted(videos, key=lambda v: v.posted_at, reverse=True)[:limit]

    def get_video(self, video_id: str) -> Optional[VideoRecord]:
        return _VIDEO_INDEX.get(video_id)

    def get_trending_data(self, category: Optional[str] = None, limit: int = 50) -> list[VideoRecord]:
        return self.search_videos(category or "trending", limit=limit)
