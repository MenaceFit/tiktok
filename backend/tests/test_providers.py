import os

import pytest

from app.providers.apify_provider import ApifyTikTokProvider
from app.providers.base import ProviderError
from app.providers.factory import get_provider
from app.providers.mock_provider import MockTikTokProvider


def test_mock_provider_is_deterministic():
    p1 = MockTikTokProvider(n_creators=10, max_videos_per_creator=15)
    p2 = MockTikTokProvider(n_creators=10, max_videos_per_creator=15)
    v1 = p1.search_videos("a fresh unique niche term", limit=20)
    v2 = p2.search_videos("a fresh unique niche term", limit=20)
    assert [v.video_id for v in v1] == [v.video_id for v in v2]
    assert [v.views for v in v1] == [v.views for v in v2]


def test_mock_provider_search_videos_sorted_descending():
    provider = MockTikTokProvider(n_creators=10, max_videos_per_creator=15)
    videos = provider.search_videos("another unique niche term", limit=20)
    views = [v.views for v in videos]
    assert views == sorted(views, reverse=True)


def test_mock_provider_creator_and_video_shapes():
    provider = MockTikTokProvider(n_creators=5, max_videos_per_creator=10)
    creators = provider.search_creators("shape test niche", limit=5)
    assert len(creators) == 5
    for c in creators:
        assert c.source == "mock"
        assert c.followers >= 0
        assert c.creator_id and c.username

    videos = provider.get_creator_videos(creators[0].username, limit=10)
    assert videos
    for v in videos:
        assert v.creator_id == creators[0].creator_id
        assert v.views >= 0
        assert v.true_format is not None
        assert v.true_hook_type is not None


def test_mock_provider_get_creator_roundtrip():
    provider = MockTikTokProvider(n_creators=5, max_videos_per_creator=10)
    creator = provider.get_creator("some_arbitrary_handle_123")
    assert creator is not None
    assert creator.username == "some_arbitrary_handle_123"
    again = provider.get_creator("some_arbitrary_handle_123")
    assert again.creator_id == creator.creator_id  # cached, not regenerated


def test_mock_provider_get_video_by_id():
    provider = MockTikTokProvider(n_creators=5, max_videos_per_creator=10)
    videos = provider.search_videos("video lookup niche", limit=5)
    fetched = provider.get_video(videos[0].video_id)
    assert fetched is not None
    assert fetched.video_id == videos[0].video_id


def test_mock_provider_get_video_unknown_returns_none():
    provider = MockTikTokProvider()
    assert provider.get_video("not-a-real-id") is None


def test_mock_provider_search_hashtags():
    provider = MockTikTokProvider(n_creators=10, max_videos_per_creator=15)
    hashtags = provider.search_hashtags("looksmaxing", limit=5)
    assert hashtags
    assert all(h.videos_count and h.videos_count > 0 for h in hashtags)


def test_apify_provider_requires_token(monkeypatch):
    monkeypatch.setenv("APIFY_API_TOKEN", "")
    from app.config import get_settings

    get_settings.cache_clear()
    with pytest.raises(ProviderError):
        ApifyTikTokProvider()
    get_settings.cache_clear()
    os.environ.pop("APIFY_API_TOKEN", None)


def test_provider_factory_unknown_provider_raises(monkeypatch):
    monkeypatch.setenv("TIKTOK_PROVIDER", "not_a_real_provider")
    from app.config import get_settings

    get_settings.cache_clear()
    get_provider.cache_clear()
    with pytest.raises(ProviderError):
        get_provider()
    get_settings.cache_clear()
    get_provider.cache_clear()
    monkeypatch.setenv("TIKTOK_PROVIDER", "mock")
    get_settings.cache_clear()
