from __future__ import annotations

import functools

from app.config import get_settings
from app.providers.base import ProviderError, TikTokDataProvider


@functools.lru_cache
def get_provider() -> TikTokDataProvider:
    settings = get_settings()
    provider_name = settings.tiktok_provider.lower()

    if provider_name == "mock":
        from app.providers.mock_provider import MockTikTokProvider

        return MockTikTokProvider()

    if provider_name == "apify":
        from app.providers.apify_provider import ApifyTikTokProvider

        return ApifyTikTokProvider()

    raise ProviderError(
        f"Unknown TIKTOK_PROVIDER={provider_name!r}. Supported: 'mock', 'apify'."
    )
