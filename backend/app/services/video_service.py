"""Video Explorer queries (spec section 31)."""
from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.database.models import Creator, Niche, Video, VideoMetrics

DATE_WINDOWS = {"24h": 1, "7d": 7, "30d": 30, "90d": 90, "6 months": 182, "1 year": 365}


def list_videos(
    db: Session,
    min_views: int = None,
    max_followers: int = None,
    min_followers: int = None,
    date_window: str = None,
    min_engagement_rate: float = None,
    niche_id: int = None,
    sort_by: str = "views",
    limit: int = 50,
    offset: int = 0,
) -> dict:
    query = (
        db.query(Video, Creator, VideoMetrics, Niche)
        .join(Creator, Video.creator_id == Creator.creator_id)
        .outerjoin(VideoMetrics, Video.video_id == VideoMetrics.video_id)
        .outerjoin(Niche, Video.niche_id == Niche.id)
    )
    if min_views is not None:
        query = query.filter(Video.views >= min_views)
    if max_followers is not None:
        query = query.filter(Creator.followers <= max_followers)
    if min_followers is not None:
        query = query.filter(Creator.followers >= min_followers)
    if niche_id is not None:
        query = query.filter(Video.niche_id == niche_id)
    if date_window and date_window in DATE_WINDOWS:
        cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=DATE_WINDOWS[date_window])
        query = query.filter(Video.posted_at >= cutoff)
    if min_engagement_rate is not None:
        query = query.filter(VideoMetrics.engagement_rate >= min_engagement_rate)

    sort_column = {"views": Video.views, "posted_at": Video.posted_at,
                   "engagement_rate": VideoMetrics.engagement_rate,
                   "viral_multiple": VideoMetrics.viral_multiple}.get(sort_by, Video.views)

    total = query.count()
    rows = query.order_by(sort_column.desc()).offset(offset).limit(limit).all()

    # Preload all niches once so sub-niches can show "Parent > Sub" without
    # an N+1 lookup per row.
    all_niches = {n.id: n for n in db.query(Niche).all()}

    def _niche_label(niche: Niche | None) -> str | None:
        if niche is None:
            return None
        parent = all_niches.get(niche.parent_niche_id) if niche.is_sub_niche else None
        return f"{parent.name} > {niche.name}" if parent else niche.name

    items = []
    for video, creator, vm, niche in rows:
        items.append({
            "video_id": video.video_id, "url": video.url, "caption": video.caption,
            "creator": creator.username, "followers": creator.followers,
            "views": video.views, "likes": video.likes, "comments": video.comments, "shares": video.shares,
            "posted_at": video.posted_at.isoformat(), "niche": _niche_label(niche),
            "format": video.format, "hook_type": video.hook_type,
            "viral_multiple": round(vm.viral_multiple, 2) if vm else None,
            "engagement_rate": round(vm.engagement_rate, 4) if vm else None,
            "velocity_category": vm.velocity_category if vm else None,
            "is_outlier": vm.is_outlier if vm else None,
        })

    return {"total": total, "offset": offset, "limit": limit, "items": items}
