__all__ = ["ExperienceSecurityTests"]

import django.test


class ExperienceSecurityTests(django.test.TestCase):
    """Public experience HTML was removed; Next.js + admin own the surface."""

    def test_legacy_experience_html_routes_are_gone(self):
        client = django.test.Client(HTTP_HOST="127.0.0.1")
        for path in ("/experience/", "/experience/1/"):
            response = client.get(path)
            self.assertEqual(
                response.status_code,
                404,
                msg=f"{path} should not be served by Django HTML",
            )
