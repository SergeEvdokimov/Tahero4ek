__all__ = ["OtpLoginClientTests", "SafeHttpUrlExceptionTests"]

from unittest import mock

import django.contrib.auth.models
import django.test
from django_otp.plugins.otp_totp.models import TOTPDevice

import api.utils
import core.test_utils


class OtpLoginClientTests(django.test.TestCase):
    def test_otp_login_client_confirms_unconfirmed_device(self):
        user = django.contrib.auth.models.User.objects.create_superuser(
            username="otp_confirm",
            email="otp@example.com",
            password="pass12345",
        )
        device = TOTPDevice.objects.create(
            user=user,
            name="default",
            confirmed=False,
        )
        client = django.test.Client()
        returned = core.test_utils.otp_login_client(client, user)
        device.refresh_from_db()
        self.assertTrue(device.confirmed)
        self.assertEqual(returned.pk, device.pk)


class SafeHttpUrlExceptionTests(django.test.SimpleTestCase):
    def test_safe_http_url_handles_urlparse_errors(self):
        with mock.patch(
            "api.utils.urlparse",
            side_effect=ValueError("bad"),
        ):
            self.assertIsNone(api.utils.safe_http_url("https://example.com"))

        class BadStr:
            def __str__(self):
                raise AttributeError("nope")

        self.assertIsNone(api.utils.safe_http_url(BadStr()))
