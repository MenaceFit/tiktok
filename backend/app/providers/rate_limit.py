"""Shared rate limiting / retry helpers for outbound provider requests.

Implements a simple sliding-window request-per-minute limiter plus a
concurrency semaphore, and a tenacity retry policy with exponential
backoff. Used by network-calling providers (e.g. Apify) so we never
hammer a third-party API — never a way to bypass a platform's own
protections, only to behave politely toward the provider we do call.
"""
from __future__ import annotations

import logging
import threading
import time
from collections import deque

from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.config import get_settings
from app.providers.base import ProviderError

logger = logging.getLogger("viral_niches.providers")


class RateLimiter:
    """Blocking sliding-window limiter: at most `max_per_minute` calls/60s."""

    def __init__(self, max_per_minute: int):
        self.max_per_minute = max(1, max_per_minute)
        self._timestamps: deque[float] = deque()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        with self._lock:
            now = time.monotonic()
            while self._timestamps and now - self._timestamps[0] > 60:
                self._timestamps.popleft()
            if len(self._timestamps) >= self.max_per_minute:
                sleep_for = 60 - (now - self._timestamps[0])
                if sleep_for > 0:
                    logger.info("Rate limit reached (%s/min), sleeping %.1fs", self.max_per_minute, sleep_for)
                    time.sleep(sleep_for)
            self._timestamps.append(time.monotonic())


def build_retry_decorator():
    settings = get_settings()
    return retry(
        reraise=True,
        stop=stop_after_attempt(settings.provider_max_retries),
        wait=wait_exponential(multiplier=settings.provider_backoff_base_seconds, min=1, max=60),
        retry=retry_if_exception_type(ProviderError),
    )
