__all__ = ["SecurityHeadersTests"]

import pathlib
import re

import django.test

import notes.settings


@django.test.override_settings(
    DEBUG=False,
    ALLOWED_HOSTS=["tahero4ek.ru", "testserver", "localhost"],
    CONTENT_SECURITY_POLICY=(
        "default-src 'self'; "
        "script-src 'self' 'nonce-{nonce}'; "
        "style-src 'self' 'nonce-{nonce}'"
    ),
    CONTENT_SECURITY_POLICY_ADMIN=(
        "default-src 'self'; script-src 'self' 'unsafe-inline'"
    ),
)
class SecurityHeadersTests(django.test.SimpleTestCase):
    def test_csp_header_uses_nonce_without_unsafe_inline(self):
        response = django.test.Client(HTTP_HOST="tahero4ek.ru").get("/")

        self.assertIn("Content-Security-Policy", response)
        csp = response["Content-Security-Policy"]
        self.assertIn("default-src 'self'", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertRegex(csp, r"script-src 'self' 'nonce-[A-Za-z0-9_-]+'")
        self.assertRegex(csp, r"style-src 'self' 'nonce-[A-Za-z0-9_-]+'")
        self.assertNotIn("{nonce}", csp)

    def test_admin_csp_allows_unsafe_inline(self):
        response = django.test.Client(HTTP_HOST="tahero4ek.ru").get(
            "/admin/login/",
        )

        self.assertIn("Content-Security-Policy", response)
        csp = response["Content-Security-Policy"]
        self.assertIn("unsafe-inline", csp)

    def test_status_page_inline_script_has_matching_nonce(self):
        response = django.test.Client(HTTP_HOST="tahero4ek.ru").get(
            "/this-path-does-not-exist/",
        )
        self.assertEqual(response.status_code, 404)
        csp = response["Content-Security-Policy"]
        match = re.search(r"nonce-([A-Za-z0-9_-]+)", csp)
        self.assertIsNotNone(match)
        nonce = match.group(1)
        self.assertIn(f'nonce="{nonce}"', response.content.decode("utf-8"))

    def test_csrf_trusted_origins_exclude_ip(self):
        settings_text = pathlib.Path(notes.settings.__file__).read_text(
            encoding="utf-8",
        )
        # Production allowlist only (DEBUG may list localhost for Next).
        prod_block = re.search(
            r"CSRF_TRUSTED_ORIGINS\s*=\s*\[\s*"
            r'"https://tahero4ek\.ru".*?\]',
            settings_text,
            flags=re.DOTALL,
        )
        self.assertIsNotNone(prod_block)
        self.assertIsNone(
            re.search(r"https?://\d+\.\d+\.\d+\.\d+", prod_block.group(0)),
        )

    def test_csp_middleware_registered(self):
        self.assertIn(
            "core.middleware.ContentSecurityPolicyMiddleware",
            notes.settings.MIDDLEWARE,
        )

    def test_production_csp_has_no_unsafe_inline(self):
        settings_text = pathlib.Path(notes.settings.__file__).read_text(
            encoding="utf-8",
        )
        public = re.search(
            r"CONTENT_SECURITY_POLICY = \((.*?)\)\s*"
            r"CONTENT_SECURITY_POLICY_ADMIN",
            settings_text,
            flags=re.DOTALL,
        )
        self.assertIsNotNone(public)
        self.assertNotIn("unsafe-inline", public.group(1))
        self.assertIn("{nonce}", public.group(1))
        self.assertIn("frame-src https://lichess.org", public.group(1))

    def test_next_nginx_csp_is_not_set_on_html_location(self):
        repo_root = pathlib.Path(notes.settings.__file__).resolve().parents[2]
        for relative in (
            "docker/nginx/default.conf",
            "docker/nginx/ssl.conf.template",
        ):
            text = (repo_root / relative).read_text(encoding="utf-8")
            self.assertNotIn("unsafe-eval", text, relative)
            self.assertNotIn(
                "script-src 'self' 'unsafe-inline'",
                text,
                relative,
            )

    def test_next_middleware_allows_lichess_frames(self):
        repo_root = pathlib.Path(notes.settings.__file__).resolve().parents[2]
        text = (repo_root / "frontend/src/middleware.ts").read_text(
            encoding="utf-8",
        )
        self.assertIn("frame-src https://lichess.org", text)
        self.assertIn("https://www.lichess.org", text)
