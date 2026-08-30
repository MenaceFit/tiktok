"""Niche taxonomy resolution.

A foundational module (alongside app.config) that both the providers
layer (to keep synthetic generation on-topic) and the services layer
(to classify ingested data and drive sub-niche matching) depend on —
never the other way around.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from app.config import get_taxonomy


@dataclass
class NicheContext:
    key: str
    label: str
    category: Optional[str]
    keywords: list[str] = field(default_factory=list)
    hashtags: list[str] = field(default_factory=list)
    parent_key: Optional[str] = None


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "niche"


def _match_sub_niche(q: str, parent_key: str, val: dict) -> Optional[NicheContext]:
    for sub_key, sub_val in (val.get("sub_niches") or {}).items():
        haystack = [sub_key] + [k.lower() for k in sub_val.get("keywords", [])] + \
                   [h.lower().lstrip("#") for h in sub_val.get("hashtags", [])]
        if q == sub_key or q in haystack:
            return NicheContext(
                key=f"{parent_key}__{sub_key}", label=sub_key.replace("_", " ").title(),
                category=val.get("category"), keywords=list(sub_val.get("keywords", [])),
                hashtags=list(sub_val.get("hashtags", [])), parent_key=parent_key,
            )
    return None


def resolve_niche_context(query: str, parent_hint: Optional[str] = None) -> NicheContext:
    """Match free text against the seed taxonomy in config.yaml.

    `parent_hint` disambiguates a sub-niche name that happens to collide
    with an unrelated top-level seed niche (e.g. looksmaxing's "skincare"
    sub-niche vs. the standalone top-level "skincare" niche) by checking
    that parent's own sub-niches first.

    Falls back to an ad-hoc single-keyword niche when nothing matches —
    the system never assumes an arbitrary term is a validated niche; it
    only ever reports what the resulting dataset actually shows.
    """
    q = query.strip().lower().lstrip("#")
    seed_niches = get_taxonomy().get("seed_niches", {})

    if parent_hint and parent_hint in seed_niches:
        match = _match_sub_niche(q, parent_hint, seed_niches[parent_hint])
        if match:
            return match

    # Compound "parent__sub" form (how sub-niche rows are slugged) is always
    # unambiguous, so it's checked first — this is what lets a sub-niche
    # name that collides with an unrelated top-level niche (e.g.
    # looksmaxing's "skincare" vs. the standalone top-level "skincare")
    # resolve correctly via the query string alone, with no extra plumbing
    # needed through the provider interface.
    if "__" in q:
        left, _, right = q.partition("__")
        if left in seed_niches:
            match = _match_sub_niche(right, left, seed_niches[left])
            if match:
                return match

    if q.replace(" ", "_") in seed_niches:
        key = q.replace(" ", "_")
        val = seed_niches[key]
        return NicheContext(key=key, label=key.replace("_", " ").title(), category=val.get("category"),
                             keywords=list(val.get("keywords", [])), hashtags=list(val.get("hashtags", [])))

    for key, val in seed_niches.items():
        match = _match_sub_niche(q, key, val)
        if match:
            return match

    for key, val in seed_niches.items():
        haystack = [key] + [k.lower() for k in val.get("keywords", [])] + \
                   [h.lower().lstrip("#") for h in val.get("hashtags", [])]
        if q in haystack or any(q in h for h in haystack):
            return NicheContext(key=key, label=key.replace("_", " ").title(), category=val.get("category"),
                                 keywords=list(val.get("keywords", [])), hashtags=list(val.get("hashtags", [])))

    slug = slugify(q)
    return NicheContext(key=slug, label=query.strip().title(), category=None, keywords=[q], hashtags=[f"#{slug}"])


def get_sub_niche_taxonomy(parent_key: str) -> dict:
    """Known sub-niche keyword taxonomy for a top-level seed niche, used by
    the clustering-based sub-niche detector to label clusters when possible."""
    seed_niches = get_taxonomy().get("seed_niches", {})
    return (seed_niches.get(parent_key) or {}).get("sub_niches") or {}
