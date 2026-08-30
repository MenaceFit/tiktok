import pytest

from app.analytics.distribution import coefficient_of_variation, compute_distribution


def test_compute_distribution_empty():
    dist = compute_distribution([])
    assert dist["count"] == 0
    assert dist["median"] == 0.0


def test_compute_distribution_basic():
    values = list(range(1, 101))  # 1..100
    dist = compute_distribution(values)
    assert dist["count"] == 100
    assert dist["median"] == 50.5
    assert dist["max"] == 100
    assert dist["min"] == 1
    assert dist["p90"] == pytest.approx(90.1)


def test_distribution_median_resists_single_outlier():
    values = [10_000] * 20 + [50_000_000]
    dist = compute_distribution(values)
    assert dist["median"] == 10_000
    assert dist["mean"] > dist["median"] * 100  # mean is dragged up, median is not


def test_coefficient_of_variation():
    assert coefficient_of_variation([10, 10, 10]) == 0.0
    assert coefficient_of_variation([]) == 0.0
    assert coefficient_of_variation([5, 15]) > 0
