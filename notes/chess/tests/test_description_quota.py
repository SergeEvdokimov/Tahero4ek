__all__ = [
    "DescriptionQuotaTests",
    "SmokeDescriptionAiCommandTests",
]

from io import StringIO
from unittest import mock

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings, RequestFactory, TestCase

import chess.description_quota
import chess.models


class DescriptionQuotaTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="quota_staff",
            password="pass12345",
            is_staff=True,
        )

    def test_hour_limit(self):
        for _ in range(chess.description_quota.AI_HOUR_LIMIT):
            chess.description_quota.reserve_ai_description_quota(self.user)

        with self.assertRaises(
            chess.description_quota.AiDescriptionQuotaExceeded,
        ) as ctx:
            chess.description_quota.reserve_ai_description_quota(self.user)

        self.assertEqual(ctx.exception.status_code, 429)
        self.assertIn("час", ctx.exception.message)

    def test_quota_increments_across_reserves(self):
        first = chess.description_quota.reserve_ai_description_quota(self.user)
        second = chess.description_quota.reserve_ai_description_quota(
            self.user,
        )
        third = chess.description_quota.reserve_ai_description_quota(self.user)

        self.assertEqual(first, {"hour": 1, "day": 1})
        self.assertEqual(second, {"hour": 2, "day": 2})
        self.assertEqual(third, {"hour": 3, "day": 3})

    def test_day_limit_message(self):
        with mock.patch.object(
            chess.description_quota,
            "AI_HOUR_LIMIT",
            100,
        ):
            for _ in range(chess.description_quota.AI_DAY_LIMIT):
                chess.description_quota.reserve_ai_description_quota(self.user)

            with self.assertRaises(
                chess.description_quota.AiDescriptionQuotaExceeded,
            ) as ctx:
                chess.description_quota.reserve_ai_description_quota(self.user)

        self.assertIn("сутки", ctx.exception.message)

    @override_settings(
        TELEGRAM_BOT_TOKEN="t",
        TELEGRAM_CHAT_ID="1",
        GIGACHAT_MODEL="GigaChat-3-Ultra",
    )
    @mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_notify_sends_telegram(self, send_mock):
        game = chess.models.SpecialGame.objects.create(
            title="Q",
            slug="q-game",
            lichess_id="QuotaGame1",
            opponent="x",
            result="win",
            platform="lichess",
            time_control="blitz",
            ready_to_publish=True,
        )
        request = RequestFactory().post("/api/staff/chess/games/import")
        request.user = self.user
        chess.description_quota.notify_ai_description_enqueued(
            request,
            game,
            quotas={"hour": 3, "day": 7},
        )
        send_mock.assert_called_once()
        body = send_mock.call_args.args[0]
        self.assertIn("AI описание", body)
        self.assertIn("quota_staff", body)
        self.assertIn("QuotaGame1", body)
        self.assertIn("израсходовано", body)
        self.assertIn("час 3/10", body)
        self.assertIn("сутки 7/25", body)

    def test_notify_uses_reserved_quota_values(self):
        game = chess.models.SpecialGame.objects.create(
            title="Q2",
            slug="q-game-2",
            lichess_id="QuotaGame2",
            opponent="x",
            result="win",
            platform="lichess",
            time_control="blitz",
            ready_to_publish=True,
        )
        request = RequestFactory().post("/api/staff/chess/games/import")
        request.user = self.user
        first = chess.description_quota.reserve_ai_description_quota(self.user)
        second = chess.description_quota.reserve_ai_description_quota(
            self.user,
        )
        with mock.patch(
            "core.telegram_notify.schedule_telegram_message",
        ) as send_mock:
            chess.description_quota.notify_ai_description_enqueued(
                request,
                game,
                quotas=second,
            )

        self.assertEqual(first["hour"], 1)
        self.assertEqual(second["hour"], 2)
        body = send_mock.call_args.args[0]
        self.assertIn("час 2/10", body)
        self.assertIn("сутки 2/25", body)

    @override_settings(TELEGRAM_BOT_TOKEN="t", TELEGRAM_CHAT_ID="1")
    @mock.patch("core.telegram_notify.schedule_telegram_message")
    def test_notify_failed_sends_telegram(self, send_mock):
        game = chess.models.SpecialGame.objects.create(
            title="Q",
            slug="q-fail-game",
            lichess_id="FailGame1",
            opponent="x",
            result="win",
            platform="lichess",
            time_control="blitz",
            ready_to_publish=True,
        )
        chess.description_quota.notify_ai_description_failed(
            game,
            "AI API недоступен после повторов (сеть/квота).",
        )
        send_mock.assert_called_once()
        body = send_mock.call_args.args[0]
        self.assertIn("не сгенерировалось", body)
        self.assertIn("FailGame1", body)
        self.assertIn("сеть/квота", body)


class SmokeDescriptionAiCommandTests(TestCase):
    def test_running_tests_clears_live_secrets(self):
        from django.conf import settings

        self.assertTrue(settings.RUNNING_TESTS)
        self.assertEqual(settings.TELEGRAM_BOT_TOKEN, "")
        self.assertEqual(settings.TELEGRAM_CHAT_ID, "")
        self.assertEqual(settings.GIGACHAT_CREDENTIALS, "")

    @override_settings(DEBUG=False)
    def test_blocked_when_not_debug(self):
        with self.assertRaises(CommandError) as ctx:
            call_command("smoke_description_ai", stdout=StringIO())

        self.assertIn("DEBUG", str(ctx.exception))
