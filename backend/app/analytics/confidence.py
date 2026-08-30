"""Confidence scoring from sample size, freshness and completeness (spec
sections 35, 38, 39). A niche report is only as trustworthy as the data
behind it, so this is always shown next to a score, never implied.
"""
from __future__ import annotations

from typing import Optional

import numpy as np

DEFAULT_SAMPLE_THRESHOLDS = {"insufficient": 100, "preliminary": 500, "reliable": 2000}
SAMPLE_LABEL_SCORE = {"insufficient_data": 0.2, "preliminary": 0.55, "reliable": 0.8, "strong": 1.0}


def sample_size_label(videos_count: int, thresholds: Optional[dict] = None) -> str:
    t = thresholds or DEFAULT_SAMPLE_THRESHOLDS
    if videos_count < t["insufficient"]:
        return "insufficient_data"
    if videos_count < t["preliminary"]:
        return "preliminary"
    if videos_count < t["reliable"]:
        return "reliable"
    return "strong"


def compute_confidence(
    videos_count: int,
    creators_count: int,
    freshness_days: float,
    missing_rate: float = 0.0,
    thresholds: Optional[dict] = None,
) -> dict:
    label = sample_size_label(videos_count, thresholds)
    size_score = SAMPLE_LABEL_SCORE[label]
    freshness_score = float(np.clip(1 - freshness_days / 30, 0, 1))
    completeness_score = float(np.clip(1 - missing_rate, 0, 1))
    creator_diversity_score = float(np.clip(creators_count / 200, 0, 1))

    overall = 100 * (
        0.5 * size_score + 0.2 * freshness_score + 0.15 * completeness_score + 0.15 * creator_diversity_score
    )

    return {
        "confidence_score": round(overall, 1),
        "sample_size_label": label,
        "basis": {
            "videos_analyzed": videos_count,
            "creators_analyzed": creators_count,
            "freshness_days": round(freshness_days, 1),
            "missing_rate": round(missing_rate, 3),
        },
    }
