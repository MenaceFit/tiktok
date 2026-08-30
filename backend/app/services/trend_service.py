"""Trend Monitor (spec section 33): records a point-in-time snapshot of
what's new in a niche since the last check — new creators, hashtags,
viral videos, sounds, and formats — plus a growth/competition read."""
from __future__ import annotations

import datetime as dt

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.models import Creator, Niche, NicheMetrics, TrendSnapshot, Video
from app.services.errors import InsufficientDataError
from app.services.niche_service import growth_label


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def record_trend_snapshot(db: Session, niche_id: int) -> TrendSnapshot:
    niche = db.get(Niche, niche_id)
    if niche is None:
        raise InsufficientDataError(f"Niche {niche_id} not found")

    last = db.query(TrendSnapshot).filter_by(niche_id=niche_id).order_by(TrendSnapshot.snapshot_at.desc()).first()
    since = last.snapshot_at if last else (_utcnow() - dt.timedelta(days=3650))
    if since.tzinfo is None:
        since = since.replace(tzinfo=dt.timezone.utc)

    new_creators_count = db.query(Creator).filter(Creator.primary_niche_id == niche_id, Creator.collected_at > since).count()
    new_videos = db.query(Video).filter(Video.niche_id == niche_id, Video.collected_at > since).all()
    new_hashtags = sorted({h for v in new_videos for h in (v.hashtags or [])})[:30]
    new_viral_videos = [v.video_id for v in new_videos if v.views >= 1_000_000][:20]
    new_formats = sorted({v.format for v in new_videos if v.format})
    new_sounds = sorted({v.music_name for v in new_videos if v.music_name})[:20]

    views_total = float(db.query(func.sum(Video.views)).filter(Video.niche_id == niche_id).scalar() or 0)
    views_delta_pct = ((views_total - last.views_total) / last.views_total) if last and last.views_total else None

    nm = db.query(NicheMetrics).filter_by(niche_id=niche_id).order_by(NicheMetrics.snapshot_date.desc()).first()
    competition_score = nm.competition_score if nm else 0.0
    trend_status = growth_label(nm.growth_rate) if nm else "insufficient_data"

    snapshot = TrendSnapshot(
        niche_id=niche_id, new_creators_count=new_creators_count, new_hashtags=new_hashtags,
        new_viral_videos=new_viral_videos, new_sounds=new_sounds, new_formats_detected=new_formats,
        views_total=views_total, views_delta_pct=views_delta_pct, competition_score=competition_score,
        trend_status=trend_status,
    )
    db.add(snapshot)
    db.commit()
    return snapshot


def get_trend_history(db: Session, niche_id: int, limit: int = 30) -> list[dict]:
    rows = (
        db.query(TrendSnapshot)
        .filter_by(niche_id=niche_id)
        .order_by(TrendSnapshot.snapshot_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "snapshot_at": r.snapshot_at.isoformat(), "new_creators_count": r.new_creators_count,
            "new_hashtags": r.new_hashtags, "new_viral_videos": r.new_viral_videos,
            "new_sounds": r.new_sounds, "new_formats_detected": r.new_formats_detected,
            "views_total": r.views_total, "views_delta_pct": r.views_delta_pct,
            "competition_score": r.competition_score, "trend_status": r.trend_status,
        }
        for r in rows
    ]
