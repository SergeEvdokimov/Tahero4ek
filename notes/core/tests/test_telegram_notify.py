__all__ = ["TelegramNotifyTests"]

import json
from unittest import mock
import urllib.error

import django.core.signals
import django.test

import core.telegram_notify


class TelegramNotifyTests(django.test.SimpleTestCase):
    @django.test.override_settings(
        TELEGRAM_BOT_TOKEN="",
        TELEGRAM_CHAT_ID="",
    )
    def test_noop_without_secrets(self):
        self.assertFalse(core.telegram_notify.send_telegram_message("hi"))

    @django.test.override_settings(
        TELEGRAM_BOT_TOKEN="token",
        TELEGRAM_CHAT_ID="123",
    )
    @mock.patch("core.telegram_notify.urllib.request.urlopen")
    def test_success(self, urlopen_mock):
        response = mock.MagicMock()
        response.read.return_value = json.dumps(
            {"ok": True, "result": {}},
        ).encode()
        response.__enter__.return_value = response
        response.__exit__.return_value = False
        urlopen_mock.return_value = response

        self.assertTrue(
            core.telegram_notify.send_telegram_message("deploy ok"),
        )
        urlopen_mock.assert_called_once()

    @django.test.override_settings(
        TELEGRAM_BOT_TOKEN="token",
        TELEGRAM_CHAT_ID="123",
    )
    @mock.patch("core.telegram_notify.urllib.request.urlopen")
    def test_url_error(self, urlopen_mock):
        urlopen_mock.side_effect = urllib.error.URLError("offline")
        self.assertFalse(core.telegram_notify.send_telegram_message("fail"))

    @django.test.override_settings(
        TELEGRAM_BOT_TOKEN="token",
        TELEGRAM_CHAT_ID="123",
    )
    @mock.patch("core.telegram_notify.urllib.request.urlopen")
    def test_timeout(self, urlopen_mock):
        urlopen_mock.side_effect = TimeoutError()
        self.assertFalse(core.telegram_notify.send_telegram_message("timeout"))

    @django.test.override_settings(
        TELEGRAM_BOT_TOKEN="token",
        TELEGRAM_CHAT_ID="123",
    )
    @mock.patch("core.telegram_notify.urllib.request.urlopen")
    def test_ok_false(self, urlopen_mock):
        response = mock.MagicMock()
        response.read.return_value = json.dumps(
            {"ok": False, "description": "Forbidden"},
        ).encode()
        response.__enter__.return_value = response
        response.__exit__.return_value = False
        urlopen_mock.return_value = response

        self.assertFalse(core.telegram_notify.send_telegram_message("denied"))

    @django.test.override_settings(
        TELEGRAM_BOT_TOKEN="token",
        TELEGRAM_CHAT_ID="123",
    )
    @mock.patch("core.telegram_notify.urllib.request.urlopen")
    def test_invalid_json(self, urlopen_mock):
        response = mock.MagicMock()
        response.read.return_value = b"not-json"
        response.__enter__.return_value = response
        response.__exit__.return_value = False
        urlopen_mock.return_value = response

        self.assertFalse(
            core.telegram_notify.send_telegram_message("bad json"),
        )

    @django.test.override_settings(
        TELEGRAM_BOT_TOKEN="token",
        TELEGRAM_CHAT_ID="123",
    )
    @mock.patch.object(
        core.telegram_notify,
        "send_telegram_message",
        return_value=True,
    )
    def test_schedule_sends_without_http_request(self, send_mock):
        self.assertTrue(core.telegram_notify.schedule_telegram_message("now"))
        send_mock.assert_called_once_with("now", parse_mode="HTML")

    @django.test.override_settings(
        TELEGRAM_BOT_TOKEN="token",
        TELEGRAM_CHAT_ID="123",
    )
    @mock.patch.object(core.telegram_notify, "_spawn_send")
    @mock.patch.object(core.telegram_notify, "send_telegram_message")
    def test_schedule_defers_during_http_request(self, send_mock, spawn_mock):
        django.core.signals.request_started.send(sender=self.__class__)
        try:
            self.assertTrue(
                core.telegram_notify.schedule_telegram_message("later"),
            )
            send_mock.assert_not_called()
            spawn_mock.assert_not_called()
            django.core.signals.request_finished.send(sender=self.__class__)
            spawn_mock.assert_called_once_with("later", "HTML")
            send_mock.assert_not_called()
        finally:
            core.telegram_notify._request_depth.n = 0
