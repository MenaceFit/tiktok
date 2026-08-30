"""Sub-niche detection via TF-IDF + KMeans clustering of caption/hashtag
text (a lexical proxy for semantic similarity that needs no external
embedding model/network call). Clusters are matched against the known
taxonomy in config.yaml where possible, and otherwise labeled by their
own top terms rather than forced into a predefined bucket.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer

MIN_VIDEOS_TO_CLUSTER = 20


@dataclass
class SubNicheCluster:
    label: str
    video_indices: list[int] = field(default_factory=list)
    top_terms: list[str] = field(default_factory=list)
    video_count: int = 0
    median_views: float = 0.0


def _match_known_subniche(top_terms: list[str], known_sub_niches: Optional[dict]) -> Optional[str]:
    if not known_sub_niches:
        return None
    terms_lower = [t.lower() for t in top_terms]
    best_key, best_score = None, 0
    for key, val in known_sub_niches.items():
        keywords = [k.lower() for k in val.get("keywords", [])]
        score = sum(1 for t in terms_lower if any(kw in t or t in kw for kw in keywords))
        if score > best_score:
            best_key, best_score = key, score
    return best_key.replace("_", " ").title() if best_key and best_score > 0 else None


def detect_sub_niches(
    texts: list[str],
    views: list[float],
    k: Optional[int] = None,
    known_sub_niches: Optional[dict] = None,
) -> list[SubNicheCluster]:
    if len(texts) < MIN_VIDEOS_TO_CLUSTER:
        return []

    vectorizer = TfidfVectorizer(max_features=500, stop_words="english", ngram_range=(1, 2), min_df=2)
    try:
        matrix = vectorizer.fit_transform(texts)
    except ValueError:
        return []
    if matrix.shape[1] == 0:
        return []

    k = k or int(np.clip(len(texts) // 40, 3, 10))
    k = min(k, len(texts))
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    labels = km.fit_predict(matrix)
    terms = np.array(vectorizer.get_feature_names_out())

    clusters = []
    for cluster_id in range(k):
        idx = [i for i, lab in enumerate(labels) if lab == cluster_id]
        if not idx:
            continue
        center = km.cluster_centers_[cluster_id]
        ranked_idx = np.argsort(center)[::-1]
        top_terms: list[str] = []
        for i in ranked_idx:
            if center[i] <= 0 or len(top_terms) >= 8:
                break
            term = str(terms[i])
            # skip near-duplicate n-grams (e.g. "step" once "step step" is in)
            if any(term in kept or kept in term for kept in top_terms):
                continue
            top_terms.append(term)
        label = _match_known_subniche(top_terms, known_sub_niches) or (
            f"Cluster: {', '.join(top_terms[:3])}" if top_terms else f"Cluster {cluster_id}"
        )
        cluster_views = [views[i] for i in idx if i < len(views)]
        clusters.append(SubNicheCluster(
            label=label, video_indices=idx, top_terms=top_terms, video_count=len(idx),
            median_views=float(np.median(cluster_views)) if cluster_views else 0.0,
        ))

    clusters.sort(key=lambda c: c.video_count, reverse=True)
    return clusters
