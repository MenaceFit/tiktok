"""Format/hook/duration pattern detection.

Groups videos by (format, hook_type, duration_bucket) and reports which
combinations outperform the niche median — but only for groups that
clear a minimum sample size, so a single lucky video can't manufacture a
"pattern".
"""
from __future__ import annotations

import pandas as pd


def detect_patterns(records: list[dict], min_group_size: int = 15) -> list[dict]:
    """records: list of {"format": str, "hook_type": str, "duration_bucket": str, "views": float}."""
    if not records:
        return []
    df = pd.DataFrame(records)
    if df.empty or "views" not in df:
        return []
    overall_median = df["views"].median()
    if overall_median <= 0:
        return []

    grouped = df.groupby(["format", "hook_type", "duration_bucket"])["views"].agg(["count", "median"]).reset_index()
    grouped = grouped[grouped["count"] >= min_group_size]
    if grouped.empty:
        return []
    grouped["lift"] = grouped["median"] / overall_median
    grouped = grouped.sort_values("lift", ascending=False)

    return [
        {
            "format": row["format"],
            "hook_type": row["hook_type"],
            "duration_bucket": row["duration_bucket"],
            "sample_size": int(row["count"]),
            "median_views": float(row["median"]),
            "lift_vs_niche_median": round(float(row["lift"]), 2),
        }
        for _, row in grouped.iterrows()
    ]
