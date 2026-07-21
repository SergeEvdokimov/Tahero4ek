__all__ = ["SecurityHeadersTests"]

import pathlib
import re

import django.test

import notes.settings


@django.test.override_settings(
    DEBUG=False,
    CONTENT_SECURITY_POLICY=(
        "default-src 'self'; script-src 'self' 'unsafe-inline'"
    ),
)
class SecurityHeadersTests(django.test.SimpleTestCase):
    def test_csp_header_is_set_in_production(self):
        response = django.test.Client(HTTP_HOST="tahero4ek.ru").get("/")

        self.assertIn("Content-Security-Policy", response)
        self.assertIn("default-src 'self'", response["Content-Security-Policy"])

    def test_csrf_trusted_origins_exclude_ip(self):
        settings_text = pathlib.Path(notes.settings.__file__).read_text(
            encoding="utf-8",
        )
        csrf_block = settings_text.split("CSRF_TRUSTED_ORIGINS", 1)[1].split("]", 1)[0]

        self.assertIsNone(re.search(r"https?://\d+\.\d+\.\d+\.\d+", csrf_block))

    def test_csp_middleware_registered(self):
        self.assertIn(
            "core.middleware.ContentSecurityPolicyMiddleware",
            notes.settings.MIDDLEWARE,
        )
