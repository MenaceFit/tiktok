"""Auto-discovery: 'SCAN <niche>' (with its known sub-niches) and 'SCAN
TIKTOK MARKET' across the configured category taxonomy (spec sections
18, 48-50).

A term from config.yaml is only ever a *candidate* — this module always
ingests and scores it against real (or, with the mock provider,
synthetic-but-computed) data before it appears in a ranked result. Terms
that don't clear the confidence bar are reported, not silently dropped.
"""
from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.config import get_settings, get_taxonomy
from app.database.models import Niche
from app.providers.base import ProviderError
from app.providers.factory import get_provider
from app.services.errors import InsufficientDataError
from app.services.ingestion import get_or_create_niche, ingest_niche
from app.services.niche_service import build_niche_report, recompute_metrics_for_niche
from app.taxonomy import resolve_niche_context

logger = logging.getLogger("viral_niches.discovery")


def scan_niche(db: Session, query: str, include_sub_niches: bool = True) -> dict:
    """Ingest+score a niche, and (if it has a configured sub-niche list)
    each named sub-niche as its own independently-scored dataset —
    validating candidate terms rather than assuming they're real niches."""
    provider = get_provider()
    ingest_niche(db, query, provider=provider)
    ctx = resolve_niche_context(query)
    niche = db.query(Niche).filter_by(slug=ctx.key).one()
    recompute_metrics_for_niche(db, niche)
    report = build_niche_report(db, niche)

    sub_reports = []
    if include_sub_niches and not ctx.parent_key:
        seed = get_taxonomy().get("seed_niches", {}).get(ctx.key, {})
        for sub_key in (seed.get("sub_niches") or {}):
            sub_query = f"{ctx.key}__{sub_key}"  # unambiguous even if sub_key collides with another top-level niche
            try:
                ingest_niche(db, sub_query, provider=provider)
                sub_ctx = resolve_niche_context(sub_query)
                sub_niche = db.query(Niche).filter_by(slug=sub_ctx.key).one()
                recompute_metrics_for_niche(db, sub_niche)
                sub_reports.append(build_niche_report(db, sub_niche))
            except (InsufficientDataError, ProviderError) as exc:
                db.rollback()
                logger.warning("Sub-niche scan skipped for %s: %s", sub_key, exc)

    sub_reports.sort(key=lambda r: r["opportunity_score"], reverse=True)
    return {"niche": report, "sub_niches": sub_reports}


def run_market_discovery(db: Session, categories: list[str] = None, limit: int = 20) -> list[dict]:
    """'SCAN TIKTOK MARKET': ingest+score every configured seed niche
    (optionally restricted to a set of top-level categories), ranked by
    opportunity score."""
    settings = get_settings()
    taxonomy = get_taxonomy()
    seed_niches = taxonomy.get("seed_niches", {})
    provider = get_provider()

    reports = []
    for key, val in seed_niches.items():
        if categories and val.get("category") not in categories:
            continue
        try:
            ingest_niche(db, key, provider=provider, max_creators=min(settings.max_creators_per_niche, 80))
            ctx = resolve_niche_context(key)
            niche = db.query(Niche).filter_by(slug=ctx.key).one()
            recompute_metrics_for_niche(db, niche)
            reports.append(build_niche_report(db, niche))
        except (InsufficientDataError, ProviderError) as exc:
            db.rollback()
            logger.warning("Market discovery skipped niche %s: %s", key, exc)

    reports.sort(key=lambda r: r["opportunity_score"], reverse=True)
    return reports[:limit]
