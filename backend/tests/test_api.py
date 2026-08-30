"""End-to-end HTTP API tests against the real FastAPI app (spec section
54: API + pagination). Tests run in order and build on shared state —
see conftest.py's `client` fixture for why (a shared temp-file DB, not
per-test isolation, so Celery-task-backed endpoints behave the same as
in production).
"""


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_scan_creates_niche_with_real_numbers(client):
    resp = client.post("/api/niches/scan", json={"query": "watches", "include_sub_niches": False})
    assert resp.status_code == 200
    body = resp.json()
    report = body["niche"]

    assert report["niche"]["slug"] == "watches"
    assert 0 <= report["opportunity_score"] <= 100
    assert report["dataset"]["creators_analyzed"] == 20  # MAX_CREATORS_PER_NICHE from conftest
    assert report["dataset"]["videos_analyzed"] > 0
    # every number must be reproducible from the dataset, never fabricated
    assert report["virality"]["median_views"] >= 0
    assert report["confidence"]["label"] in ("insufficient_data", "preliminary", "reliable", "strong")
    assert len(report["content_ideas"]) <= 20


def test_get_niche_report_by_id(client):
    niches = client.get("/api/niches").json()["items"]
    watches = next(n for n in niches if n["slug"] == "watches")
    resp = client.get(f"/api/niches/{watches['id']}")
    assert resp.status_code == 200
    assert resp.json()["niche"]["slug"] == "watches"


def test_get_niche_not_found(client):
    resp = client.get("/api/niches/999999")
    assert resp.status_code == 404


def test_niche_videos_and_creators_sub_resources(client):
    niches = client.get("/api/niches").json()["items"]
    watches_id = next(n for n in niches if n["slug"] == "watches")["id"]

    videos_resp = client.get(f"/api/niches/{watches_id}/videos?limit=5")
    assert videos_resp.status_code == 200
    videos_body = videos_resp.json()
    assert len(videos_body["items"]) <= 5
    assert videos_body["total"] > 0

    creators_resp = client.get(f"/api/niches/{watches_id}/creators?limit=5")
    assert creators_resp.status_code == 200
    assert creators_resp.json()["total"] <= 20


def test_pagination_is_consistent_and_non_overlapping(client):
    page1 = client.get("/api/videos?limit=5&offset=0&sort_by=views").json()
    page2 = client.get("/api/videos?limit=5&offset=5&sort_by=views").json()
    assert page1["total"] == page2["total"]
    ids1 = {v["video_id"] for v in page1["items"]}
    ids2 = {v["video_id"] for v in page2["items"]}
    assert ids1.isdisjoint(ids2)
    # sorted descending by views, so page 1's minimum must be >= page 2's maximum
    if page1["items"] and page2["items"]:
        assert min(v["views"] for v in page1["items"]) >= max(v["views"] for v in page2["items"])


def test_video_explorer_filters_by_min_views(client):
    resp = client.get("/api/videos?min_views=100000&limit=50")
    body = resp.json()
    assert all(v["views"] >= 100_000 for v in body["items"])


def test_creator_lookup_by_username(client):
    creators = client.get("/api/creators?limit=1").json()["items"]
    username = creators[0]["username"]
    resp = client.get(f"/api/creators/{username}")
    assert resp.status_code == 200
    assert resp.json()["username"] == username


def test_creator_not_found(client):
    resp = client.get("/api/creators/definitely-not-a-real-creator-id")
    assert resp.status_code == 404


def test_compare_niches(client):
    client.post("/api/niches/scan", json={"query": "fragrances", "include_sub_niches": False})
    niches = client.get("/api/niches").json()["items"]
    assert len(niches) >= 2
    ids = ",".join(str(n["id"]) for n in niches[:2])
    resp = client.get(f"/api/niches/compare?ids={ids}")
    assert resp.status_code == 200
    assert len(resp.json()["items"]) == 2


def test_dashboard_returns_all_sections(client):
    resp = client.get("/api/dashboard")
    assert resp.status_code == 200
    body = resp.json()
    for key in (
        "top_emerging_niches", "best_small_creator_niches", "best_monetizable_niches",
        "fastest_growing_niches", "most_viral_niches", "hidden_opportunities",
    ):
        assert key in body


def test_alerts_create_check_and_deactivate(client):
    niches = client.get("/api/niches").json()["items"]
    niche_id = niches[0]["id"]

    create_resp = client.post("/api/alerts", json={
        "name": "test alert", "rule_type": "threshold_breakout",
        "params": {"min_views": 1000, "max_followers": 10_000_000}, "niche_id": niche_id,
    })
    assert create_resp.status_code == 200
    alert_id = create_resp.json()["id"]

    check_resp = client.post("/api/alerts/check")
    assert check_resp.status_code == 200

    list_resp = client.get("/api/alerts")
    assert any(a["id"] == alert_id for a in list_resp.json()["items"])

    delete_resp = client.delete(f"/api/alerts/{alert_id}")
    assert delete_resp.status_code == 200
    assert delete_resp.json()["status"] == "deactivated"


def test_invalid_alert_rule_type_rejected(client):
    resp = client.post("/api/alerts", json={"name": "bad", "rule_type": "not_a_real_rule", "params": {}})
    assert resp.status_code == 422


def test_watchlist_add_list_remove(client):
    niche_id = client.get("/api/niches").json()["items"][0]["id"]
    add_resp = client.post(f"/api/watchlist/{niche_id}")
    assert add_resp.status_code == 200

    list_resp = client.get("/api/watchlist")
    assert any(item["niche_id"] == niche_id for item in list_resp.json()["items"])

    remove_resp = client.delete(f"/api/watchlist/{niche_id}")
    assert remove_resp.status_code == 200
    list_after = client.get("/api/watchlist").json()["items"]
    assert not any(item["niche_id"] == niche_id for item in list_after)


def test_trend_snapshot_and_history(client):
    niche_id = client.get("/api/niches").json()["items"][0]["id"]
    snap_resp = client.post(f"/api/trends/{niche_id}/snapshot")
    assert snap_resp.status_code == 200
    history_resp = client.get(f"/api/trends/{niche_id}")
    assert history_resp.json()["items"]


def test_report_export_all_formats(client):
    niche_id = client.get("/api/niches").json()["items"][0]["id"]
    expected_content_types = {
        "json": "application/json",
        "csv": "text/csv",
        "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "pdf": "application/pdf",
    }
    for fmt, content_type in expected_content_types.items():
        resp = client.get(f"/api/reports/{niche_id}/export?format={fmt}")
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith(content_type)
        assert len(resp.content) > 100


def test_report_export_rejects_unknown_format(client):
    niche_id = client.get("/api/niches").json()["items"][0]["id"]
    resp = client.get(f"/api/reports/{niche_id}/export?format=powerpoint")
    assert resp.status_code == 422


def test_case_studies_and_hidden_winners_endpoints(client):
    niche_id = client.get("/api/niches").json()["items"][0]["id"]
    hidden = client.get(f"/api/case-studies/hidden-winners?niche_id={niche_id}")
    assert hidden.status_code == 200
    assert isinstance(hidden.json()["items"], list)


def test_scan_surfaces_provider_failure_as_clean_502(client, monkeypatch):
    """A live provider (e.g. Apify) can fail — the API must turn that into
    a clean, actionable error rather than a raw 500 traceback."""
    from app.providers.base import ProviderError
    from app.services import discovery_service

    class BoomProvider:
        name = "boom"

        def search_creators(self, query, limit=50):
            raise ProviderError("simulated Apify outage")

    monkeypatch.setattr(discovery_service, "get_provider", lambda: BoomProvider())

    resp = client.post("/api/niches/scan", json={"query": "this-query-will-fail", "include_sub_niches": False})
    assert resp.status_code == 502
    assert "simulated Apify outage" in resp.json()["detail"]
