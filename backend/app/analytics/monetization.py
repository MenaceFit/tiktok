"""Monetization fit scoring.

Virality and monetization are deliberately kept as separate axes (spec
section 21): a niche's fit for each revenue model starts from a category
prior (an *estimated* baseline drawn from general creator-economy
patterns, config.yaml `monetization_priors`) and is only upgraded to
"observed" when the actual collected captions show direct evidence
(#ad/#sponsored disclosures, product-keyword density). Nothing here
claims a specific creator's income — see `certainty` on every score.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

import numpy as np

MODEL_TYPES = ["creator_rewards", "affiliate", "product", "sponsorship", "digital_product", "service"]
DEFAULT_PRIOR = 45.0

AD_DISCLOSURE_PATTERN = re.compile(r"#ad\b|#sponsored|paid partnership|#affiliate", re.I)
PRODUCT_KEYWORD_PATTERN = re.compile(r"link in bio|discount code|use code|shop now|buy now|linked below", re.I)


def estimate_observed_signals(captions: list[Optional[str]]) -> tuple[float, float]:
    """Fraction of captions carrying an ad/affiliate disclosure, and a
    fraction mentioning product-purchase language — the only two
    monetization signals this system will ever call "observed" rather
    than "estimated"."""
    texts = [c for c in captions if c]
    if not texts:
        return 0.0, 0.0
    ad_hits = sum(1 for c in texts if AD_DISCLOSURE_PATTERN.search(c))
    product_hits = sum(1 for c in texts if PRODUCT_KEYWORD_PATTERN.search(c))
    return ad_hits / len(texts), product_hits / len(texts)


@dataclass
class ModelScore:
    model_type: str
    fit_score: float
    certainty: str  # observed | estimated | inferred | unknown
    rationale: str


def compute_monetization_scores(
    category: Optional[str],
    avg_duration_seconds: float,
    ad_disclosure_rate: float,
    product_keyword_rate: float,
    priors: dict,
) -> list[ModelScore]:
    base = priors.get(category, {}) if category else {}
    results: list[ModelScore] = []

    for model in MODEL_TYPES:
        score = float(base.get(model, DEFAULT_PRIOR))
        certainty = "estimated" if base else "unknown"
        rationale = f"Category prior for {category or 'an unclassified niche'}."

        if model in ("affiliate", "sponsorship", "product") and ad_disclosure_rate > 0.02:
            score = min(100.0, score + min(15.0, ad_disclosure_rate * 300))
            certainty = "observed"
            rationale = f"{ad_disclosure_rate:.1%} of analyzed captions carry sponsor/affiliate disclosure tags."

        if model == "creator_rewards":
            if avg_duration_seconds >= 60:
                score = min(100.0, score + 10)
                rationale += f" Average video length ({avg_duration_seconds:.0f}s) fits long-form reward-program norms."
            else:
                score = max(0.0, score - 10)
                rationale += f" Average video length ({avg_duration_seconds:.0f}s) is short-form, which limits long-form rewards fit."

        if model == "product" and product_keyword_rate > 0.05 and certainty != "observed":
            score = min(100.0, score + min(10.0, product_keyword_rate * 100))
            certainty = "inferred"

        if not category and certainty == "unknown":
            rationale = "No category classification available for this niche yet; showing an unweighted baseline only."

        results.append(ModelScore(model, round(score, 1), certainty, rationale))

    return results


def overall_monetization_score(scores: list[ModelScore]) -> float:
    if not scores:
        return 0.0
    return round(float(np.mean([s.fit_score for s in scores])), 1)
