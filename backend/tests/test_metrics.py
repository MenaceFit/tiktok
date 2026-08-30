from datetime import datetime, timedelta, timezone

from app.analytics import metrics


def test_viral_multiple_basic():
    assert metrics.viral_multiple(2_000_000, 20_000) == 100.0


def test_viral_multiple_zero_followers_does_not_raise():
    assert metrics.viral_multiple(1_000, 0) == 1000.0  # divides by max(followers, 1)


def test_views_per_follower_is_alias_of_viral_multiple():
    assert metrics.views_per_follower is metrics.viral_multiple


def test_engagement_rate_basic():
    rate = metrics.engagement_rate(likes=800, comments=100, shares=100, views=10_000)
    assert rate == 0.1


def test_engagement_rate_zero_views_returns_default():
    assert metrics.engagement_rate(10, 5, 2, 0) == 0.0


def test_likes_comments_shares_per_view():
    assert metrics.likes_per_view(50, 1000) == 0.05
    assert metrics.comments_per_view(10, 1000) == 0.01
    assert metrics.shares_per_view(5, 1000) == 0.005


def test_per_follower_ratios():
    assert metrics.likes_per_follower(500, 1000) == 0.5
    assert metrics.comments_per_follower(50, 1000) == 0.05
    assert metrics.shares_per_follower(20, 1000) == 0.02


def test_age_in_days_floors_at_one_hour():
    now = datetime.now(timezone.utc)
    just_posted = now - timedelta(minutes=1)
    assert metrics.age_in_days(just_posted, now=now) == 1 / 24


def test_views_per_day():
    now = datetime.now(timezone.utc)
    posted = now - timedelta(days=2)
    assert metrics.views_per_day(20_000, posted, now=now) == 10_000.0


def test_velocity_category_thresholds():
    assert metrics.velocity_category(400_000) == "MEGA_VIRAL"
    assert metrics.velocity_category(60_000) == "VIRAL"
    assert metrics.velocity_category(15_000) == "FAST"
    assert metrics.velocity_category(1_500) == "RISING"
    assert metrics.velocity_category(10) == "STEADY"


def test_duration_bucket():
    assert metrics.duration_bucket(10) == "0-15"
    assert metrics.duration_bucket(45) == "30-60"
    assert metrics.duration_bucket(200) == "180-+"
