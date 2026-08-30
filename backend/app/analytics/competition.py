"""Competition / concentration analysis.

A niche where a handful of huge creators own nearly all the views is a
worse opportunity than one where many small/medium accounts are
succeeding, even at a similar total view volume — these functions turn
that idea into a reproducible number.
"""
from __future__ import annotations

import numpy as np


def gini_coefficient(values: list[float]) -> float:
    """0 = perfectly even distribution of views across creators, 1 = one
    creator holds everything."""
    if not values:
        return 0.0
    arr = np.sort(np.asarray(values, dtype=float))
    n = arr.size
    total = arr.sum()
    if total <= 0:
        return 0.0
    index = np.arange(1, n + 1)
    return float((2 * np.sum(index * arr) / (n * total)) - (n + 1) / n)


def top_share(values: list[float], top_fraction: float = 0.05) -> float:
    """Share of total volume held by the top `top_fraction` of entities."""
    if not values:
        return 0.0
    arr = np.sort(np.asarray(values, dtype=float))[::-1]
    total = arr.sum()
    if total <= 0:
        return 0.0
    k = max(1, int(np.ceil(arr.size * top_fraction)))
    return float(arr[:k].sum() / total)


def competition_advantage_score(gini: float, top5_share: float, small_creator_success_rate: float) -> float:
    """0-100, higher = more advantageous for a new/small entrant."""
    concentration_penalty = float(np.clip(0.5 * gini + 0.5 * top5_share, 0, 1))
    advantage = (1 - concentration_penalty) * 0.6 + float(np.clip(small_creator_success_rate, 0, 1)) * 0.4
    return round(float(np.clip(advantage, 0, 1) * 100), 1)
