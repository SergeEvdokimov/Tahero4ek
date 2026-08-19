__all__ = ["DownloadRateLimitTests"]

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

import download.views


class DownloadRateLimitTests(TestCase):
    def setUp(self):
        cache.clear()
        self.url = reverse(
            "download:download_experience_document",
            args=[1],
        )

    def test_download_returns_429_after_limit(self):
        original_limit = download.views.DOWNLOAD_RATE_LIMIT
        download.views.DOWNLOAD_RATE_LIMIT = 3
        try:
            for _ in range(3):
                last = self.client.get(self.url)
                # Missing token → 403, but still counts toward limit.
                self.assertEqual(last.status_code, 403)

            limited = self.client.get(self.url)
            self.assertEqual(limited.status_code, 429)
            self.assertIn("Retry-After", limited)
        finally:
            download.views.DOWNLOAD_RATE_LIMIT = original_limit
