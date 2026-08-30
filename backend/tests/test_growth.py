from datetime import date, timedelta

from app.analytics.growth import compute_growth, trend_stability_score


def test_growth_insufficient_with_one_snapshot():
    result = compute_growth([(date.today(), 1000)])
    assert result.growth_rate is None
    assert result.label == "insufficient_data"


def test_growth_matches_spec_example():
    # Spec section 18: 50k -> 90k -> 180k is described as "significant growth"
    history = [
        (date.today() - timedelta(days=60), 50_000),
        (date.today() - timedelta(days=30), 90_000),
        (date.today(), 180_000),
    ]
    result = compute_growth(history)
    assert result.growth_rate == 1.0  # (180k-90k)/90k
    assert result.label == "exploding"


def test_growth_declining():
    history = [(date.today() - timedelta(days=30), 1000), (date.today(), 700)]
    result = compute_growth(history)
    assert result.label == "declining"


def test_trend_stability_insufficient_with_two_points():
    score, label = trend_stability_score([(date.today(), 100), (date.today() + timedelta(days=1), 110)])
    assert label == "insufficient_data"
    assert score == 50.0


def test_trend_stability_rewards_steady_growth():
    steady = [(date.today() + timedelta(days=i), 100 * (1.1 ** i)) for i in range(6)]
    volatile = [(date.today() + timedelta(days=i), v) for i, v in enumerate([100, 300, 50, 400, 20, 500])]
    steady_score, _ = trend_stability_score(steady)
    volatile_score, _ = trend_stability_score(volatile)
    assert steady_score > volatile_score
