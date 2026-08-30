"""Creator Explorer queries: filtering and sorting the creator roster,
and single-creator detail (profile + computed metrics + recent videos)."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.models import Creator, CreatorMetrics, Niche, Video
from app.providers.factory import get_provider
from app.services.ingestion import get_or_create_niche, upsert_creator, upsert_video
from app.taxonomy import resolve_niche_context

SORT_FIELDS = {
    "viral_rate": CreatorMetrics.rate_100k,
    "median_views": CreatorMetrics.median_views,
    "p90": CreatorMetrics.p90_views,
    "million_view_rate": CreatorMetrics.rate_1m,
    "views_per_follower": CreatorMetrics.views_per_follower_avg,
    "small_creator_score": CreatorMetrics.small_creator_virality_score,
}


def list_creators(
    db: Session,
    min_followers: int = None,
    max_followers: int = None,
    niche_id: int = None,
    sort_by: str = "small_creator_score",
    limit: int = 50,
    offset: int = 0,
) -> dict:
    query = db.query(Creator, CreatorMetrics).join(CreatorMetrics, Creator.creator_id == CreatorMetrics.creator_id)
    if min_followers is not None:
        query = query.filter(Creator.followers >= min_followers)
    if max_followers is not None:
        query = query.filter(Creator.followers <= max_followers)
    if niche_id is not None:
        query = query.filter(Creator.primary_niche_id == niche_id)

    sort_col = SORT_FIELDS.get(sort_by, CreatorMetrics.small_creator_virality_score)
    total = query.count()
    rows = query.order_by(sort_col.desc()).offset(offset).limit(limit).all()

    return {
        "total": total,
        "offset": offset,
        "limit": limit,
        "items": [_creator_summary(c, cm) for c, cm in rows],
    }


def _creator_summary(creator: Creator, cm: CreatorMetrics) -> dict:
    return {
        "creator_id": creator.creator_id,
        "username": creator.username,
        "followers": creator.followers,
        "videos_count": creator.videos_count,
        "verified": creator.verified,
        "median_views": round(cm.median_views),
        "p90_views": round(cm.p90_views),
        "viral_video_rate": round(cm.rate_100k, 3),
        "million_view_rate": round(cm.rate_1m, 3),
        "views_per_follower_avg": round(cm.views_per_follower_avg, 3),
        "small_creator_virality_score": cm.small_creator_virality_score,
        "is_hidden_winner": cm.is_hidden_winner,
    }


def lookup_creator_by_username(db: Session, username: str) -> dict | None:
    """On-demand single-account lookup (spec section 3's "Compte" search):
    fetches straight from the provider and upserts, so a creator never
    seen in any niche scan can still be looked up directly."""
    provider = get_provider()
    creator_record = provider.get_creator(username)
    if creator_record is None:
        return None

    ctx = resolve_niche_context(username)
    niche = get_or_create_niche(db, ctx)
    upsert_creator(db, creator_record, niche.id)
    settings = get_settings()
    for video_record in provider.get_creator_videos(username, limit=settings.max_videos_per_creator):
        upsert_video(db, video_record, niche)
    db.commit()

    return get_creator_detail(db, creator_record.creator_id)


def get_creator_detail(db: Session, creator_id_or_username: str) -> dict | None:
    creator = (
        db.query(Creator)
        .filter((Creator.creator_id == creator_id_or_username) | (Creator.username == creator_id_or_username))
        .one_or_none()
    )
    if creator is None:
        return None

    cm = db.query(CreatorMetrics).filter_by(creator_id=creator.creator_id).one_or_none()
    niche = db.get(Niche, creator.primary_niche_id) if creator.primary_niche_id else None
    recent_videos = (
        db.query(Video)
        .filter(Video.creator_id == creator.creator_id)
        .order_by(Video.posted_at.desc())
        .limit(20)
        .all()
    )

    return {
        "creator_id": creator.creator_id,
        "username": creator.username,
        "display_name": creator.display_name,
        "followers": creator.followers,
        "following": creator.following,
        "likes_total": creator.likes_total,
        "videos_count": creator.videos_count,
        "verified": creator.verified,
        "bio": creator.bio,
        "region": creator.region,
        "primary_niche": niche.name if niche else None,
        "source": creator.source,
        "metrics": _creator_summary(creator, cm) if cm else None,
        "recent_videos": [
            {
                "video_id": v.video_id, "caption": v.caption, "views": v.views, "likes": v.likes,
                "comments": v.comments, "shares": v.shares, "posted_at": v.posted_at.isoformat(),
                "format": v.format, "hook_type": v.hook_type, "url": v.url,
            }
            for v in recent_videos
        ],
    }
