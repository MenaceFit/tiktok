from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.models import Creator
from app.database.session import get_db
from app.services import case_study_service
from app.services.errors import InsufficientDataError

router = APIRouter(prefix="/api/case-studies", tags=["case-studies"])


@router.get("/hidden-winners")
def get_hidden_winners(niche_id: Optional[int] = None, limit: int = 20, db: Session = Depends(get_db)):
    return {"items": case_study_service.find_hidden_winners(db, niche_id=niche_id, limit=limit)}


@router.get("")
def get_case_studies(
    niche_id: Optional[int] = None, min_videos: int = 20, limit: int = 50, db: Session = Depends(get_db),
):
    try:
        case_studies = case_study_service.generate_case_studies(db, niche_id=niche_id, min_videos=min_videos, limit=limit)
    except InsufficientDataError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    usernames = {
        c.creator_id: c.username
        for c in db.query(Creator).filter(Creator.creator_id.in_([cs.creator_id for cs in case_studies])).all()
    }

    return {"items": [
        {
            "creator_id": cs.creator_id, "username": usernames.get(cs.creator_id, cs.creator_id),
            "followers": cs.followers, "videos_analyzed": cs.videos_analyzed,
            "median_views": round(cs.median_views), "p90_views": round(cs.p90_views),
            "best_video_id": cs.best_video_id, "best_video_views": cs.best_video_views,
            "videos_above_100k": cs.videos_above_100k, "videos_above_1m": cs.videos_above_1m,
            "viral_multiple": cs.viral_multiple, "avg_engagement_rate": round(cs.avg_engagement_rate, 4),
            "dominant_format": cs.dominant_format, "dominant_hook": cs.dominant_hook,
            "avg_duration_seconds": cs.avg_duration_seconds, "posting_frequency_per_week": cs.posting_frequency_per_week,
            "opportunity_level": cs.opportunity_level, "is_hidden_winner": cs.is_hidden_winner, "summary": cs.summary,
        }
        for cs in case_studies
    ]}
