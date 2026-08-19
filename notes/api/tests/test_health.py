__all__ = ["HealthApiTests"]

from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

import api.views


class HealthApiTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_health_returns_ok(self):
        response = self.client.get(reverse("api:health"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_health_is_throttled(self):
        with mock.patch.object(
            api.views.HealthRateThrottle,
            "rate",
            "2/min",
            create=True,
        ):
            for _ in range(2):
                ok = self.client.get(reverse("api:health"))
                self.assertEqual(ok.status_code, 200, ok.content)

            limited = self.client.get(reverse("api:health"))

        self.assertEqual(limited.status_code, 429)
