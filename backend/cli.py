"""Local CLI for running scans without Redis/Celery — the fastest path
to seeing real output end to end.

Usage:
    python cli.py init-db
    python cli.py scan looksmaxing
    python cli.py scan looksmaxing --json
    python cli.py discover --category Beauty --category Fitness --limit 10
"""
from __future__ import annotations

import argparse
import json

from app.database.init_db import init_db
from app.database.session import SessionLocal
from app.services import discovery_service


def cmd_init_db(args) -> None:
    init_db()
    print("Database initialized.")


def cmd_scan(args) -> None:
    init_db()
    db = SessionLocal()
    try:
        result = discovery_service.scan_niche(db, args.query, include_sub_niches=not args.no_sub_niches)
    finally:
        db.close()
    print(json.dumps(result, indent=2, default=str) if args.json else _format_scan(result))


def _format_scan(result: dict) -> str:
    report = result["niche"]
    lines = [
        "=" * 60,
        f"NICHE: {report['niche']['name'].upper()}",
        f"OPPORTUNITY SCORE: {report['opportunity_score']}/100",
        "=" * 60,
        f"DATASET: {report['dataset']['creators_analyzed']} creators, {report['dataset']['videos_analyzed']} videos",
        "-" * 60,
        "VIRALITY",
        f"  Median views: {report['virality']['median_views']:,}",
        f"  P90: {report['virality']['p90']:,}",
        f"  Viral video rate (100k+): {report['virality']['viral_video_rate']:.1%}",
        f"  Million-view rate: {report['virality']['million_view_rate']:.1%}",
        "-" * 60,
        "SMALL CREATOR SUCCESS",
        f"  10k-50k creators analyzed: {report['small_creator_success']['small_creators_count']}",
        f"  ...with a 1M+ video: {report['small_creator_success']['small_creators_with_1m_video']}",
        f"  Score: {report['small_creator_success']['score']}/100",
        "-" * 60,
        "TOP SUB-NICHES (unsupervised clustering over this scan's captions/hashtags)",
    ]
    for c in report["content_depth"]["top_sub_niches"][:5]:
        lines.append(f"  - {c['label']} ({c['video_count']} videos, median {c['median_views']:,} views)")
    lines += [
        "-" * 60,
        "MONETIZATION",
        f"  Overall: {report['monetization']['overall_score']}/100",
    ]
    for m in report["monetization"]["models"]:
        lines.append(f"  {m['model_type']}: {m['fit_score']}/100 ({m['certainty']})")
    lines += [
        "-" * 60,
        f"CONFIDENCE: {report['confidence']['score']}% ({report['confidence']['label']})",
        "=" * 60,
    ]
    if result["sub_niches"]:
        lines.append("")
        lines.append("EXPLICIT SUB-NICHE SCAN (each ingested & scored as its own dataset):")
        for sub in result["sub_niches"]:
            lines.append(
                f"  {sub['niche']['name']}: {sub['opportunity_score']}/100 "
                f"({sub['dataset']['videos_analyzed']} videos, confidence={sub['confidence']['label']})"
            )
    return "\n".join(lines)


def cmd_discover(args) -> None:
    init_db()
    db = SessionLocal()
    try:
        results = discovery_service.run_market_discovery(db, categories=args.category or None, limit=args.limit)
    finally:
        db.close()
    print(f"TIKTOK NICHE INTELLIGENCE REPORT — top {len(results)} opportunities\n")
    for i, r in enumerate(results, 1):
        print(
            f"{i}. {r['niche']['name']} — {r['opportunity_score']}/100 "
            f"(confidence: {r['confidence']['label']}, {r['dataset']['videos_analyzed']} videos)"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Viral Niches Intelligence CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-db")

    p_scan = sub.add_parser("scan", help="Scan a single niche (and its known sub-niches)")
    p_scan.add_argument("query")
    p_scan.add_argument("--no-sub-niches", action="store_true")
    p_scan.add_argument("--json", action="store_true")

    p_discover = sub.add_parser("discover", help="Scan across the configured category taxonomy")
    p_discover.add_argument("--category", action="append")
    p_discover.add_argument("--limit", type=int, default=20)

    args = parser.parse_args()
    {"init-db": cmd_init_db, "scan": cmd_scan, "discover": cmd_discover}[args.command](args)


if __name__ == "__main__":
    main()
