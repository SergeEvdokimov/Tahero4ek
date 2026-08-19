__all__ = ["AuthUtilsTests"]

import django.contrib.auth.models
import django.test
from django.test import RequestFactory

import core.auth_utils


class AuthUtilsTests(django.test.TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_get_request_client_ip_none_request(self):
        self.assertEqual(
            core.auth_utils.get_request_client_ip(None),
            "unknown",
        )

    def test_get_request_client_ip_from_forwarded_for(self):
        # XFF only trusted when peer is a reverse proxy on localhost.
        request = self.factory.get("/")
        request.META["REMOTE_ADDR"] = "127.0.0.1"
        request.META["HTTP_X_FORWARDED_FOR"] = "203.0.113.9, 10.0.0.1"
        self.assertEqual(
            core.auth_utils.get_request_client_ip(request),
            "203.0.113.9",
        )

    def test_get_request_client_ip_from_docker_nginx_peer(self):
        request = self.factory.get("/")
        request.META["REMOTE_ADDR"] = "172.18.0.7"
        request.META["HTTP_X_FORWARDED_FOR"] = "198.51.100.20"
        self.assertEqual(
            core.auth_utils.get_request_client_ip(request),
            "198.51.100.20",
        )

    def test_get_request_client_ip_ignores_spoofed_xff(self):
        request = self.factory.get("/")
        request.META["REMOTE_ADDR"] = "203.0.113.50"
        request.META["HTTP_X_FORWARDED_FOR"] = "198.51.100.9, 10.0.0.1"
        self.assertEqual(
            core.auth_utils.get_request_client_ip(request),
            "203.0.113.50",
        )

    def test_get_request_client_ip_remote_addr_fallback(self):
        request = self.factory.get("/")
        request.META["REMOTE_ADDR"] = "203.0.113.77"
        self.assertEqual(
            core.auth_utils.get_request_client_ip(request),
            "203.0.113.77",
        )

    def test_staff_may_manage_documents(self):
        anonymous = django.contrib.auth.models.AnonymousUser()
        self.assertFalse(core.auth_utils.staff_may_manage_documents(anonymous))

        user = django.contrib.auth.models.User.objects.create_user(
            username="auth_utils_staff",
            password="pass12345",
            is_staff=True,
        )
        user.is_verified = lambda: False
        self.assertFalse(core.auth_utils.staff_may_manage_documents(user))

        user.is_verified = lambda: True
        self.assertTrue(core.auth_utils.staff_may_manage_documents(user))

    def test_require_verified_staff_patterns_wraps_callback(self):
        def raw_view(request):
            return request

        class FakePattern:
            callback = staticmethod(raw_view)

        wrapped = core.auth_utils.require_verified_staff_patterns(
            [FakePattern()],
        )
        self.assertIsNot(wrapped[0].callback, raw_view)
