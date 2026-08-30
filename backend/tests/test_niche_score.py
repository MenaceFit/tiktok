from app.analytics.niche_score import DEFAULT_WEIGHTS, compute_opportunity_score


def test_perfect_scores_yield_100():
    components = {k: 100.0 for k in DEFAULT_WEIGHTS}
    score, breakdown = compute_opportunity_score(components)
    assert score == 100.0
    assert set(breakdown["components"].keys()) == set(DEFAULT_WEIGHTS.keys())
    assert breakdown["missing"] == []


def test_zero_scores_yield_0():
    components = {k: 0.0 for k in DEFAULT_WEIGHTS}
    score, _ = compute_opportunity_score(components)
    assert score == 0.0


def test_missing_component_is_excluded_and_renormalized():
    components = {k: 100.0 for k in DEFAULT_WEIGHTS if k != "growth"}
    components["growth"] = None
    score, breakdown = compute_opportunity_score(components)
    assert score == 100.0  # still 100: every *available* component is maxed
    assert "growth" in breakdown["missing"]
    assert "growth" not in breakdown["components"]


def test_no_components_returns_zero_with_note():
    score, breakdown = compute_opportunity_score({})
    assert score == 0.0
    assert "note" in breakdown


def test_matches_spec_worked_example():
    # Spec section 20's example: Looksmaxing scoring 89 overall.
    components = {
        "viral_potential": 94, "small_creator_success": 91, "growth": 87,
        "monetization_potential": 89, "competition_advantage": 71,
        "content_repeatability": 96, "trend_stability": 79,
    }
    score, _ = compute_opportunity_score(components)
    assert 87 <= score <= 91  # weighted sum lands close to the spec's illustrative 89
