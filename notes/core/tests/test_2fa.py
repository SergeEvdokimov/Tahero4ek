__all__ = ["AdminTwoFactorTests"]

import unittest.mock

import django.contrib.auth
import django.contrib.auth.models
import django.core.cache
import django.test
from django.test import override_settings, RequestFactory
import django.urls
import two_factor.signals

import core.signals
import core.test_utils

_TEST_AUTH_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]


@override_settings(AUTHENTICATION_BACKENDS=_TEST_AUTH_BACKENDS)
class AdminTwoFactorTests(django.test.TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.client = django.test.Client(HTTP_HOST="127.0.0.1")
        cls.staff_user = django.contrib.auth.models.User.objects.create_user(
            username="admin_2fa_user",
            password="pass12345",
            is_staff=True,
            is_superuser=True,
        )

    def setUp(self):
        django.core.cache.cache.clear()

    def test_admin_redirects_guest_to_two_factor_login(self):
        response = self.client.get("/admin/", follow=True)

        login_urls = [url for url, _ in response.redirect_chain]
        login_urls.append(response.request["PATH_INFO"])
        self.assertTrue(
            any("/account/login/" in url for url in login_urls),
            msg=f"Expected two_factor login redirect, got: {login_urls}",
        )

    def test_staff_without_otp_cannot_open_admin_index(self):
        self.client.login(username="admin_2fa_user", password="pass12345")
        response = self.client.get("/admin/")

        self.assertIn(response.status_code, (302, 403))

    def test_staff_without_otp_redirected_to_setup_after_password_login(self):
        response = self.client.post(
            "/account/login/?next=/admin/",
            {
                "staff_admin_login_view-current_step": "auth",
                "auth-username": "admin_2fa_user",
                "auth-password": "pass12345",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("/account/two_factor/setup/", response.url)
        self.assertEqual(self.client.session.get("next"), "/admin/")

    def test_staff_with_verified_otp_can_open_admin_index(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.get("/admin/")

        self.assertEqual(response.status_code, 200)

    @unittest.mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_password_login_does_not_send_success_telegram(self, send_mock):
        self.client.login(username="admin_2fa_user", password="pass12345")

        send_mock.assert_not_called()

    @unittest.mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_staff_verified_login_sends_telegram_alert(self, send_mock):
        send_mock.return_value = True
        device = core.test_utils.otp_login_client(self.client, self.staff_user)

        request = RequestFactory().get("/admin/")
        request.session = self.client.session
        request.user = self.staff_user
        two_factor.signals.user_verified.send(
            sender=self.__class__,
            request=request,
            user=self.staff_user,
            device=device,
        )

        send_mock.assert_called_once()
        message = send_mock.call_args.args[0]
        self.assertIn("admin_2fa_user", message)
        self.assertIn("2FA подтверждён", message)

    @unittest.mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_login_brute_force_sends_telegram_after_three_failures(
        self,
        send_mock,
    ):
        send_mock.return_value = True
        request_factory = RequestFactory()

        for attempt in range(3):
            request = request_factory.post("/account/login/")
            django.contrib.auth.authenticate(
                request,
                username="admin_2fa_user",
                password=f"wrong-{attempt}",
            )

        send_mock.assert_called_once()
        message = send_mock.call_args.args[0]
        self.assertIn("подбор пароля", message)
        self.assertIn("admin_2fa_user", message)

    @unittest.mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_regular_user_verified_does_not_send_staff_telegram_alert(
        self,
        send_mock,
    ):
        regular_user = django.contrib.auth.models.User.objects.create_user(
            username="regular_2fa_user",
            password="pass12345",
        )
        device = core.test_utils.otp_login_client(self.client, regular_user)
        request = RequestFactory().get("/")
        request.user = regular_user

        two_factor.signals.user_verified.send(
            sender=self.__class__,
            request=request,
            user=regular_user,
            device=device,
        )

        send_mock.assert_not_called()

    @unittest.mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_staff_otp_failure_sends_telegram_after_three_failures(
        self,
        send_mock,
    ):
        send_mock.return_value = True
        request_factory = RequestFactory()

        for _attempt in range(3):
            request = request_factory.post("/account/login/")
            core.signals.notify_staff_otp_failure(request, self.staff_user)

        send_mock.assert_called_once()
        message = send_mock.call_args.args[0]
        self.assertIn("подбор 2FA", message)
        self.assertIn("admin_2fa_user", message)
