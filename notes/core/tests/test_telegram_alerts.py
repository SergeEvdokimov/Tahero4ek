__all__ = ["TelegramAlertSignalTests"]

import unittest.mock

import axes.signals
import django.core.cache
import django.core.signals
import django.test
from django.test import override_settings, RequestFactory


@override_settings(
    TELEGRAM_BOT_TOKEN="test-token",
    TELEGRAM_CHAT_ID="12345",
)
class TelegramAlertSignalTests(django.test.SimpleTestCase):
    def setUp(self):
        django.core.cache.cache.clear()
        self.factory = RequestFactory()

    @unittest.mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_request_exception_sends_telegram(self, send_mock):
        send_mock.return_value = True
        request = self.factory.get("/api/boom/")

        try:
            raise ValueError("something broke")
        except ValueError:
            django.core.signals.got_request_exception.send(
                sender=self.__class__,
                request=request,
            )

        send_mock.assert_called_once()
        message = send_mock.call_args.args[0]
        self.assertIn("uncaught exception", message)
        self.assertIn("GET", message)
        self.assertIn("/api/boom/", message)
        self.assertIn("ValueError", message)
        self.assertIn("something broke", message)

    @unittest.mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_request_exception_respects_cooldown(self, send_mock):
        send_mock.return_value = True
        request = self.factory.post("/api/boom/")

        for _ in range(2):
            try:
                raise RuntimeError("same fingerprint")
            except RuntimeError:
                django.core.signals.got_request_exception.send(
                    sender=self.__class__,
                    request=request,
                )

        send_mock.assert_called_once()

    @unittest.mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_different_exception_fingerprints_both_alert(self, send_mock):
        send_mock.return_value = True
        request = self.factory.get("/api/x/")

        try:
            raise ValueError("first")
        except ValueError:
            django.core.signals.got_request_exception.send(
                sender=self.__class__,
                request=request,
            )

        try:
            raise TypeError("second")
        except TypeError:
            django.core.signals.got_request_exception.send(
                sender=self.__class__,
                request=request,
            )

        self.assertEqual(send_mock.call_count, 2)

    @override_settings(TELEGRAM_BOT_TOKEN="", TELEGRAM_CHAT_ID="")
    @unittest.mock.patch("core.telegram_notify.urllib.request.urlopen")
    def test_request_exception_noop_without_secrets(self, urlopen_mock):
        request = self.factory.get("/api/boom/")
        try:
            raise ValueError("local debug")
        except ValueError:
            django.core.signals.got_request_exception.send(
                sender=self.__class__,
                request=request,
            )

        urlopen_mock.assert_not_called()

    @unittest.mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_axes_lockout_sends_telegram(self, send_mock):
        send_mock.return_value = True
        request = self.factory.post("/account/login/")

        axes.signals.user_locked_out.send(
            sender="axes",
            request=request,
            username="attacker",
            ip_address="203.0.113.9",
        )

        send_mock.assert_called_once()
        message = send_mock.call_args.args[0]
        self.assertIn("заблокирован", message)
        self.assertIn("attacker", message)
        self.assertIn("203.0.113.9", message)

    @unittest.mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_axes_lockout_respects_cooldown(self, send_mock):
        send_mock.return_value = True
        request = self.factory.post("/account/login/")

        for _ in range(3):
            axes.signals.user_locked_out.send(
                sender="axes",
                request=request,
                username="attacker",
                ip_address="203.0.113.9",
            )

        send_mock.assert_called_once()
