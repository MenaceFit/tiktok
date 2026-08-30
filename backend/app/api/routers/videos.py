from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services import video_service

router = APIRouter(prefix="/api/videos", tags=["videos"])


@router.get("")
def get_videos(
    min_views: Optional[int] = None,
    min_followers: Optional[int] = None,
    max_followers: Optional[int] = None,
    date_window: Optional[str] = Query(None, description="24h | 7d | 30d | 90d | 6 months | 1 year"),
    min_engagement_rate: Optional[float] = None,
    niche_id: Optional[int] = None,
    sort_by: str = "views",
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    return video_service.list_videos(
        db, min_views=min_views, min_followers=min_followers, max_followers=max_followers,
        date_window=date_window, min_engagement_rate=min_engagement_rate, niche_id=niche_id,
        sort_by=sort_by, limit=limit, offset=offset,
    )
