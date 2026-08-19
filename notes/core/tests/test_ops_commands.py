__all__ = ["CheckCeleryWorkerCommandTests", "SendTelegramAlertCommandTests"]

from io import StringIO
from unittest import mock

from django.core.cache import cache
from django.core.management import call_command
from django.test import override_settings, SimpleTestCase


class SendTelegramAlertCommandTests(SimpleTestCase):
    @override_settings(TELEGRAM_BOT_TOKEN="t", TELEGRAM_CHAT_ID="1")
    @mock.patch(
        "core.telegram_notify.send_telegram_message",
        return_value=True,
    )
    def test_send_ok(self, send_mock):
        out = StringIO()
        call_command("send_telegram_alert", "hello", stdout=out)
        send_mock.assert_called_once_with("hello")
        self.assertIn("sent", out.getvalue())

    @override_settings(TELEGRAM_BOT_TOKEN="", TELEGRAM_CHAT_ID="")
    def test_send_not_configured_exits(self):
        with self.assertRaises(SystemExit) as raised:
            call_command("send_telegram_alert", "hello")

        self.assertEqual(raised.exception.code, 1)


class CheckCeleryWorkerCommandTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    @mock.patch("notes.celery.app.control.inspect")
    def test_ok_when_ping_replies(self, inspect_mock):
        inspect_mock.return_value.ping.return_value = {
            "worker@notes": {"ok": "pong"},
        }
        out = StringIO()
        call_command("check_celery_worker", stdout=out)
        self.assertIn("ok:", out.getvalue())

    @override_settings(TELEGRAM_BOT_TOKEN="t", TELEGRAM_CHAT_ID="1")
    @mock.patch(
        "core.telegram_notify.send_telegram_message",
        return_value=True,
    )
    @mock.patch("notes.celery.app.control.inspect")
    def test_down_sends_alert_once(self, inspect_mock, send_mock):
        inspect_mock.return_value.ping.return_value = {}

        with self.assertRaises(SystemExit) as first:
            call_command("check_celery_worker")

        self.assertEqual(first.exception.code, 1)
        send_mock.assert_called_once()

        with self.assertRaises(SystemExit) as second:
            call_command("check_celery_worker")

        self.assertEqual(second.exception.code, 1)
        send_mock.assert_called_once()

    @mock.patch("notes.celery.app.control.inspect")
    def test_down_dry_run_skips_telegram(self, inspect_mock):
        inspect_mock.return_value.ping.return_value = None
        with self.assertRaises(SystemExit) as raised:
            call_command("check_celery_worker", dry_run=True)

        self.assertEqual(raised.exception.code, 1)
