from app.analytics.competition import competition_advantage_score, gini_coefficient, top_share


def test_gini_perfect_equality():
    assert gini_coefficient([100, 100, 100, 100]) == 0.0


def test_gini_maximal_concentration():
    # one creator holds ~everything -> Gini approaches 1 as n grows
    values = [0] * 99 + [1_000_000]
    gini = gini_coefficient(values)
    assert gini > 0.95


def test_gini_empty():
    assert gini_coefficient([]) == 0.0


def test_top_share_basic():
    values = [10] * 95 + [900] * 5  # top 5% hold 900*5=4500 of (950+4500)=5450
    share = top_share(values, top_fraction=0.05)
    assert 0.8 < share < 0.9


def test_competition_advantage_penalizes_concentration():
    concentrated = competition_advantage_score(gini=0.9, top5_share=0.85, small_creator_success_rate=0.05)
    healthy = competition_advantage_score(gini=0.2, top5_share=0.15, small_creator_success_rate=0.4)
    assert healthy > concentrated
    assert 0 <= concentrated <= 100
    assert 0 <= healthy <= 100
