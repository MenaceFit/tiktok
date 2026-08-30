from app.analytics.confidence import compute_confidence, sample_size_label


def test_sample_size_label_boundaries():
    assert sample_size_label(99) == "insufficient_data"
    assert sample_size_label(100) == "preliminary"
    assert sample_size_label(499) == "preliminary"
    assert sample_size_label(500) == "reliable"
    assert sample_size_label(1999) == "reliable"
    assert sample_size_label(2000) == "strong"


def test_compute_confidence_fresh_large_sample_is_high():
    result = compute_confidence(videos_count=48_321, creators_count=1_284, freshness_days=0.5, missing_rate=0.02)
    assert result["sample_size_label"] == "strong"
    assert result["confidence_score"] > 80


def test_compute_confidence_small_sample_is_low():
    result = compute_confidence(videos_count=40, creators_count=5, freshness_days=1, missing_rate=0.0)
    assert result["sample_size_label"] == "insufficient_data"
    assert result["confidence_score"] < 50


def test_compute_confidence_small_stale_incomplete_sample_is_very_low():
    result = compute_confidence(videos_count=40, creators_count=5, freshness_days=45, missing_rate=0.4)
    assert result["confidence_score"] < 25


def test_compute_confidence_penalizes_staleness():
    fresh = compute_confidence(videos_count=1000, creators_count=100, freshness_days=0)
    stale = compute_confidence(videos_count=1000, creators_count=100, freshness_days=60)
    assert fresh["confidence_score"] > stale["confidence_score"]


def test_compute_confidence_basis_reports_inputs():
    result = compute_confidence(videos_count=500, creators_count=50, freshness_days=2, missing_rate=0.1)
    assert result["basis"]["videos_analyzed"] == 500
    assert result["basis"]["creators_analyzed"] == 50
