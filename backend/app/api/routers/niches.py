from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.models import Niche
from app.database.session import get_db
from app.services import creator_service, niche_service, video_service
from app.services.errors import InsufficientDataError

router = APIRouter(prefix="/api/niches", tags=["niches"])


class ScanRequest(BaseModel):
    query: str
    include_sub_niches: bool = True


class DiscoverRequest(BaseModel):
    categories: Optional[list[str]] = None
    limit: int = 20


def _run_task_or_inline(async_result):
    settings = get_settings()
    if settings.celery_task_always_eager:
        try:
            return async_result.get()
        except InsufficientDataError as exc:
            raise HTTPException(status_code=409, detail=str(exc))
    return {"task_id": async_result.id, "status": "queued"}


@router.get("")
def get_niches(
    category: Optional[str] = None,
    sort_by: str = "opportunity_score",
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    return niche_service.list_niches(db, category=category, sort_by=sort_by, limit=limit, offset=offset)


@router.get("/compare")
def compare_niches(ids: str, db: Session = Depends(get_db)):
    try:
        niche_ids = [int(x) for x in ids.split(",") if x.strip()]
    except ValueError:
        raise HTTPException(status_code=422, detail="`ids` must be a comma-separated list of integers")
    return niche_service.compare_niches(db, niche_ids)


@router.post("/scan")
def scan_niche(payload: ScanRequest):
    from worker.tasks import scan_niche_task

    return _run_task_or_inline(scan_niche_task.delay(payload.query, payload.include_sub_niches))


@router.post("/discover")
def discover_niches(payload: DiscoverRequest):
    from worker.tasks import market_discovery_task

    return _run_task_or_inline(market_discovery_task.delay(payload.categories, payload.limit))


@router.get("/{niche_id}")
def get_niche(niche_id: int, db: Session = Depends(get_db)):
    niche = db.get(Niche, niche_id)
    if niche is None:
        raise HTTPException(status_code=404, detail="Niche not found")
    try:
        return niche_service.build_niche_report(db, niche)
    except InsufficientDataError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.get("/{niche_id}/videos")
def get_niche_videos(
    niche_id: int, limit: int = Query(50, le=200), offset: int = 0, sort_by: str = "views",
    min_views: Optional[int] = None, db: Session = Depends(get_db),
):
    return video_service.list_videos(db, niche_id=niche_id, sort_by=sort_by, limit=limit, offset=offset, min_views=min_views)


@router.get("/{niche_id}/creators")
def get_niche_creators(
    niche_id: int, min_followers: Optional[int] = None, max_followers: Optional[int] = None,
    sort_by: str = "small_creator_score", limit: int = Query(50, le=200), offset: int = 0,
    db: Session = Depends(get_db),
):
    return creator_service.list_creators(
        db, min_followers=min_followers, max_followers=max_followers, niche_id=niche_id,
        sort_by=sort_by, limit=limit, offset=offset,
    )
