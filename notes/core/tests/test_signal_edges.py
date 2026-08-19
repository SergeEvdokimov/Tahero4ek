__all__ = ["SignalEdgeCaseTests"]

import unittest.mock

import django.contrib.auth.models
import django.core.cache
import django.core.signals
import django.test
from django.test import override_settings, RequestFactory

import core.signals


@override_settings(
    TELEGRAM_BOT_TOKEN="test-token",
    TELEGRAM_CHAT_ID="12345",
)
class SignalEdgeCaseTests(django.test.TestCase):
    def setUp(self):
        django.core.cache.cache.clear()
        self.factory = RequestFactory()

    def test_short_traceback_none_and_truncation(self):
        self.assertEqual(core.signals._short_traceback(None, None, None), "")
        try:
            raise RuntimeError("x" * 800)
        except RuntimeError:
            import sys

            snippet = core.signals._short_traceback(
                *sys.exc_info(),
                max_chars=40,
            )

        self.assertEqual(len(snippet), 40)

    @unittest.mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_login_failed_without_request_noop(self, send_mock):
        core.signals.notify_login_brute_force(
            sender=self.__class__,
            credentials={"username": "x"},
            request=None,
        )
        send_mock.assert_not_called()

    @unittest.mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_login_failed_cooldown_skips_repeat_alert(self, send_mock):
        send_mock.return_value = True
        request = self.factory.post("/account/login/")
        request.META["REMOTE_ADDR"] = "203.0.113.50"

        for _ in range(core.signals.LOGIN_FAILURE_ALERT_THRESHOLD):
            core.signals.notify_login_brute_force(
                sender=self.__class__,
                credentials={"username": "victim"},
                request=request,
            )

        self.assertEqual(send_mock.call_count, 1)
        self.assertIn("подбор пароля", send_mock.call_args.args[0])

        for _ in range(5):
            core.signals.notify_login_brute_force(
                sender=self.__class__,
                credentials={"username": "victim"},
                request=request,
            )

        self.assertEqual(send_mock.call_count, 1)

    def test_reset_login_failure_counter_without_request(self):
        user = django.contrib.auth.models.User.objects.create_user(
            username="reset_otp_user",
            password="pass12345",
        )
        core.signals.reset_login_failure_counter(
            sender=self.__class__,
            request=None,
            user=user,
        )

    def test_reset_login_failure_counter_clears_cache(self):
        user = django.contrib.auth.models.User.objects.create_user(
            username="reset_cache_user",
            password="pass12345",
        )
        request = self.factory.post("/account/login/")
        request.META["REMOTE_ADDR"] = "198.51.100.9"
        ip = "198.51.100.9"
        django.core.cache.cache.set(core.signals._failure_cache_key(ip), 4)
        django.core.cache.cache.set(
            core.signals._failure_alert_cache_key(ip),
            True,
        )

        core.signals.reset_login_failure_counter(
            sender=self.__class__,
            request=request,
            user=user,
        )
        self.assertIsNone(
            django.core.cache.cache.get(core.signals._failure_cache_key(ip)),
        )
        self.assertIsNone(
            django.core.cache.cache.get(
                core.signals._failure_alert_cache_key(ip),
            ),
        )

    @unittest.mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_got_request_exception_without_exc_info(self, send_mock):
        request = self.factory.get("/api/x/")
        django.core.signals.got_request_exception.send(
            sender=self.__class__,
            request=request,
        )
        send_mock.assert_not_called()
