from app.analytics.monetization import MODEL_TYPES, compute_monetization_scores, overall_monetization_score

PRIORS = {
    "Beauty": {"creator_rewards": 55, "affiliate": 90, "product": 85, "sponsorship": 80, "digital_product": 55, "service": 45},
}


def test_all_model_types_present():
    scores = compute_monetization_scores("Beauty", 40, 0.0, 0.0, PRIORS)
    assert {s.model_type for s in scores} == set(MODEL_TYPES)


def test_unknown_category_uses_default_prior_and_unknown_certainty():
    scores = compute_monetization_scores(None, 40, 0.0, 0.0, PRIORS)
    assert all(s.certainty == "unknown" for s in scores)


def test_ad_disclosure_raises_certainty_to_observed():
    scores = compute_monetization_scores("Beauty", 40, ad_disclosure_rate=0.10, product_keyword_rate=0.0, priors=PRIORS)
    affiliate = next(s for s in scores if s.model_type == "affiliate")
    assert affiliate.certainty == "observed"
    baseline = next(s for s in compute_monetization_scores("Beauty", 40, 0.0, 0.0, PRIORS) if s.model_type == "affiliate")
    assert affiliate.fit_score > baseline.fit_score


def test_long_form_duration_boosts_creator_rewards_fit():
    long_form = compute_monetization_scores("Beauty", 90, 0.0, 0.0, PRIORS)
    short_form = compute_monetization_scores("Beauty", 20, 0.0, 0.0, PRIORS)
    lf_score = next(s for s in long_form if s.model_type == "creator_rewards").fit_score
    sf_score = next(s for s in short_form if s.model_type == "creator_rewards").fit_score
    assert lf_score > sf_score


def test_overall_monetization_score_is_mean_of_models():
    scores = compute_monetization_scores("Beauty", 40, 0.0, 0.0, PRIORS)
    expected = round(sum(s.fit_score for s in scores) / len(scores), 1)
    assert overall_monetization_score(scores) == expected


def test_overall_monetization_score_empty():
    assert overall_monetization_score([]) == 0.0
