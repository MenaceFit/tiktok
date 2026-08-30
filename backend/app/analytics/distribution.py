"""Distribution statistics. Medians and percentiles are the primary lens
everywhere in this codebase — a handful of mega-viral videos must never
be allowed to make a whole niche or creator look better (or worse) than
it really is, so plain means are reported alongside, never in place of,
percentiles.
"""
from __future__ import annotations

import numpy as np


def compute_distribution(values: list[float]) -> dict:
    if not values:
        return {"count": 0, "mean": 0.0, "median": 0.0, "p25": 0.0, "p75": 0.0,
                "p90": 0.0, "p95": 0.0, "p99": 0.0, "max": 0.0, "min": 0.0}
    arr = np.asarray(values, dtype=float)
    p25, p50, p75, p90, p95, p99 = np.percentile(arr, [25, 50, 75, 90, 95, 99])
    return {
        "count": int(arr.size),
        "mean": float(arr.mean()),
        "median": float(p50),
        "p25": float(p25),
        "p75": float(p75),
        "p90": float(p90),
        "p95": float(p95),
        "p99": float(p99),
        "max": float(arr.max()),
        "min": float(arr.min()),
    }


def coefficient_of_variation(values: list[float]) -> float:
    if not values:
        return 0.0
    arr = np.asarray(values, dtype=float)
    mean = arr.mean()
    if mean <= 0:
        return 0.0
    return float(arr.std() / mean)
