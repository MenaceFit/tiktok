"""Creator-level performance rates and the Small Creator Virality Score.

The score exists to answer one question directly: does this account
convert its (possibly small) audience into disproportionate, repeatable
reach — as opposed to owning one lucky viral hit? A 15k-follower account
with 8 videos over 500k should outrank a 5M-follower account with a
single 3M video (spec section 9's example), and the weighting below is
built to produce exactly that ordering.
"""
from __future__ import annotations

import numpy as np

DEFAULT_VIEW_THRESHOLDS = [100_000, 500_000, 1_000_000, 5_000_000, 10_000_000]
DEFAULT_PRIORITY_BUCKET_BOUNDS = (10_000, 50_000)


def rate_above_threshold(views: list[float], threshold: float) -> float:
    if not views:
        return 0.0
    return sum(1 for v in views if v >= threshold) / len(views)


def count_above_threshold(views: list[float], threshold: float) -> int:
    return sum(1 for v in views if v >= threshold)


def compute_view_threshold_rates(views: list[float], thresholds: list[float] = None) -> dict:
    thresholds = thresholds or DEFAULT_VIEW_THRESHOLDS
    result = {}
    for t in thresholds:
        key = str(int(t))
        result[f"rate_{key}"] = rate_above_threshold(views, t)
        result[f"count_{key}"] = count_above_threshold(views, t)
    return result


def viral_video_rate(views: list[float], threshold: float = 100_000) -> float:
    return rate_above_threshold(views, threshold)


def million_view_rate(views: list[float], threshold: float = 1_000_000) -> float:
    return rate_above_threshold(views, threshold)


def viral_potential_score(rates: dict) -> float:
    """Niche-wide viral potential from view-threshold rates, weighting
    higher thresholds progressively more (spec: million-view rate matters
    "extremely")."""
    score = (
        1.5 * rates.get("rate_100000", 0.0)
        + 3 * rates.get("rate_500000", 0.0)
        + 6 * rates.get("rate_1000000", 0.0)
        + 12 * rates.get("rate_5000000", 0.0)
        + 24 * rates.get("rate_10000000", 0.0)
    )
    return round(100 * _clip01(score), 1)


def _clip01(x: float) -> float:
    return float(np.clip(x, 0.0, 1.0))


def _size_fit(followers: float, bounds: tuple[float, float] = DEFAULT_PRIORITY_BUCKET_BOUNDS) -> float:
    lo, hi = bounds
    if lo <= followers <= hi:
        return 1.0
    if followers < lo:
        return _clip01(followers / lo) if lo > 0 else 0.0
    ratio = followers / hi
    return _clip01(1.0 - (np.log(ratio) / np.log(20)))


def _ratio_score(value: float, baseline: float, cap_multiple: float = 3.0) -> float:
    if baseline <= 0:
        return 0.0
    return _clip01(value / (baseline * cap_multiple))


def small_creator_virality_score(
    followers: float,
    videos_analyzed: int,
    median_views: float,
    p90_views: float,
    niche_median_views: float,
    niche_p90_views: float,
    rate_100k: float,
    rate_500k: float,
    rate_1m: float,
    views_per_follower_avg: float,
    shares_per_view_avg: float,
    consistency_cv: float,
    priority_bucket_bounds: tuple[float, float] = DEFAULT_PRIORITY_BUCKET_BOUNDS,
) -> dict:
    size_fit = _size_fit(followers, priority_bucket_bounds)
    reliability = _clip01(videos_analyzed / 50)
    median_score = _ratio_score(median_views, niche_median_views)
    p90_score = _ratio_score(p90_views, niche_p90_views)
    viral_hits_score = _clip01(2 * rate_100k + 4 * rate_500k + 8 * rate_1m)
    vpf_score = _clip01(views_per_follower_avg / 2.0)
    share_score = _clip01(shares_per_view_avg / 0.02)
    consistency_score = _clip01(1.0 / (1.0 + max(consistency_cv, 0.0)))

    weights = {
        "size_fit": 0.10, "reliability": 0.10, "median_score": 0.15, "p90_score": 0.15,
        "viral_hits_score": 0.25, "vpf_score": 0.15, "share_score": 0.05, "consistency_score": 0.05,
    }
    components = {
        "size_fit": size_fit, "reliability": reliability, "median_score": median_score, "p90_score": p90_score,
        "viral_hits_score": viral_hits_score, "vpf_score": vpf_score, "share_score": share_score,
        "consistency_score": consistency_score,
    }
    score = 100 * sum(components[k] * weights[k] for k in weights)
    return {
        "score": round(float(score), 1),
        "components": {k: round(v, 3) for k, v in components.items()},
        "weights": weights,
    }
