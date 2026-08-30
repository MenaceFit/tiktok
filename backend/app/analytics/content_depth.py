"""Content Depth / Repeatability score (spec section 26): a niche with
thousands of viable angles is worth more than one with twenty, even at
equal current virality.
"""
from __future__ import annotations

import numpy as np


def content_depth_score(
    sub_niches_count: int,
    formats_count: int,
    hooks_count: int,
    distinct_topics_estimate: int,
) -> float:
    sub_niche_score = float(np.clip(sub_niches_count / 8, 0, 1))
    format_score = float(np.clip(formats_count / 10, 0, 1))
    hook_score = float(np.clip(hooks_count / 8, 0, 1))
    topic_score = float(np.clip(distinct_topics_estimate / 200, 0, 1))
    score = 100 * (0.35 * sub_niche_score + 0.20 * format_score + 0.15 * hook_score + 0.30 * topic_score)
    return round(float(score), 1)
