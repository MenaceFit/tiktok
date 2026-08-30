"""'Analyze successful 10k-50k creators' and 'Hidden Winners' (spec
sections 23-25). Case studies are persisted so they can be listed later
without recomputation; every number written comes straight from the
already-computed CreatorMetrics / Video rows.
"""
from __future__ import annotations

import datetime as dt
from collections import Counter

from sqlalchemy.orm import Session

from app.config import get_taxonomy
from app.database.models import CaseStudy, Creator, CreatorMetrics, Video
from app.services.errors import InsufficientDataError


def _priority_bounds() -> tuple[int, int]:
    bounds = get_taxonomy()["follower_buckets"]["SMALL"]
    return int(bounds["min"] or 0), int(bounds["max"] or 50_000)


def _opportunity_level(score: float) -> str:
    if score >= 75:
        return "HIGH"
    if score >= 45:
        return "MEDIUM"
    return "LOW"


def _dominant(counter: Counter) -> str | None:
    return counter.most_common(1)[0][0] if counter else None


def generate_case_studies(
    db: Session, niche_id: int = None, min_videos: int = 20, limit: int = 50,
) -> list[CaseStudy]:
    lo, hi = _priority_bounds()
    query = (
        db.query(Creator, CreatorMetrics)
        .join(CreatorMetrics, Creator.creator_id == CreatorMetrics.creator_id)
        .filter(Creator.followers >= lo, Creator.followers <= hi, CreatorMetrics.videos_analyzed >= min_videos)
    )
    if niche_id is not None:
        query = query.filter(Creator.primary_niche_id == niche_id)

    rows = query.order_by(CreatorMetrics.small_creator_virality_score.desc()).limit(limit).all()
    if not rows:
        raise InsufficientDataError(
            f"No creators in the {lo:,}-{hi:,} follower range with >= {min_videos} analyzed videos yet. "
            "Run a scan for this niche first."
        )

    case_studies = []
    for creator, cm in rows:
        videos = db.query(Video).filter(Video.creator_id == creator.creator_id).all()
        if not videos:
            continue
        best_video = max(videos, key=lambda v: v.views)
        formats = Counter(v.format for v in videos if v.format)
        hooks = Counter(v.hook_type for v in videos if v.hook_type)
        avg_duration = sum(v.duration_seconds for v in videos) / len(videos)

        span_days = max((max(v.posted_at for v in videos) - min(v.posted_at for v in videos)).days, 1)
        posting_frequency = round(len(videos) / (span_days / 7), 2)

        viral_multiple = best_video.views / max(creator.followers, 1)
        opportunity = _opportunity_level(cm.small_creator_virality_score)

        cs = db.query(CaseStudy).filter_by(creator_id=creator.creator_id).one_or_none()
        if cs is None:
            cs = CaseStudy(creator_id=creator.creator_id)
            db.add(cs)

        cs.niche_id = creator.primary_niche_id
        cs.followers = creator.followers
        cs.videos_analyzed = cm.videos_analyzed
        cs.median_views = cm.median_views
        cs.p90_views = cm.p90_views
        cs.best_video_id = best_video.video_id
        cs.best_video_views = best_video.views
        cs.videos_above_100k = sum(1 for v in videos if v.views >= 100_000)
        cs.videos_above_1m = sum(1 for v in videos if v.views >= 1_000_000)
        cs.viral_multiple = round(viral_multiple, 1)
        cs.avg_engagement_rate = cm.mean_engagement_rate
        cs.dominant_format = _dominant(formats)
        cs.dominant_hook = _dominant(hooks)
        cs.avg_duration_seconds = round(avg_duration, 1)
        cs.posting_frequency_per_week = posting_frequency
        cs.opportunity_level = opportunity
        cs.is_hidden_winner = cm.is_hidden_winner
        cs.summary = (
            f"@{creator.username} ({creator.followers:,} followers) shows the niche can generate organic "
            f"reach well beyond its audience size: median views {cm.median_views:,.0f}, best video "
            f"{best_video.views:,.0f} views ({viral_multiple:,.0f}x followers), "
            f"{cs.videos_above_100k}/{cm.videos_analyzed} videos above 100k."
        )
        cs.generated_at = dt.datetime.now(dt.timezone.utc)
        case_studies.append(cs)

    db.commit()
    return case_studies


def find_hidden_winners(db: Session, niche_id: int = None, limit: int = 20) -> list[dict]:
    _, hi = _priority_bounds()
    query = (
        db.query(Creator, CreatorMetrics)
        .join(CreatorMetrics, Creator.creator_id == CreatorMetrics.creator_id)
        .filter(CreatorMetrics.is_hidden_winner.is_(True), Creator.followers <= hi)
    )
    if niche_id is not None:
        query = query.filter(Creator.primary_niche_id == niche_id)

    rows = query.order_by(CreatorMetrics.views_per_follower_avg.desc()).limit(limit).all()
    results = []
    for creator, cm in rows:
        best_video = (
            db.query(Video).filter(Video.creator_id == creator.creator_id).order_by(Video.views.desc()).first()
        )
        results.append({
            "username": creator.username,
            "followers": creator.followers,
            "best_video_views": best_video.views if best_video else None,
            "follower_multiple": round((best_video.views / max(creator.followers, 1)) if best_video else 0, 1),
            "median_views": round(cm.median_views),
            "small_creator_virality_score": cm.small_creator_virality_score,
        })
    return results
