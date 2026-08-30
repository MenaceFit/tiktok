from app.analytics.creator_scoring import (
    million_view_rate,
    rate_above_threshold,
    small_creator_virality_score,
    viral_video_rate,
)


def test_viral_video_rate_matches_spec_example():
    views = [50_000] * 80 + [150_000] * 20  # 20/100 videos above 100k
    assert viral_video_rate(views, threshold=100_000) == 0.2


def test_million_view_rate_matches_spec_example():
    views = [200_000] * 92 + [1_500_000] * 8  # 8/100 above 1M
    assert million_view_rate(views) == 0.08


def test_rate_above_threshold_empty_list():
    assert rate_above_threshold([], 100_000) == 0.0


def test_small_creator_outranks_one_hit_giant():
    """Spec section 9's explicit requirement: a 15k-follower account with 8
    videos above 500k must score higher than a 5M-follower account whose
    only strong result is a single 3M video."""
    small_creator = small_creator_virality_score(
        followers=15_000,
        videos_analyzed=60,
        median_views=45_000,
        p90_views=520_000,
        niche_median_views=20_000,
        niche_p90_views=200_000,
        rate_100k=0.30,
        rate_500k=0.13,
        rate_1m=0.03,
        views_per_follower_avg=1.8,
        shares_per_view_avg=0.015,
        consistency_cv=0.9,
    )
    giant_one_hit = small_creator_virality_score(
        followers=5_000_000,
        videos_analyzed=60,
        median_views=40_000,
        p90_views=90_000,
        niche_median_views=20_000,
        niche_p90_views=200_000,
        rate_100k=0.02,
        rate_500k=0.0,
        rate_1m=0.0,
        views_per_follower_avg=0.02,
        shares_per_view_avg=0.001,
        consistency_cv=3.5,
    )
    assert small_creator["score"] > giant_one_hit["score"]


def test_small_creator_score_components_sum_to_score():
    result = small_creator_virality_score(
        followers=20_000, videos_analyzed=50, median_views=80_000, p90_views=600_000,
        niche_median_views=20_000, niche_p90_views=200_000, rate_100k=0.25, rate_500k=0.1,
        rate_1m=0.02, views_per_follower_avg=2.0, shares_per_view_avg=0.02, consistency_cv=0.5,
    )
    weighted_sum = sum(result["components"][k] * result["weights"][k] for k in result["weights"])
    assert abs(result["score"] - round(100 * weighted_sum, 1)) < 0.05
