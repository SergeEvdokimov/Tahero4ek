__all__ = ["RateLimitHelperTests"]

from django.core.cache import cache
from django.test import RequestFactory, SimpleTestCase

import core.rate_limit


class RateLimitHelperTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.factory = RequestFactory()

    def test_allows_until_limit_then_blocks(self):
        request = self.factory.get("/")
        self.assertFalse(
            core.rate_limit.rate_limit_exceeded(
                request,
                scope="unit",
                limit=2,
                window_seconds=60,
            ),
        )
        self.assertFalse(
            core.rate_limit.rate_limit_exceeded(
                request,
                scope="unit",
                limit=2,
                window_seconds=60,
            ),
        )
        self.assertTrue(
            core.rate_limit.rate_limit_exceeded(
                request,
                scope="unit",
                limit=2,
                window_seconds=60,
            ),
        )
