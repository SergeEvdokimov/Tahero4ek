__all__ = ["ErrorPageTemplateTests"]

from django.http import Http404
from django.test import Client, RequestFactory, SimpleTestCase
from django.test.utils import override_settings
from django.views.defaults import server_error

import core.views


class ErrorPageTemplateTests(SimpleTestCase):
    def test_500_template_matches_frontend_copy(self):
        request = RequestFactory().get("/admin/boom/")
        request.csp_nonce = "errnonce"
        response = core.views.portfolio_server_error(request)
        self.assertEqual(response.status_code, 500)
        body = response.content.decode("utf-8")
        self.assertIn("Back-end уволился", body)
        self.assertIn(">500<", body)
        self.assertIn("Попробовать снова", body)
        self.assertIn("На главную", body)
        self.assertIn("status.css", body)
        self.assertIn("errnonce", body)
        self.assertNotIn("Server Error (500)", body)

    def test_404_template_matches_frontend_copy(self):
        request = RequestFactory().get("/missing-page/")
        request.csp_nonce = "n404"
        response = core.views.portfolio_page_not_found(request, Http404())
        self.assertEqual(response.status_code, 404)
        body = response.content.decode("utf-8")
        self.assertIn("не вайбкодил", body)
        self.assertIn(">404<", body)
        self.assertIn("На главную", body)
        self.assertIn("status.css", body)
        self.assertIn("n404", body)

    def test_default_server_error_uses_custom_template(self):
        request = RequestFactory().get("/admin/boom/")
        response = server_error(request)
        self.assertEqual(response.status_code, 500)
        body = response.content.decode("utf-8")
        self.assertIn("Back-end уволился", body)
        self.assertNotIn("Server Error (500)", body)

    @override_settings(DEBUG=False)
    def test_unknown_django_path_renders_404_page(self):
        response = Client().get("/account/definitely-missing/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(
            response,
            "не вайбкодил",
            status_code=404,
        )
