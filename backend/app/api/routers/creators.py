from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services import creator_service

router = APIRouter(prefix="/api/creators", tags=["creators"])


class CreatorLookupRequest(BaseModel):
    username: str


@router.get("")
def get_creators(
    min_followers: Optional[int] = None,
    max_followers: Optional[int] = None,
    sort_by: str = "small_creator_score",
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    return creator_service.list_creators(
        db, min_followers=min_followers, max_followers=max_followers,
        sort_by=sort_by, limit=limit, offset=offset,
    )


@router.post("/lookup")
def lookup_creator(payload: CreatorLookupRequest, db: Session = Depends(get_db)):
    result = creator_service.lookup_creator_by_username(db, payload.username)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Creator '{payload.username}' not found by the current provider")
    return result


@router.get("/{creator_id}")
def get_creator(creator_id: str, db: Session = Depends(get_db)):
    result = creator_service.get_creator_detail(db, creator_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Creator not found")
    return result
