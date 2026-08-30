from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services import niche_service

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("")
def get_dashboard(limit_per_section: int = 5, db: Session = Depends(get_db)):
    return niche_service.get_dashboard_summary(db, limit_per_section=limit_per_section)
