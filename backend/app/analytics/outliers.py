"""Outlier detection for per-creator video performance.

Uses the modified z-score (Iglewicz & Hoaglin), a median/MAD-based
robust statistic that isn't itself distorted by the outliers it is
trying to find — a plain mean/stdev z-score would be dragged upward by
the very mega-viral video it should be flagging.
"""
from __future__ import annotations

import numpy as np

MODIFIED_Z_THRESHOLD = 3.5


def modified_z_scores(values: list[float]) -> list[float]:
    if not values:
        return []
    arr = np.asarray(values, dtype=float)
    median = np.median(arr)
    mad = np.median(np.abs(arr - median))
    if mad == 0:
        mad = np.mean(np.abs(arr - median)) or 1.0
    return [float(s) for s in (0.6745 * (arr - median) / mad)]


def detect_outliers(values: list[float], threshold: float = MODIFIED_Z_THRESHOLD) -> list[dict]:
    scores = modified_z_scores(values)
    return [
        {"value": v, "outlier_score": s, "is_outlier": s > threshold}
        for v, s in zip(values, scores)
    ]


def outlier_multiple_vs_median(value: float, median: float) -> float:
    """How many times a single value exceeds its own creator's median —
    the plain-language version of the same idea (spec's 1.8M-vs-median
    example), shown alongside the statistical z-score."""
    return value / median if median > 0 else 0.0
