"""Watchlist: 'follow this niche over time' (spec sections 29, 33).
Implemented as a marker Alert (rule_type='watch') rather than a new
table — it needs no rule params, just a niche reference and an active
flag, which Alert already provides.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.models import Alert, Niche, NicheMetrics
from app.database.session import get_db

router = APIRouter(prefix="/api/watchlist", tags=["watchlist"])


@router.get("")
def get_watchlist(db: Session = Depends(get_db)):
    watches = db.query(Alert).filter_by(rule_type="watch", active=True).all()
    items = []
    for w in watches:
        niche = db.get(Niche, w.niche_id) if w.niche_id else None
        latest = (
            db.query(NicheMetrics).filter_by(niche_id=w.niche_id).order_by(NicheMetrics.snapshot_date.desc()).first()
            if w.niche_id else None
        )
        items.append({
            "watch_id": w.id, "niche_id": w.niche_id, "niche_name": niche.name if niche else None,
            "opportunity_score": latest.opportunity_score if latest else None,
            "growth_rate": latest.growth_rate if latest else None,
            "added_at": w.created_at.isoformat(),
        })
    return {"items": items}


@router.post("/{niche_id}")
def watch_niche(niche_id: int, db: Session = Depends(get_db)):
    niche = db.get(Niche, niche_id)
    if niche is None:
        raise HTTPException(status_code=404, detail="Niche not found")
    existing = db.query(Alert).filter_by(rule_type="watch", niche_id=niche_id).one_or_none()
    if existing:
        existing.active = True
        db.commit()
        return {"status": "watching", "watch_id": existing.id}
    watch = Alert(name=f"Watch: {niche.name}", rule_type="watch", params={}, niche_id=niche_id)
    db.add(watch)
    db.commit()
    return {"status": "watching", "watch_id": watch.id}


@router.delete("/{niche_id}")
def unwatch_niche(niche_id: int, db: Session = Depends(get_db)):
    existing = db.query(Alert).filter_by(rule_type="watch", niche_id=niche_id).one_or_none()
    if existing is None:
        raise HTTPException(status_code=404, detail="This niche is not on the watchlist")
    existing.active = False
    db.commit()
    return {"status": "unwatched"}
