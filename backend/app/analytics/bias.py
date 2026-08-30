"""Statistical bias detection (spec section 37).

Every flag here is computed from the actual dataset being analyzed —
never a generic disclaimer — so a niche report can say exactly which
biases apply to *this* sample.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from app.analytics.competition import top_share
from app.config import follower_bucket


@dataclass
class BiasFlag:
    kind: str
    severity: str  # "info" | "warning"
    message: str

    def to_dict(self) -> dict:
        return {"kind": self.kind, "severity": self.severity, "message": self.message}


def detect_bias_flags(
    video_views: list[float],
    creator_followers: list[float],
    video_age_days: list[float],
    distinct_hashtags_count: int,
) -> list[BiasFlag]:
    flags = [
        BiasFlag(
            "survivorship_bias", "info",
            "This dataset reflects currently active, discoverable accounts only — creators who deleted "
            "or privated their accounts are not observable and cannot be counted.",
        )
    ]

    if video_views:
        share = top_share(video_views, top_fraction=0.01)
        if share > 0.5:
            flags.append(BiasFlag(
                "outlier_bias", "warning",
                f"The top 1% of videos account for {share:.0%} of total views in this sample. Scores use "
                "medians/percentiles to limit their influence, but treat single mega-hits with caution.",
            ))

    if creator_followers:
        buckets = [follower_bucket(f) for f in creator_followers]
        huge_share = buckets.count("HUGE") / len(buckets)
        if huge_share > 0.35:
            flags.append(BiasFlag(
                "follower_size_bias", "warning",
                f"{huge_share:.0%} of analyzed creators fall in the HUGE (1M+) bucket — this sample may "
                "over-represent large accounts relative to the wider niche.",
            ))

    if video_age_days:
        if float(np.median(video_age_days)) < 3:
            flags.append(BiasFlag(
                "recency_bias", "info",
                "Median video age is under 3 days — growth and virality reads from this snapshot are "
                "early and may shift as videos continue to accumulate views.",
            ))

    if distinct_hashtags_count < 5:
        flags.append(BiasFlag(
            "hashtag_bias", "warning",
            f"Only {distinct_hashtags_count} distinct hashtags were observed — hashtag-based sub-niche "
            "signals are weak for this sample.",
        ))

    return flags
