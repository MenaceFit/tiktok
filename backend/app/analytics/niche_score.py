"""Weighted Niche Opportunity Score (spec section 20).

Missing components (e.g. growth when fewer than 2 snapshots exist) are
excluded and the remaining weights are renormalized to sum to 1, rather
than silently scoring a missing signal as 0 — a niche is never penalized
for data we simply don't have yet.
"""
from __future__ import annotations

from typing import Optional

DEFAULT_WEIGHTS = {
    "viral_potential": 0.25,
    "small_creator_success": 0.20,
    "growth": 0.15,
    "monetization_potential": 0.15,
    "competition_advantage": 0.10,
    "content_repeatability": 0.10,
    "trend_stability": 0.05,
}


def compute_opportunity_score(
    components: dict[str, Optional[float]],
    weights: Optional[dict[str, float]] = None,
) -> tuple[float, dict]:
    weights = weights or DEFAULT_WEIGHTS
    available = {k: v for k, v in components.items() if v is not None and k in weights}

    if not available:
        return 0.0, {"components": {}, "note": "No scoreable components available."}

    total_weight = sum(weights[k] for k in available)
    if total_weight <= 0:
        return 0.0, {"components": {}, "note": "No matching weights configured."}

    normalized_weights = {k: weights[k] / total_weight for k in available}
    score = sum(available[k] * normalized_weights[k] for k in available)
    breakdown = {
        k: {"value": round(available[k], 1), "weight": round(normalized_weights[k], 3)}
        for k in available
    }
    missing = [k for k in weights if k not in available]
    return round(float(score), 1), {"components": breakdown, "missing": missing}
