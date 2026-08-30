from app.analytics.outliers import detect_outliers, modified_z_scores, outlier_multiple_vs_median


def test_detect_outliers_flags_the_spec_example():
    # Spec section 6's own example: a 15k-follower creator whose videos are
    # mostly 12k-25k views, with one video at 1.8M — a clear outlier.
    views = [12_000, 18_000, 21_000, 17_000, 25_000, 1_800_000]
    results = detect_outliers(views)
    flagged = [r for r in results if r["is_outlier"]]
    assert len(flagged) == 1
    assert flagged[0]["value"] == 1_800_000


def test_detect_outliers_no_outliers_in_uniform_data():
    views = [10_000, 10_500, 9_800, 10_200, 9_900, 10_100]
    results = detect_outliers(views)
    assert all(not r["is_outlier"] for r in results)


def test_modified_z_scores_empty():
    assert modified_z_scores([]) == []


def test_modified_z_scores_constant_values_do_not_explode():
    scores = modified_z_scores([100, 100, 100, 100])
    assert all(s == 0.0 for s in scores)


def test_outlier_multiple_vs_median():
    assert outlier_multiple_vs_median(1_800_000, 18_000) == 100.0
    assert outlier_multiple_vs_median(1_000, 0) == 0.0
