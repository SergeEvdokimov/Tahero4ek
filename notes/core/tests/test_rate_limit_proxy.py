__all__ = ["TrustedProxyRateLimitTests"]

from django.core.cache import cache
from django.test import RequestFactory, SimpleTestCase

import core.rate_limit


class TrustedProxyRateLimitTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.factory = RequestFactory()

    def test_spoofed_xff_from_public_peer_shares_one_bucket(self):
        # Direct client (not trusted proxy): XFF must not rotate RL keys.
        for fake in ("198.51.100.1", "198.51.100.2", "198.51.100.3"):
            request = self.factory.get("/")
            request.META["REMOTE_ADDR"] = "203.0.113.50"
            request.META["HTTP_X_FORWARDED_FOR"] = fake
            exceeded = core.rate_limit.rate_limit_exceeded(
                request,
                scope="xff-spoof",
                limit=2,
                window_seconds=60,
            )

        self.assertTrue(exceeded)
