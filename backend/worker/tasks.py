"""Celery tasks wrapping the same service-layer functions the CLI and API
call directly — no logic lives here, only orchestration + a DB session."""
from __future__ import annotations

from app.database.session import SessionLocal
from worker.celery_app import celery_app


@celery_app.task(name="scan_niche_task", bind=True)
def scan_niche_task(self, query: str, include_sub_niches: bool = True) -> dict:
    from app.services.discovery_service import scan_niche

    db = SessionLocal()
    try:
        return scan_niche(db, query, include_sub_niches=include_sub_niches)
    finally:
        db.close()


@celery_app.task(name="market_discovery_task", bind=True)
def market_discovery_task(self, categories: list[str] = None, limit: int = 20) -> dict:
    from app.services.discovery_service import run_market_discovery

    db = SessionLocal()
    try:
        return {"items": run_market_discovery(db, categories=categories, limit=limit)}
    finally:
        db.close()


@celery_app.task(name="check_alerts_task", bind=True)
def check_alerts_task(self) -> dict:
    from app.services.alert_service import check_alerts

    db = SessionLocal()
    try:
        events = check_alerts(db)
        return {"new_events": len(events), "messages": [e.message for e in events]}
    finally:
        db.close()
