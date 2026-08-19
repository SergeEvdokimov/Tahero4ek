__all__ = ["HomepageApiTests"]

from django.test import TestCase
from django.urls import reverse


class HomepageApiTests(TestCase):
    def test_homepage_returns_static_content(self):
        response = self.client.get(reverse("api:homepage"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["name"], "Serge Evdokimov")
        self.assertIn("avatar_url", payload)
        self.assertTrue(payload["avatar_url"].endswith("/static/img/me.jpg"))
        self.assertEqual(len(payload["stats"]), 3)
        self.assertIn("Python", payload["tech_stack"]["backend"])
