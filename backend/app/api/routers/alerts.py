from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.models import Alert
from app.database.session import get_db
from app.services import alert_service

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


class AlertCreateRequest(BaseModel):
    name: str
    rule_type: str  # "threshold_breakout" | "niche_growth"
    params: dict
    niche_id: Optional[int] = None
    creator_id: Optional[str] = None


def _alert_summary(a: Alert) -> dict:
    return {
        "id": a.id, "name": a.name, "rule_type": a.rule_type, "params": a.params,
        "niche_id": a.niche_id, "creator_id": a.creator_id, "active": a.active,
        "trigger_count": a.trigger_count,
        "last_checked_at": a.last_checked_at.isoformat() if a.last_checked_at else None,
        "last_triggered_at": a.last_triggered_at.isoformat() if a.last_triggered_at else None,
    }


@router.get("")
def get_alerts(db: Session = Depends(get_db)):
    return {"items": [_alert_summary(a) for a in db.query(Alert).order_by(Alert.created_at.desc()).all()]}


@router.post("")
def create_alert(payload: AlertCreateRequest, db: Session = Depends(get_db)):
    if payload.rule_type not in ("threshold_breakout", "niche_growth"):
        raise HTTPException(status_code=422, detail="rule_type must be 'threshold_breakout' or 'niche_growth'")
    alert = alert_service.create_alert(
        db, payload.name, payload.rule_type, payload.params, niche_id=payload.niche_id, creator_id=payload.creator_id,
    )
    return _alert_summary(alert)


@router.delete("/{alert_id}")
def delete_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.active = False
    db.commit()
    return {"status": "deactivated"}


@router.post("/check")
def check_alerts():
    from worker.tasks import check_alerts_task

    async_result = check_alerts_task.delay()
    if get_settings().celery_task_always_eager:
        return async_result.get()
    return {"task_id": async_result.id, "status": "queued"}
