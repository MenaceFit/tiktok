"""Targeted coverage for service-layer paths not already exercised by
test_api.py's HTTP scenario or the analytics unit tests."""
import pytest
from sqlalchemy import text

from app.services import ai_service, alert_service, case_study_service, creator_service, discovery_service
from app.services.errors import InsufficientDataError
from app.services.ingestion import ingest_niche
from app.services.niche_service import recompute_metrics_for_niche
from app.database.models import Niche


def _scan(db_session, query):
    ingest_niche(db_session, query)
    from app.taxonomy import resolve_niche_context

    niche = db_session.query(Niche).filter_by(slug=resolve_niche_context(query).key).one()
    recompute_metrics_for_niche(db_session, niche)
    return niche


def test_generate_case_studies_with_low_threshold(db_session):
    niche = _scan(db_session, "money")
    case_studies = case_study_service.generate_case_studies(db_session, niche_id=niche.id, min_videos=1, limit=10)
    assert case_studies
    assert all(10_000 <= cs.followers <= 50_000 for cs in case_studies)  # SMALL bucket per config.yaml
    assert case_studies[0].summary


def test_generate_case_studies_raises_when_nothing_qualifies(db_session):
    niche = _scan(db_session, "money")
    with pytest.raises(InsufficientDataError):
        case_study_service.generate_case_studies(db_session, niche_id=niche.id, min_videos=100_000)


def test_find_hidden_winners_shape(db_session):
    niche = _scan(db_session, "ai")
    winners = case_study_service.find_hidden_winners(db_session, niche_id=niche.id, limit=5)
    for w in winners:
        assert w["follower_multiple"] >= 0


def test_creator_lookup_by_username_upserts_and_returns_detail(db_session):
    result = creator_service.lookup_creator_by_username(db_session, "some_lookup_handle_999")
    assert result is not None
    assert result["username"] == "some_lookup_handle_999"
    assert result["metrics"] is None  # metrics only exist after a recompute, not right after lookup


def test_run_market_discovery_survives_one_niche_provider_failure(db_session, monkeypatch):
    """A provider hiccup on one niche (a real risk with a live provider like
    Apify) must not take down the whole multi-niche discovery run, and the
    session must stay usable for the niches that come after it."""
    from app.providers.base import ProviderError
    from app.providers.mock_provider import MockTikTokProvider

    real_provider = MockTikTokProvider(n_creators=10, max_videos_per_creator=15)

    class FlakyProvider:
        name = "flaky"

        def search_creators(self, query, limit=50):
            if query == "money":
                raise ProviderError("simulated transient failure")
            return real_provider.search_creators(query, limit=limit)

        def get_creator_videos(self, username, limit=100):
            return real_provider.get_creator_videos(username, limit=limit)

    monkeypatch.setattr(discovery_service, "get_provider", lambda: FlakyProvider())

    results = discovery_service.run_market_discovery(db_session, categories=["Money", "AI"], limit=10)

    assert any(r["niche"]["slug"] == "ai" for r in results)
    assert not any(r["niche"]["slug"] == "money" for r in results)
    # The failed niche's partial writes (e.g. the Niche row itself, flushed
    # before the provider raised) must be rolled back, not silently
    # smuggled into the next niche's successful commit as orphaned data.
    assert db_session.query(Niche).filter_by(slug="money").one_or_none() is None
    db_session.execute(text("SELECT 1"))  # session must still be usable after the rollback


def test_run_market_discovery_scoped_to_one_category(db_session):
    results = discovery_service.run_market_discovery(db_session, categories=["Luxury"], limit=5)
    assert results
    assert all(r["niche"]["category"] == "Luxury" for r in results)
    assert results == sorted(results, key=lambda r: r["opportunity_score"], reverse=True)


def test_alert_niche_growth_rule(db_session):
    niche = _scan(db_session, "fashion")
    alert = alert_service.create_alert(
        db_session, "growth watch", "niche_growth", {"growth_threshold_pct": 1}, niche_id=niche.id,
    )
    # No growth_rate yet (only one snapshot) -> no event, no crash.
    events = alert_service.check_alerts(db_session, alert.id)
    assert events == []


def test_ai_service_build_messages_contains_only_structured_fields(db_session):
    niche = _scan(db_session, "productivity")
    from app.services.niche_service import build_niche_report

    report = build_niche_report(db_session, niche)
    messages = ai_service.build_messages(report)
    assert messages[0]["role"] == "user"
    assert report["niche"]["name"] in messages[0]["content"]


def test_ai_service_unavailable_without_api_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    from app.config import get_settings

    get_settings.cache_clear()
    result = ai_service.generate_qualitative_analysis({"niche": {"name": "x"}})
    assert result["available"] is False
    get_settings.cache_clear()
