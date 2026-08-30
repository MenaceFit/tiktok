"""The analytics -> scoring pipeline for a single niche.

`recompute_metrics_for_niche` is the write path: it (re)computes every
per-video and per-creator metric from the raw ingested rows, rolls them
up into a dated NicheMetrics snapshot, and stores per-model monetization
scores. `build_niche_report` is the read path used by the API: it loads
the latest snapshot plus a few cheap on-demand views (sub-niches,
patterns, best formats/hooks, small-creator proof) without re-deriving
the expensive per-creator statistics.
"""
from __future__ import annotations

import datetime as dt
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date

import numpy as np
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.analytics import metrics
from app.analytics.bias import detect_bias_flags
from app.analytics.competition import competition_advantage_score, gini_coefficient, top_share
from app.analytics.confidence import compute_confidence
from app.analytics.content_depth import content_depth_score
from app.analytics.creator_scoring import (
    compute_view_threshold_rates,
    small_creator_virality_score,
    viral_potential_score,
)
from app.analytics.distribution import coefficient_of_variation, compute_distribution
from app.analytics.growth import compute_growth, growth_rate_to_score, trend_stability_score
from app.analytics.monetization import compute_monetization_scores, estimate_observed_signals, overall_monetization_score
from app.analytics.niche_score import compute_opportunity_score
from app.analytics.outliers import detect_outliers
from app.analytics.patterns import detect_patterns
from app.analytics.subniches import detect_sub_niches
from app.config import follower_bucket, get_taxonomy
from app.database.models import Creator, CreatorMetrics, Hashtag, MonetizationModel, Niche, NicheMetrics, Video, VideoMetrics
from app.services.errors import InsufficientDataError
from app.taxonomy import get_sub_niche_taxonomy

PRIORITY_BUCKET = "SMALL"


def _priority_bucket_bounds() -> tuple[float, float]:
    bounds = get_taxonomy()["follower_buckets"][PRIORITY_BUCKET]
    return float(bounds["min"] or 0), float(bounds["max"] or bounds["min"] * 5)


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


@dataclass
class NicheDataset:
    videos: list[Video] = field(default_factory=list)
    creators_by_id: dict[str, Creator] = field(default_factory=dict)
    videos_by_creator: dict[str, list[Video]] = field(default_factory=dict)

    @property
    def all_views(self) -> list[float]:
        return [v.views for v in self.videos]

    @property
    def captions(self) -> list[str]:
        return [v.caption or "" for v in self.videos]


def _load_niche_dataset(db: Session, niche_id: int) -> NicheDataset:
    rows = (
        db.query(Video, Creator)
        .join(Creator, Video.creator_id == Creator.creator_id)
        .filter(Video.niche_id == niche_id)
        .all()
    )
    dataset = NicheDataset()
    videos_by_creator: dict[str, list[Video]] = defaultdict(list)
    for video, creator in rows:
        dataset.videos.append(video)
        dataset.creators_by_id[creator.creator_id] = creator
        videos_by_creator[creator.creator_id].append(video)
    dataset.videos_by_creator = dict(videos_by_creator)
    return dataset


def _compute_creator_and_video_metrics(
    db: Session, creator: Creator, videos: list[Video], niche_median: float, niche_p90: float,
    priority_bounds: tuple[float, float], existing_video_metrics: dict[str, VideoMetrics],
    existing_creator_metrics: dict[str, CreatorMetrics],
) -> CreatorMetrics:
    views = [v.views for v in videos]
    dist = compute_distribution(views)
    outlier_results = detect_outliers(views)

    for video, outlier in zip(videos, outlier_results):
        vm = existing_video_metrics.get(video.video_id)
        if vm is None:
            vm = VideoMetrics(video_id=video.video_id)
            db.add(vm)
            existing_video_metrics[video.video_id] = vm
        age_days = metrics.age_in_days(video.posted_at)
        vpd = metrics.views_per_day(video.views, video.posted_at)
        vm.views_per_follower = metrics.viral_multiple(video.views, creator.followers)
        vm.viral_multiple = vm.views_per_follower
        vm.likes_per_view = metrics.likes_per_view(video.likes, video.views)
        vm.comments_per_view = metrics.comments_per_view(video.comments, video.views)
        vm.shares_per_view = metrics.shares_per_view(video.shares, video.views)
        vm.engagement_rate = metrics.engagement_rate(video.likes, video.comments, video.shares, video.views)
        vm.age_days = age_days
        vm.views_per_day = vpd
        vm.velocity_category = metrics.velocity_category(vpd)
        vm.is_outlier = bool(outlier["is_outlier"])
        vm.outlier_score = outlier["outlier_score"]
        vm.duration_bucket = metrics.duration_bucket(video.duration_seconds)
        vm.computed_at = _utcnow()

    views_per_follower_list = [metrics.viral_multiple(v.views, creator.followers) for v in videos]
    shares_per_view_list = [metrics.shares_per_view(v.shares, v.views) for v in videos]
    rates = compute_view_threshold_rates(views)

    cm = existing_creator_metrics.get(creator.creator_id)
    if cm is None:
        cm = CreatorMetrics(creator_id=creator.creator_id)
        db.add(cm)
        existing_creator_metrics[creator.creator_id] = cm

    cm.videos_analyzed = dist["count"]
    cm.median_views, cm.mean_views = dist["median"], dist["mean"]
    cm.p25_views, cm.p75_views = dist["p25"], dist["p75"]
    cm.p90_views, cm.p95_views, cm.p99_views, cm.max_views = dist["p90"], dist["p95"], dist["p99"], dist["max"]
    cm.mean_likes = float(np.mean([v.likes for v in videos]))
    cm.median_likes = float(np.median([v.likes for v in videos]))
    cm.mean_comments = float(np.mean([v.comments for v in videos]))
    cm.mean_shares = float(np.mean([v.shares for v in videos]))
    cm.mean_engagement_rate = float(np.mean(
        [metrics.engagement_rate(v.likes, v.comments, v.shares, v.views) for v in videos]
    ))
    cm.views_per_follower_avg = float(np.mean(views_per_follower_list))
    cm.rate_100k, cm.rate_500k = rates["rate_100000"], rates["rate_500000"]
    cm.rate_1m, cm.rate_5m, cm.rate_10m = rates["rate_1000000"], rates["rate_5000000"], rates["rate_10000000"]
    cm.outlier_score_max = max((o["outlier_score"] for o in outlier_results), default=0.0)
    cm.consistency_score = coefficient_of_variation(views)

    scv = small_creator_virality_score(
        followers=creator.followers, videos_analyzed=dist["count"], median_views=dist["median"],
        p90_views=dist["p90"], niche_median_views=niche_median, niche_p90_views=niche_p90,
        rate_100k=cm.rate_100k, rate_500k=cm.rate_500k, rate_1m=cm.rate_1m,
        views_per_follower_avg=cm.views_per_follower_avg,
        shares_per_view_avg=float(np.mean(shares_per_view_list)),
        consistency_cv=cm.consistency_score, priority_bucket_bounds=priority_bounds,
    )
    cm.small_creator_virality_score = scv["score"]
    max_multiple = max(views_per_follower_list, default=0.0)
    cm.is_hidden_winner = bool(creator.followers < priority_bounds[1] and max_multiple >= 50.0)
    cm.computed_at = _utcnow()
    return cm


def _aware(value: dt.datetime) -> dt.datetime:
    return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)


def _update_hashtag_opportunities(db: Session, niche: Niche, dataset: NicheDataset, niche_median: float) -> None:
    """Hashtag Opportunity Score (spec section 16): never just a volume
    ranking — a big hashtag with heavy concentration among a few huge
    creators can score below a smaller one where small creators are
    genuinely breaking through."""
    by_tag: dict[str, list[Video]] = defaultdict(list)
    for v in dataset.videos:
        for tag in (v.hashtags or []):
            by_tag[tag].append(v)

    now = _utcnow()
    recent_cutoff = now - dt.timedelta(days=7)

    for tag, videos in by_tag.items():
        views = [v.views for v in videos]
        dist = compute_distribution(views)
        per_creator_views: dict[str, float] = defaultdict(float)
        for v in videos:
            per_creator_views[v.creator_id] += v.views
        gini = gini_coefficient(list(per_creator_views.values()))

        small_bucket_videos = [
            v for v in videos if dataset.creators_by_id.get(v.creator_id)
            and follower_bucket(dataset.creators_by_id[v.creator_id].followers) == PRIORITY_BUCKET
        ]
        small_creator_perf = (
            sum(1 for v in small_bucket_videos if v.views >= 100_000) / len(small_bucket_videos)
            if small_bucket_videos else 0.0
        )
        recency_share = sum(1 for v in videos if _aware(v.collected_at) >= recent_cutoff) / len(videos)
        median_ratio_score = min(1.0, dist["median"] / (niche_median * 2)) if niche_median > 0 else 0.0
        opportunity = 100 * (0.35 * median_ratio_score + 0.40 * small_creator_perf + 0.25 * (1 - gini))

        row = db.query(Hashtag).filter_by(tag=tag).one_or_none()
        if row is None:
            row = Hashtag(tag=tag, first_seen=now)
            db.add(row)
        row.niche_id = niche.id
        row.videos_count = len(videos)
        row.creators_count = len({v.creator_id for v in videos})
        row.median_views = dist["median"]
        row.growth_rate = round(recency_share, 3)  # recency proxy until multi-day snapshots accumulate
        row.competition_score = round(gini * 100, 1)
        row.small_creator_performance = round(small_creator_perf * 100, 1)
        row.opportunity_score = round(opportunity, 1)
        row.last_seen = now
        row.computed_at = now


def _store_monetization_models(db: Session, niche_id: int, scores) -> None:
    for s in scores:
        row = db.query(MonetizationModel).filter_by(niche_id=niche_id, model_type=s.model_type).one_or_none()
        if row is None:
            row = MonetizationModel(niche_id=niche_id, model_type=s.model_type)
            db.add(row)
        row.fit_score = s.fit_score
        row.certainty = s.certainty
        row.rationale = s.rationale
        row.computed_at = _utcnow()


def _load_growth_history(db: Session, niche_id: int) -> list[tuple[date, float]]:
    rows = (
        db.query(NicheMetrics.snapshot_date, NicheMetrics.videos_analyzed)
        .filter(NicheMetrics.niche_id == niche_id)
        .order_by(NicheMetrics.snapshot_date.asc())
        .all()
    )
    return [(r[0], float(r[1])) for r in rows]


def recompute_metrics_for_niche(db: Session, niche: Niche) -> NicheMetrics:
    dataset = _load_niche_dataset(db, niche.id)
    if not dataset.videos:
        raise InsufficientDataError(f"No videos ingested yet for niche '{niche.name}'. Run a scan first.")

    priority_bounds = _priority_bucket_bounds()
    niche_dist = compute_distribution(dataset.all_views)

    # Bulk-preload existing metrics rows once (spec section 56) instead of a
    # SELECT per video/creator inside the loop below.
    video_ids = [v.video_id for v in dataset.videos]
    existing_video_metrics = {
        vm.video_id: vm for vm in db.query(VideoMetrics).filter(VideoMetrics.video_id.in_(video_ids)).all()
    }
    existing_creator_metrics = {
        cm.creator_id: cm for cm in
        db.query(CreatorMetrics).filter(CreatorMetrics.creator_id.in_(dataset.creators_by_id.keys())).all()
    }

    per_creator_total_views: list[float] = []
    small_bucket_metrics: list[CreatorMetrics] = []
    formats_seen: set[str] = set()
    hooks_seen: set[str] = set()
    hashtags_seen: set[str] = set()

    for creator_id, videos in dataset.videos_by_creator.items():
        creator = dataset.creators_by_id[creator_id]
        cm = _compute_creator_and_video_metrics(
            db, creator, videos, niche_dist["median"], niche_dist["p90"], priority_bounds,
            existing_video_metrics, existing_creator_metrics,
        )
        per_creator_total_views.append(float(sum(v.views for v in videos)))
        if follower_bucket(creator.followers) == PRIORITY_BUCKET:
            small_bucket_metrics.append(cm)
        for v in videos:
            if v.format:
                formats_seen.add(v.format)
            if v.hook_type:
                hooks_seen.add(v.hook_type)
            for h in (v.hashtags or []):
                hashtags_seen.add(h)

    db.flush()

    rates = compute_view_threshold_rates(dataset.all_views)
    viral_potential = viral_potential_score(rates)

    if small_bucket_metrics:
        small_creator_success_score = round(float(np.mean([cm.small_creator_virality_score for cm in small_bucket_metrics])), 1)
        small_creator_success_rate = float(np.mean([1.0 if cm.rate_100k > 0 else 0.0 for cm in small_bucket_metrics]))
    else:
        small_creator_success_score = None
        small_creator_success_rate = 0.0

    gini = gini_coefficient(per_creator_total_views)
    top5 = top_share(per_creator_total_views, 0.05)
    competition = competition_advantage_score(gini, top5, small_creator_success_rate)

    parent_key = niche.slug.split("__")[0]
    clusters = detect_sub_niches(dataset.captions, dataset.all_views, known_sub_niches=get_sub_niche_taxonomy(parent_key))
    content_depth = _content_depth(clusters, formats_seen, hooks_seen, hashtags_seen)
    _update_hashtag_opportunities(db, niche, dataset, niche_dist["median"])

    avg_duration = float(np.mean([v.duration_seconds for v in dataset.videos]))
    ad_rate, product_rate = estimate_observed_signals(dataset.captions)
    priors = get_taxonomy().get("monetization_priors", {})
    model_scores = compute_monetization_scores(niche.category, avg_duration, ad_rate, product_rate, priors)
    monetization_overall = overall_monetization_score(model_scores)
    _store_monetization_models(db, niche.id, model_scores)

    history = _load_growth_history(db, niche.id) + [(date.today(), float(len(dataset.videos)))]
    growth = compute_growth(history)
    stability_score, _ = trend_stability_score(history)

    bias_flags = detect_bias_flags(
        dataset.all_views,
        [c.followers for c in dataset.creators_by_id.values()],
        [metrics.age_in_days(v.posted_at) for v in dataset.videos],
        len(hashtags_seen),
    )

    freshest = max((v.collected_at for v in dataset.videos), default=_utcnow())
    if freshest.tzinfo is None:
        freshest = freshest.replace(tzinfo=dt.timezone.utc)
    freshness_days = max((_utcnow() - freshest).total_seconds() / 86400, 0.0)
    missing_region = sum(1 for c in dataset.creators_by_id.values() if not c.region)
    missing_rate = missing_region / max(len(dataset.creators_by_id), 1)
    confidence = compute_confidence(len(dataset.videos), len(dataset.creators_by_id), freshness_days, missing_rate)

    opportunity_score, breakdown = compute_opportunity_score({
        "viral_potential": viral_potential,
        "small_creator_success": small_creator_success_score,
        "growth": growth_rate_to_score(growth.growth_rate),
        "monetization_potential": monetization_overall,
        "competition_advantage": competition,
        "content_repeatability": content_depth,
        "trend_stability": stability_score,
    })

    nm = db.query(NicheMetrics).filter_by(niche_id=niche.id, snapshot_date=date.today()).one_or_none()
    if nm is None:
        nm = NicheMetrics(niche_id=niche.id, snapshot_date=date.today())
        db.add(nm)

    nm.creators_analyzed = len(dataset.creators_by_id)
    nm.videos_analyzed = len(dataset.videos)
    nm.mean_views, nm.median_views = niche_dist["mean"], niche_dist["median"]
    nm.p90_views, nm.p95_views, nm.p99_views, nm.max_views = niche_dist["p90"], niche_dist["p95"], niche_dist["p99"], niche_dist["max"]
    nm.mean_likes = float(np.mean([v.likes for v in dataset.videos]))
    nm.median_likes = float(np.median([v.likes for v in dataset.videos]))
    nm.mean_comments = float(np.mean([v.comments for v in dataset.videos]))
    nm.mean_shares = float(np.mean([v.shares for v in dataset.videos]))
    nm.mean_engagement_rate = float(np.mean(
        [metrics.engagement_rate(v.likes, v.comments, v.shares, v.views) for v in dataset.videos]
    ))
    nm.views_per_follower_ratio = float(np.mean([
        metrics.viral_multiple(v.views, dataset.creators_by_id[v.creator_id].followers) for v in dataset.videos
    ]))
    nm.viral_video_rate = rates["rate_100000"]
    nm.million_view_rate = rates["rate_1000000"]
    nm.small_creators_count = len(small_bucket_metrics)
    nm.small_creators_with_1m_video = sum(1 for cm in small_bucket_metrics if cm.rate_1m > 0)
    nm.growth_rate = growth.growth_rate
    nm.competition_score = competition
    nm.small_creator_success_score = small_creator_success_score or 0.0
    nm.content_depth_score = content_depth
    nm.monetization_score = monetization_overall
    nm.trend_stability_score = stability_score
    nm.opportunity_score = opportunity_score
    nm.opportunity_components = breakdown
    nm.confidence_score = confidence["confidence_score"]
    nm.confidence_label = confidence["sample_size_label"]
    nm.sample_size_label = confidence["sample_size_label"]
    nm.warnings = [f.to_dict() for f in bias_flags]
    nm.computed_at = _utcnow()

    db.commit()
    return nm


def _content_depth(clusters, formats_seen, hooks_seen, hashtags_seen) -> float:
    return content_depth_score(len(clusters), len(formats_seen), len(hooks_seen), len(hashtags_seen))


def _aggregate_by_key(videos: list[Video], key, min_count: int = 5) -> list[dict]:
    groups: dict[str, list[float]] = defaultdict(list)
    for v in videos:
        k = key(v)
        if k:
            groups[k].append(v.views)
    results = [
        {"name": k, "count": len(vs), "median_views": float(np.median(vs))}
        for k, vs in groups.items() if len(vs) >= min_count
    ]
    results.sort(key=lambda r: r["median_views"], reverse=True)
    return results


def _small_creator_proof(db: Session, niche_id: int, limit: int = 10) -> list[dict]:
    bounds = _priority_bucket_bounds()
    rows = (
        db.query(Creator, CreatorMetrics)
        .join(CreatorMetrics, Creator.creator_id == CreatorMetrics.creator_id)
        .join(Video, Video.creator_id == Creator.creator_id)
        .filter(Video.niche_id == niche_id, Creator.followers >= bounds[0], Creator.followers <= bounds[1])
        .distinct()
        .order_by(CreatorMetrics.small_creator_virality_score.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "username": c.username, "followers": c.followers, "median_views": round(cm.median_views),
            "p90_views": round(cm.p90_views), "viral_video_rate": round(cm.rate_100k, 3),
            "million_view_rate": round(cm.rate_1m, 3), "small_creator_virality_score": cm.small_creator_virality_score,
            "is_hidden_winner": cm.is_hidden_winner,
        }
        for c, cm in rows
    ]


def build_niche_report(db: Session, niche: Niche) -> dict:
    nm = (
        db.query(NicheMetrics)
        .filter_by(niche_id=niche.id)
        .order_by(NicheMetrics.snapshot_date.desc())
        .first()
    )
    if nm is None:
        raise InsufficientDataError(f"No metrics computed yet for niche '{niche.name}'. Run a scan first.")

    dataset = _load_niche_dataset(db, niche.id)
    parent_key = niche.slug.split("__")[0]
    clusters = detect_sub_niches(dataset.captions, dataset.all_views, known_sub_niches=get_sub_niche_taxonomy(parent_key))
    top_sub_niches = [
        {"label": c.label, "video_count": c.video_count, "median_views": round(c.median_views), "top_terms": c.top_terms}
        for c in clusters[:8]
    ]

    pattern_records = [
        {
            "format": v.format or "uncategorized",
            "hook_type": v.hook_type or "uncategorized",
            "duration_bucket": metrics.duration_bucket(v.duration_seconds),
            "views": v.views,
        }
        for v in dataset.videos
    ]
    patterns = detect_patterns(pattern_records)

    monetization_models = db.query(MonetizationModel).filter_by(niche_id=niche.id).all()
    top_hashtags = (
        db.query(Hashtag)
        .filter_by(niche_id=niche.id)
        .order_by(Hashtag.opportunity_score.desc())
        .limit(10)
        .all()
    )

    return {
        "niche": {"id": niche.id, "slug": niche.slug, "name": niche.name, "category": niche.category,
                  "is_sub_niche": niche.is_sub_niche},
        "opportunity_score": nm.opportunity_score,
        "opportunity_components": nm.opportunity_components,
        "market_status": _market_status_label(nm),
        "dataset": {"creators_analyzed": nm.creators_analyzed, "videos_analyzed": nm.videos_analyzed},
        "virality": {
            "median_views": round(nm.median_views), "p90": round(nm.p90_views), "p95": round(nm.p95_views),
            "p99": round(nm.p99_views), "max_views": round(nm.max_views), "mean_views": round(nm.mean_views),
            "viral_video_rate": round(nm.viral_video_rate, 3), "million_view_rate": round(nm.million_view_rate, 3),
        },
        "small_creator_success": {
            "small_creators_count": nm.small_creators_count,
            "small_creators_with_1m_video": nm.small_creators_with_1m_video,
            "score": round(nm.small_creator_success_score, 1),
            "proof": _small_creator_proof(db, niche.id),
        },
        "growth": {
            "rate": nm.growth_rate,
            "label": growth_label(nm.growth_rate),
            "trend_stability_score": nm.trend_stability_score,
        },
        "competition": {"advantage_score": nm.competition_score},
        "content_depth": {"score": nm.content_depth_score, "top_sub_niches": top_sub_niches},
        "monetization": {
            "overall_score": nm.monetization_score,
            "models": [
                {"model_type": m.model_type, "fit_score": m.fit_score, "certainty": m.certainty, "rationale": m.rationale}
                for m in monetization_models
            ],
        },
        "best_formats": (best_formats := _aggregate_by_key(dataset.videos, lambda v: v.format)[:5]),
        "best_hooks": (best_hooks := _aggregate_by_key(dataset.videos, lambda v: v.hook_type)[:5]),
        "detected_patterns": patterns[:10],
        "top_hashtags": [
            {"tag": h.tag, "videos_count": h.videos_count, "creators_count": h.creators_count,
             "median_views": round(h.median_views), "competition_score": h.competition_score,
             "small_creator_performance": h.small_creator_performance, "opportunity_score": h.opportunity_score}
            for h in top_hashtags
        ],
        "content_ideas": generate_content_ideas(top_sub_niches, best_formats, best_hooks, niche.name),
        "warnings": nm.warnings,
        "confidence": {"score": nm.confidence_score, "label": nm.sample_size_label},
        "computed_at": nm.computed_at.isoformat(),
    }


IDEA_TEMPLATES = [
    "A {format} video giving a {hook}-style take on {topic}",
    "Use a {hook} hook to open a {format} about {topic}",
    "Turn {topic} into a short {format} series with a {hook} opening",
    "A {format} comparing two approaches to {topic}, framed as a {hook}",
]


def generate_content_ideas(top_sub_niches: list[dict], best_formats: list[dict], best_hooks: list[dict],
                            fallback_topic: str, n: int = 20) -> list[str]:
    """Recombine observed sub-niche topics with the best-performing formats
    and hooks into original angles — principles extracted from the data,
    never a copy of any specific video (spec section 27)."""
    topics = [c["label"] for c in top_sub_niches] or [fallback_topic]
    formats = [f["name"].replace("_", " ") for f in best_formats] or ["facecam"]
    hooks = [h["name"].replace("_", " ") for h in best_hooks] or ["question"]

    ideas: list[str] = []
    i = 0
    while len(ideas) < n and i < n * 4:
        topic = topics[i % len(topics)]
        fmt = formats[i % len(formats)]
        hook = hooks[i % len(hooks)]
        template = IDEA_TEMPLATES[i % len(IDEA_TEMPLATES)]
        idea = template.format(format=fmt, hook=hook, topic=topic)
        if idea not in ideas:
            ideas.append(idea)
        i += 1
    return ideas[:n]


def _latest_metrics_query(db: Session):
    latest_dates = (
        db.query(NicheMetrics.niche_id, func.max(NicheMetrics.snapshot_date).label("max_date"))
        .group_by(NicheMetrics.niche_id)
        .subquery()
    )
    return (
        db.query(Niche, NicheMetrics)
        .join(NicheMetrics, Niche.id == NicheMetrics.niche_id)
        .join(latest_dates, (NicheMetrics.niche_id == latest_dates.c.niche_id)
              & (NicheMetrics.snapshot_date == latest_dates.c.max_date))
    )


def _niche_summary(niche: Niche, nm: NicheMetrics) -> dict:
    is_hidden = bool(
        nm.small_creator_success_score and nm.small_creator_success_score > 65
        and nm.competition_score and nm.competition_score > 55
        and nm.opportunity_score < 80
    )
    return {
        "id": niche.id, "slug": niche.slug, "name": niche.name, "category": niche.category,
        "is_sub_niche": niche.is_sub_niche, "opportunity_score": nm.opportunity_score,
        "confidence_label": nm.sample_size_label, "creators_analyzed": nm.creators_analyzed,
        "videos_analyzed": nm.videos_analyzed, "growth_rate": nm.growth_rate,
        "million_view_rate": round(nm.million_view_rate, 3), "viral_video_rate": round(nm.viral_video_rate, 3),
        "small_creator_success_score": nm.small_creator_success_score,
        "monetization_score": nm.monetization_score, "competition_advantage_score": nm.competition_score,
        "is_hidden_opportunity": is_hidden, "computed_at": nm.computed_at.isoformat(),
    }


SORT_FIELDS = {
    "opportunity_score": NicheMetrics.opportunity_score,
    "growth": NicheMetrics.growth_rate,
    "viral": NicheMetrics.million_view_rate,
    "monetization": NicheMetrics.monetization_score,
    "small_creator_success": NicheMetrics.small_creator_success_score,
    "competition": NicheMetrics.competition_score,
}


def list_niches(
    db: Session, category: str = None, sort_by: str = "opportunity_score", limit: int = 50, offset: int = 0,
) -> dict:
    query = _latest_metrics_query(db)
    if category:
        query = query.filter(Niche.category == category)
    sort_col = SORT_FIELDS.get(sort_by, NicheMetrics.opportunity_score)
    total = query.count()
    rows = query.order_by(sort_col.desc()).offset(offset).limit(limit).all()
    return {"total": total, "offset": offset, "limit": limit, "items": [_niche_summary(n, nm) for n, nm in rows]}


def compare_niches(db: Session, niche_ids: list[int]) -> dict:
    rows = _latest_metrics_query(db).filter(Niche.id.in_(niche_ids)).all()
    by_id = {n.id: _niche_summary(n, nm) for n, nm in rows}
    return {"items": [by_id[i] for i in niche_ids if i in by_id],
            "missing": [i for i in niche_ids if i not in by_id]}


def get_dashboard_summary(db: Session, limit_per_section: int = 5) -> dict:
    all_rows = _latest_metrics_query(db).all()
    summaries = [_niche_summary(n, nm) for n, nm in all_rows]

    def top(key, reverse=True, predicate=None):
        pool = [s for s in summaries if predicate(s)] if predicate else summaries
        pool = [s for s in pool if s.get(key) is not None]
        return sorted(pool, key=lambda s: s[key], reverse=reverse)[:limit_per_section]

    return {
        "top_emerging_niches": top("growth_rate"),
        "best_small_creator_niches": top("small_creator_success_score"),
        "best_monetizable_niches": top("monetization_score"),
        "fastest_growing_niches": top("growth_rate"),
        "most_viral_niches": top("million_view_rate"),
        "hidden_opportunities": top("small_creator_success_score", predicate=lambda s: s["is_hidden_opportunity"]),
    }


def growth_label(rate) -> str:
    if rate is None:
        return "insufficient_data"
    if rate >= 0.30:
        return "exploding"
    if rate >= 0.10:
        return "growing"
    if rate >= -0.10:
        return "stable"
    return "declining"


def _market_status_label(nm: NicheMetrics) -> str:
    if nm.growth_rate is None:
        return "unknown"
    return growth_label(nm.growth_rate)
