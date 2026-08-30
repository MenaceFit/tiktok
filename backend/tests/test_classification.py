from app.analytics.bias import detect_bias_flags
from app.analytics.hooks_formats import classify_format, classify_hook
from app.analytics.patterns import detect_patterns
from app.analytics.subniches import detect_sub_niches
from app.providers.mock_provider import FORMAT_BODY, HOOK_TEMPLATES


def test_classify_hook_clear_cases():
    assert classify_hook("5 things ruining your skincare routine") == "list"
    assert classify_hook("Before and after: 30 days of jawline training") == "before_after"
    assert classify_hook("Why does nobody talk about mewing?") == "question"
    assert classify_hook(None) == "uncategorized"
    assert classify_hook("just a normal caption with no hook pattern at all") == "uncategorized"


def test_classify_format_clear_cases():
    assert classify_format("Step-by-step tutorial on skincare") == "tutorial"
    assert classify_format("Clip from a podcast talking about grooming") == "podcast_clip"
    assert classify_format(None, duration_seconds=10) == "text_only"
    assert classify_format(None, duration_seconds=100) == "podcast_clip"


def test_classifiers_recover_generator_ground_truth_reasonably_well():
    """Heuristic classifiers won't be perfect, but should agree with the
    mock generator's own ground-truth label on a solid majority of its
    template bank — this is a sanity check, not a claim of production
    transcription-grade accuracy."""
    hook_hits = sum(
        1 for hook, templates in HOOK_TEMPLATES.items() for t in templates
        if classify_hook(t.format(topic="jawline")) == hook
    )
    hook_total = sum(len(v) for v in HOOK_TEMPLATES.values())
    assert hook_hits / hook_total >= 0.8

    format_hits = sum(1 for fmt, body in FORMAT_BODY.items() if classify_format(body.format(topic="jawline")) == fmt)
    assert format_hits / len(FORMAT_BODY) >= 0.8


def test_detect_patterns_requires_minimum_sample_size():
    records = [{"format": "facecam", "hook_type": "question", "duration_bucket": "15-30", "views": 1000}] * 5
    assert detect_patterns(records, min_group_size=15) == []


def test_detect_patterns_surfaces_high_lift_group():
    records = [{"format": "facecam", "hook_type": "question", "duration_bucket": "15-30", "views": 1_000}] * 30
    records += [{"format": "before_after", "hook_type": "transformation", "duration_bucket": "30-60", "views": 50_000}] * 20
    patterns = detect_patterns(records, min_group_size=15)
    assert patterns[0]["format"] == "before_after"
    assert patterns[0]["lift_vs_niche_median"] > 1


def test_detect_sub_niches_needs_minimum_volume():
    assert detect_sub_niches(["short text"] * 5, [100] * 5) == []


def test_detect_sub_niches_separates_distinct_topics():
    skincare_texts = ["skincare routine acne retinol moisturizer serum"] * 25
    jawline_texts = ["jawline mewing chin exercise facial structure"] * 25
    texts = skincare_texts + jawline_texts
    views = [10_000] * 50
    clusters = detect_sub_niches(texts, views, k=2)
    assert len(clusters) == 2
    assert {c.video_count for c in clusters} == {25, 25}


def test_bias_flags_detect_extreme_concentration():
    views = [1_000] * 99 + [50_000_000]
    followers = [20_000] * 100
    ages = [10] * 100
    flags = detect_bias_flags(views, followers, ages, distinct_hashtags_count=20)
    kinds = {f.kind for f in flags}
    assert "outlier_bias" in kinds
    assert "survivorship_bias" in kinds


def test_bias_flags_detect_hashtag_scarcity():
    flags = detect_bias_flags([1000] * 10, [20_000] * 10, [10] * 10, distinct_hashtags_count=2)
    assert any(f.kind == "hashtag_bias" for f in flags)
