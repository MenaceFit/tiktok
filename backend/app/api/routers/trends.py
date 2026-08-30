from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services import trend_service

router = APIRouter(prefix="/api/trends", tags=["trends"])


@router.post("/{niche_id}/snapshot")
def take_snapshot(niche_id: int, db: Session = Depends(get_db)):
    snapshot = trend_service.record_trend_snapshot(db, niche_id)
    return {
        "snapshot_at": snapshot.snapshot_at.isoformat(), "trend_status": snapshot.trend_status,
        "new_creators_count": snapshot.new_creators_count, "new_hashtags": snapshot.new_hashtags,
        "new_viral_videos": snapshot.new_viral_videos, "new_sounds": snapshot.new_sounds,
        "new_formats_detected": snapshot.new_formats_detected, "views_total": snapshot.views_total,
        "views_delta_pct": snapshot.views_delta_pct, "competition_score": snapshot.competition_score,
    }


@router.get("/{niche_id}")
def get_trend_history(niche_id: int, limit: int = 30, db: Session = Depends(get_db)):
    return {"items": trend_service.get_trend_history(db, niche_id, limit=limit)}
