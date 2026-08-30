"""Growth rate and trend stability from niche snapshot history.

Growth can only be computed from at least two time-separated snapshots
of the same niche — with fewer, the honest answer is "insufficient
data", never a guess.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

import numpy as np


@dataclass
class GrowthResult:
    growth_rate: Optional[float]
    label: str
    basis: str


def compute_growth(history: list[tuple[date, float]]) -> GrowthResult:
    if len(history) < 2:
        return GrowthResult(None, "insufficient_data", f"{len(history)} snapshot(s) collected — need at least 2")
    ordered = sorted(history, key=lambda x: x[0])
    prev_value = ordered[-2][1]
    curr_value = ordered[-1][1]
    if prev_value <= 0:
        return GrowthResult(None, "insufficient_data", "previous snapshot had zero volume")
    rate = (curr_value - prev_value) / prev_value
    if rate >= 0.30:
        label = "exploding"
    elif rate >= 0.10:
        label = "growing"
    elif rate >= -0.10:
        label = "stable"
    else:
        label = "declining"
    return GrowthResult(round(rate, 4), label, f"{len(ordered)} snapshots; last two: {prev_value:.0f} -> {curr_value:.0f}")


def growth_rate_to_score(rate: Optional[float]) -> Optional[float]:
    """Squash an unbounded growth rate into a 0-100 score centered at 50
    for 0% growth, via tanh — monotonic, and never needs a hard cap."""
    if rate is None:
        return None
    return round(float(np.clip(50 + 50 * np.tanh(rate), 0, 100)), 1)


def trend_stability_score(history: list[tuple[date, float]]) -> tuple[float, str]:
    if len(history) < 3:
        return 50.0, "insufficient_data"
    values = [v for _, v in sorted(history, key=lambda x: x[0])]
    rates = [(values[i] - values[i - 1]) / values[i - 1] for i in range(1, len(values)) if values[i - 1] > 0]
    if not rates:
        return 50.0, "insufficient_data"
    cv = float(np.std(rates) / (abs(np.mean(rates)) + 1e-9))
    score = float(np.clip(100 * (1 / (1 + cv)), 0, 100))
    return round(score, 1), "computed"
