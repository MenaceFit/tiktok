"""Rule-based alerts (spec section 34).

Two rule types cover the three worked examples in the spec:
- "threshold_breakout": a video crosses min_views while its creator is
  at/under max_followers (optionally scoped to a niche) — covers both
  the "video in looksmaxing exceeds 1M views, creator <50k" and the
  "creator under 25k gets 500k+ views" examples.
- "niche_growth": a niche's latest growth_rate crosses a percentage
  threshold.

Every check only reports genuinely new matches since the alert's last
check, using last_checked_at as the watermark, so re-running a check
never re-fires on the same video/snapshot.
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.database.models import Alert, AlertEvent, Creator, NicheMetrics, Video


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _aware(value: dt.datetime) -> dt.datetime:
    return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)


def create_alert(
    db: Session, name: str, rule_type: str, params: dict, niche_id: int = None, creator_id: str = None,
) -> Alert:
    alert = Alert(name=name, rule_type=rule_type, params=params, niche_id=niche_id, creator_id=creator_id)
    db.add(alert)
    db.commit()
    return alert


def _check_threshold_breakout(db: Session, alert: Alert) -> list[dict]:
    params = alert.params or {}
    min_views = params.get("min_views", 500_000)
    max_followers = params.get("max_followers", 50_000)
    since = alert.last_checked_at or (alert.created_at - dt.timedelta(days=1))

    query = (
        db.query(Video, Creator)
        .join(Creator, Video.creator_id == Creator.creator_id)
        .filter(Video.views >= min_views, Creator.followers <= max_followers, Video.collected_at > since)
    )
    if alert.niche_id is not None:
        query = query.filter(Video.niche_id == alert.niche_id)
    if alert.creator_id is not None:
        query = query.filter(Creator.creator_id == alert.creator_id)

    return [
        {
            "video_id": v.video_id, "creator": c.username, "followers": c.followers, "views": v.views,
            "message": f"@{c.username} ({c.followers:,} followers) hit {v.views:,} views — "
                       f"{v.views / max(c.followers, 1):,.0f}x follower multiple.",
        }
        for v, c in query.all()
    ]


def _check_niche_growth(db: Session, alert: Alert) -> list[dict]:
    if alert.niche_id is None:
        return []
    params = alert.params or {}
    threshold_pct = params.get("growth_threshold_pct", 30)

    latest = (
        db.query(NicheMetrics)
        .filter_by(niche_id=alert.niche_id)
        .order_by(NicheMetrics.snapshot_date.desc())
        .first()
    )
    if latest is None or latest.growth_rate is None:
        return []
    already_triggered_for_this_snapshot = (
        alert.last_triggered_at is not None and _aware(latest.computed_at) <= _aware(alert.last_triggered_at)
    )
    if already_triggered_for_this_snapshot:
        return []
    if latest.growth_rate * 100 >= threshold_pct:
        return [{
            "niche_id": alert.niche_id, "growth_rate": latest.growth_rate,
            "message": f"Niche grew {latest.growth_rate:.0%} — crossed the {threshold_pct}% alert threshold.",
        }]
    return []


CHECKERS = {"threshold_breakout": _check_threshold_breakout, "niche_growth": _check_niche_growth}


def check_alerts(db: Session, alert_id: int = None) -> list[AlertEvent]:
    query = db.query(Alert).filter_by(active=True)
    if alert_id is not None:
        query = query.filter_by(id=alert_id)

    new_events = []
    for alert in query.all():
        checker = CHECKERS.get(alert.rule_type)
        if checker is None:
            continue
        matches = checker(db, alert)
        for match in matches:
            event = AlertEvent(alert_id=alert.id, message=match["message"], context=match)
            db.add(event)
            new_events.append(event)
        if matches:
            alert.last_triggered_at = _utcnow()
            alert.trigger_count += len(matches)
        alert.last_checked_at = _utcnow()

    db.commit()
    return new_events
