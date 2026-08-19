__all__ = [
    "DescriptionAIPromptTests",
    "DescriptionAIClientTests",
    "GigachatSberApiTests",
    "GenerateGameDescriptionTaskTests",
    "ImportGenerateDescriptionTests",
    "RetryFailedDescriptionsCommandTests",
]

import io
import json
import ssl
from unittest import mock
import urllib.error

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import override_settings, TestCase
from django.urls import reverse

import chess.description_ai
import chess.lichess_import
import chess.models
import chess.tasks
import core.test_utils

_TEST_AUTH_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]

SAMPLE_PGN = """[Event "Rated blitz game"]
[Site "https://lichess.org/AbCdEfGh"]
[Date "2026.02.22"]
[White "serge2k7"]
[Black "andari_061221"]
[Result "1-0"]
[WhiteElo "1833"]
[BlackElo "1826"]
[WhiteRatingDiff "+6"]
[BlackRatingDiff "-6"]
[Opening "French Defense"]
[UTCDate "2026.02.22"]

1. e4 e6 2. d4 d5 3. Nd2 c5 1-0
"""

SBER_OAUTH_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
GIGACHAT_CHAT_URL = "https://api.giga.chat/v1/chat/completions"


def _mock_json_response(payload):
    response = mock.MagicMock()
    if isinstance(payload, (bytes, bytearray)):
        body = bytes(payload)
    else:
        body = json.dumps(payload).encode("utf-8")

    response.read.return_value = body
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    return response


def _http_error(url, status, payload=None):
    raw = b""
    if payload is not None:
        raw = json.dumps(payload).encode("utf-8")

    return urllib.error.HTTPError(
        url,
        status,
        "error",
        hdrs=None,
        fp=io.BytesIO(raw) if raw else None,
    )


def _oauth_ok(token="tok", expires_at=9_999_999_999_999):
    return _mock_json_response(
        {"access_token": token, "expires_at": expires_at},
    )


def _chat_ok(text="Текст от GigaChat."):
    return _mock_json_response(
        {"choices": [{"message": {"content": text}}]},
    )


def _make_game(**overrides):
    defaults = {
        "title": "French crush",
        "slug": "french-crush",
        "lichess_id": "AbCdEfGh",
        "opponent": "andari_061221",
        "result": "win",
        "platform": "lichess",
        "time_control": "blitz",
        "opening": "French Defense",
        "moves": 3,
        "my_rating": 1833,
        "opponent_rating": 1826,
        "rating_delta": 6,
        "pgn": SAMPLE_PGN,
        "ready_to_publish": True,
    }
    defaults.update(overrides)
    return chess.models.SpecialGame.objects.create(**defaults)


class DescriptionAIPromptTests(TestCase):
    def test_prompt_includes_seed_and_pgn(self):
        game = _make_game()
        prompt = chess.description_ai.build_description_prompt(
            game,
            seed="Красивый удар на e5",
        )
        self.assertIn("Красивый удар на e5", prompt)
        self.assertIn("1. e4 e6", prompt)
        self.assertIn("Не придумывай жертвы", prompt)
        self.assertIn("Ничего не выдумывай", prompt)
        self.assertIn("Заметки автора:", prompt)
        self.assertNotIn("Факты:", prompt)
        self.assertNotIn("Мой рейтинг", prompt)

    def test_prompt_without_seed_has_rules_and_pgn(self):
        game = _make_game()
        prompt = chess.description_ai.build_description_prompt(game, seed="")
        self.assertIn("Не придумывай жертвы", prompt)
        self.assertIn("1. e4 e6", prompt)
        self.assertNotIn("Заметки автора:", prompt)


@override_settings(
    DESCRIPTION_AI_PROVIDER="gigachat",
    GIGACHAT_CREDENTIALS="test-gigachat",
    GIGACHAT_SCOPE="GIGACHAT_API_PERS",
    GIGACHAT_MODEL="GigaChat-3-Ultra",
    GIGACHAT_VERIFY_SSL=True,
)
class DescriptionAIClientTests(TestCase):
    def setUp(self):
        chess.description_ai._clear_gigachat_token_cache()

    def test_missing_keys_raise(self):
        game = _make_game(slug="no-keys")
        with override_settings(GIGACHAT_CREDENTIALS=""):
            with self.assertRaises(chess.description_ai.DescriptionAIError):
                chess.description_ai.generate_description_text(game)

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_gigachat_success(self, urlopen_mock):
        oauth = mock.MagicMock()
        oauth.read.return_value = (
            '{"access_token":"tok","expires_at":9999999999999}'
        ).encode("utf-8")
        oauth.__enter__.return_value = oauth
        oauth.__exit__.return_value = False
        chat = mock.MagicMock()
        chat.read.return_value = (
            '{"choices":[{"message":{"content":"Текст от GigaChat."}}]}'
        ).encode("utf-8")
        chat.__enter__.return_value = chat
        chat.__exit__.return_value = False
        urlopen_mock.side_effect = [oauth, chat]

        game = _make_game(slug="gigachat-ok")
        text = chess.description_ai.generate_description_text(
            game,
            seed="hint",
        )
        self.assertEqual(text, "Текст от GigaChat.")
        oauth_req = urlopen_mock.call_args_list[0].args[0]
        chat_req = urlopen_mock.call_args_list[1].args[0]
        self.assertIn("oauth", oauth_req.full_url)
        self.assertIn("chat/completions", chat_req.full_url)
        user_payload = json.loads(chat_req.data.decode("utf-8"))
        user_text = user_payload["messages"][1]["content"]
        self.assertIn("hint", user_text)
        self.assertIn("1. e4 e6", user_text)
        self.assertIn("Не придумывай жертвы", user_text)
        self.assertNotIn("Мой рейтинг", user_text)


@override_settings(
    DESCRIPTION_AI_PROVIDER="gigachat",
    GIGACHAT_CREDENTIALS="test-gigachat",
    GIGACHAT_SCOPE="GIGACHAT_API_PERS",
    GIGACHAT_MODEL="GigaChat-3-Ultra",
    GIGACHAT_AUTH_URL=SBER_OAUTH_URL,
    GIGACHAT_API_URL=GIGACHAT_CHAT_URL,
    GIGACHAT_VERIFY_SSL=True,
)
class GigachatSberApiTests(TestCase):
    def setUp(self):
        chess.description_ai._clear_gigachat_token_cache()

    def _generate(self, **game_overrides):
        slug = game_overrides.pop("slug", "sber-game")
        game = _make_game(slug=slug, **game_overrides)
        return chess.description_ai.generate_description_text(game)

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_oauth_uses_sber_basic_auth(self, urlopen_mock):
        urlopen_mock.side_effect = [_oauth_ok(), _chat_ok()]
        self._generate(slug="sber-oauth")

        oauth_req = urlopen_mock.call_args_list[0].args[0]
        self.assertEqual(oauth_req.full_url, SBER_OAUTH_URL)
        self.assertEqual(oauth_req.get_method(), "POST")
        self.assertEqual(
            oauth_req.get_header("Authorization"),
            "Basic test-gigachat",
        )
        self.assertTrue(oauth_req.get_header("Rquid"))
        self.assertIn(b"scope=GIGACHAT_API_PERS", oauth_req.data)

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_chat_uses_bearer_token_and_model(self, urlopen_mock):
        urlopen_mock.side_effect = [_oauth_ok("sber-tok"), _chat_ok()]
        self._generate(slug="sber-chat")

        chat_req = urlopen_mock.call_args_list[1].args[0]
        self.assertEqual(chat_req.full_url, GIGACHAT_CHAT_URL)
        self.assertEqual(
            chat_req.get_header("Authorization"),
            "Bearer sber-tok",
        )
        payload = json.loads(chat_req.data.decode("utf-8"))
        self.assertEqual(payload["model"], "GigaChat-3-Ultra")
        self.assertEqual(payload["messages"][0]["role"], "system")

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_access_token_is_cached(self, urlopen_mock):
        urlopen_mock.side_effect = [
            _oauth_ok("cached"),
            _chat_ok("one"),
            _chat_ok("two"),
        ]
        game = _make_game(slug="sber-cache")
        chess.description_ai.generate_description_text(game)
        chess.description_ai.generate_description_text(game)

        self.assertEqual(urlopen_mock.call_count, 3)
        self.assertIn("oauth", urlopen_mock.call_args_list[0].args[0].full_url)
        self.assertIn(
            "chat/completions",
            urlopen_mock.call_args_list[1].args[0].full_url,
        )
        self.assertIn(
            "chat/completions",
            urlopen_mock.call_args_list[2].args[0].full_url,
        )

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_expired_token_is_refetched(self, urlopen_mock):
        urlopen_mock.side_effect = [
            _oauth_ok("old", expires_at=1),
            _chat_ok("first"),
            _oauth_ok("new"),
            _chat_ok("second"),
        ]
        game = _make_game(slug="sber-expired")
        chess.description_ai.generate_description_text(game)
        chess.description_ai.generate_description_text(game)

        self.assertEqual(urlopen_mock.call_count, 4)
        oauth_urls = [
            call.args[0].full_url
            for call in urlopen_mock.call_args_list
            if "oauth" in call.args[0].full_url
        ]
        self.assertEqual(len(oauth_urls), 2)

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_empty_access_token_raises(self, urlopen_mock):
        urlopen_mock.return_value = _oauth_ok("")
        with self.assertRaises(chess.description_ai.DescriptionAIError) as ctx:
            self._generate(slug="sber-empty-token")

        self.assertIn("access_token", str(ctx.exception))

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_invalid_expires_at_still_caches_token(self, urlopen_mock):
        urlopen_mock.side_effect = [
            _oauth_ok("tok", expires_at="not-a-number"),
            _chat_ok(),
            _chat_ok(),
        ]
        game = _make_game(slug="sber-expires")
        chess.description_ai.generate_description_text(game)
        chess.description_ai.generate_description_text(game)
        self.assertEqual(urlopen_mock.call_count, 3)

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_oauth_http_429_is_retryable(self, urlopen_mock):
        urlopen_mock.side_effect = _http_error(
            SBER_OAUTH_URL,
            429,
            {"error": {"message": "too many tokens"}},
        )
        with self.assertRaises(
            chess.description_ai.DescriptionAIRetryableError,
        ) as ctx:
            self._generate(slug="sber-oauth-429")

        self.assertIn("HTTP 429", str(ctx.exception))
        self.assertIn("too many tokens", str(ctx.exception))

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_oauth_http_401_is_not_retryable(self, urlopen_mock):
        urlopen_mock.side_effect = _http_error(SBER_OAUTH_URL, 401)
        with self.assertRaises(chess.description_ai.DescriptionAIError) as ctx:
            self._generate(slug="sber-oauth-401")

        self.assertNotIsInstance(
            ctx.exception,
            chess.description_ai.DescriptionAIRetryableError,
        )
        self.assertIn("HTTP 401", str(ctx.exception))

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_oauth_ssl_error_is_retryable(self, urlopen_mock):
        urlopen_mock.side_effect = ssl.SSLError("certificate verify failed")
        with self.assertRaises(
            chess.description_ai.DescriptionAIRetryableError,
        ) as ctx:
            self._generate(slug="sber-oauth-ssl")

        self.assertIn("SSL", str(ctx.exception))

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_oauth_network_error_is_retryable(self, urlopen_mock):
        urlopen_mock.side_effect = urllib.error.URLError("no route")
        with self.assertRaises(
            chess.description_ai.DescriptionAIRetryableError,
        ) as ctx:
            self._generate(slug="sber-oauth-net")

        self.assertIn("сеть", str(ctx.exception).lower())

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_chat_http_429_is_retryable(self, urlopen_mock):
        urlopen_mock.side_effect = [
            _oauth_ok(),
            _http_error(GIGACHAT_CHAT_URL, 429),
        ]
        with self.assertRaises(
            chess.description_ai.DescriptionAIRetryableError,
        ):
            self._generate(slug="sber-chat-429")

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_chat_http_400_includes_error_message(self, urlopen_mock):
        urlopen_mock.side_effect = [
            _oauth_ok(),
            _http_error(
                GIGACHAT_CHAT_URL,
                400,
                {"message": "unknown model"},
            ),
        ]
        with self.assertRaises(chess.description_ai.DescriptionAIError) as ctx:
            self._generate(slug="sber-chat-400")

        self.assertNotIsInstance(
            ctx.exception,
            chess.description_ai.DescriptionAIRetryableError,
        )
        self.assertIn("unknown model", str(ctx.exception))

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_chat_401_refreshes_token_once(self, urlopen_mock):
        urlopen_mock.side_effect = [
            _oauth_ok("stale"),
            _http_error(GIGACHAT_CHAT_URL, 401),
            _oauth_ok("fresh"),
            _chat_ok("после refresh"),
        ]
        text = self._generate(slug="sber-401-refresh")
        self.assertEqual(text, "после refresh")
        self.assertEqual(urlopen_mock.call_count, 4)
        retry_chat = urlopen_mock.call_args_list[3].args[0]
        self.assertEqual(
            retry_chat.get_header("Authorization"),
            "Bearer fresh",
        )

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_empty_choices_raise(self, urlopen_mock):
        urlopen_mock.side_effect = [
            _oauth_ok(),
            _mock_json_response({"choices": []}),
        ]
        with self.assertRaises(chess.description_ai.DescriptionAIError) as ctx:
            self._generate(slug="sber-empty-choices")

        self.assertIn("Пустой ответ", str(ctx.exception))

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_markdown_fences_are_stripped(self, urlopen_mock):
        urlopen_mock.side_effect = [
            _oauth_ok(),
            _chat_ok("```\nКороткий текст.\n```"),
        ]
        text = self._generate(slug="sber-fences")
        self.assertEqual(text, "Короткий текст.")

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_missing_pgn_uses_placeholder(self, urlopen_mock):
        urlopen_mock.side_effect = [_oauth_ok(), _chat_ok()]
        self._generate(slug="sber-no-pgn", pgn="", lichess_id="NoPgnGame1")
        chat_req = urlopen_mock.call_args_list[1].args[0]
        payload = json.loads(chat_req.data.decode("utf-8"))
        self.assertIn("PGN отсутствует", payload["messages"][1]["content"])

    @mock.patch("chess.description_ai.urllib.request.urlopen")
    def test_verify_ssl_false_disables_checks(self, urlopen_mock):
        urlopen_mock.side_effect = [_oauth_ok(), _chat_ok()]
        with override_settings(GIGACHAT_VERIFY_SSL=False):
            self._generate(slug="sber-ssl-off")

        context = urlopen_mock.call_args_list[0].kwargs["context"]
        self.assertEqual(context.verify_mode, ssl.CERT_NONE)
        self.assertFalse(context.check_hostname)

    def test_verify_ssl_true_requires_certs(self):
        context = chess.description_ai._ssl_context(True)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)

    def test_packaged_mincifry_certs_are_loaded(self):
        files = chess.description_ai._extra_ca_files()
        names = {path.name for path in files}
        self.assertIn("russian_trusted_root_ca.crt", names)
        self.assertIn("russian_trusted_sub_ca.crt", names)


@override_settings(
    CELERY_TASK_ALWAYS_EAGER=True,
    CELERY_TASK_EAGER_PROPAGATES=True,
)
class GenerateGameDescriptionTaskTests(TestCase):
    @mock.patch(
        "chess.description_ai.generate_description_text",
        return_value="Сгенерированное описание партии.",
    )
    def test_task_writes_description(self, _gen):
        game = _make_game(
            slug="task-ok",
            description="",
            description_status=(
                chess.models.SpecialGame.DescriptionStatus.PENDING
            ),
        )
        chess.tasks.generate_game_description(game.pk)
        game.refresh_from_db()
        self.assertEqual(game.description, "Сгенерированное описание партии.")
        self.assertEqual(
            game.description_status,
            chess.models.SpecialGame.DescriptionStatus.DONE,
        )
        self.assertEqual(game.description_error, "")
        _gen.assert_called_once()
        self.assertEqual(_gen.call_args.kwargs.get("seed"), "")

    def test_task_skips_when_description_already_set(self):
        game = _make_game(
            slug="task-skip-filled",
            description="Красивый удар",
            description_status=(
                chess.models.SpecialGame.DescriptionStatus.PENDING
            ),
        )
        with mock.patch(
            "chess.description_ai.generate_description_text",
            return_value="AI текст",
        ) as gen_mock:
            chess.tasks.generate_game_description(game.pk, seed="ignored-arg")

        gen_mock.assert_not_called()
        game.refresh_from_db()
        self.assertEqual(game.description, "Красивый удар")
        self.assertEqual(
            game.description_status,
            chess.models.SpecialGame.DescriptionStatus.DONE,
        )

    def test_task_stores_celery_result(self):
        self.assertFalse(chess.tasks.generate_game_description.ignore_result)

    @mock.patch(
        "chess.description_ai.generate_description_text",
        side_effect=chess.description_ai.DescriptionAIRetryableError("busy"),
    )
    @mock.patch("chess.description_quota.reserve_ai_description_quota")
    def test_retry_reserves_quota(self, reserve_mock, _gen):
        from celery.exceptions import Retry

        user = User.objects.create_user(
            username="retry_quota",
            password="pass12345",
            is_staff=True,
        )
        game = _make_game(
            slug="task-retry-quota",
            description_status=(
                chess.models.SpecialGame.DescriptionStatus.PENDING
            ),
        )
        with mock.patch.object(
            chess.tasks.generate_game_description,
            "retry",
            side_effect=Retry(),
        ) as retry_mock:
            with self.assertRaises(Retry):
                chess.tasks.generate_game_description(
                    game.pk,
                    quota_user_id=user.pk,
                )

        reserve_mock.assert_called_once()
        self.assertEqual(reserve_mock.call_args.args[0].pk, user.pk)
        retry_mock.assert_called_once()

    @mock.patch(
        "chess.description_ai.generate_description_text",
        side_effect=chess.description_ai.DescriptionAIRetryableError("busy"),
    )
    def test_retry_without_quota_user_still_retries(self, _gen):
        from celery.exceptions import Retry

        game = _make_game(
            slug="task-retry-no-user",
            description_status=(
                chess.models.SpecialGame.DescriptionStatus.PENDING
            ),
        )
        with mock.patch.object(
            chess.tasks.generate_game_description,
            "retry",
            side_effect=Retry(),
        ) as retry_mock:
            with self.assertRaises(Retry):
                chess.tasks.generate_game_description(game.pk)

        retry_mock.assert_called_once()

    @mock.patch("core.telegram_notify.schedule_telegram_message")
    @mock.patch(
        "chess.description_ai.generate_description_text",
        side_effect=chess.description_ai.DescriptionAIRetryableError("busy"),
    )
    @mock.patch(
        "chess.description_quota.reserve_ai_description_quota",
        side_effect=chess.description_quota.AiDescriptionQuotaExceeded(
            "Лимит AI-описаний: не больше 10 в час.",
        ),
    )
    def test_retry_stops_when_quota_exceeded(self, _reserve, _gen, send_mock):
        from celery.exceptions import Retry

        user = User.objects.create_user(
            username="retry_exhausted",
            password="pass12345",
            is_staff=True,
        )
        game = _make_game(
            slug="task-retry-exhausted",
            description_status=(
                chess.models.SpecialGame.DescriptionStatus.PENDING
            ),
        )
        with mock.patch.object(
            chess.tasks.generate_game_description,
            "retry",
            side_effect=Retry(),
        ) as retry_mock:
            chess.tasks.generate_game_description(
                game.pk,
                quota_user_id=user.pk,
            )

        retry_mock.assert_not_called()
        game.refresh_from_db()
        self.assertEqual(
            game.description_status,
            chess.models.SpecialGame.DescriptionStatus.FAILED,
        )
        self.assertIn("Лимит", game.description_error)
        send_mock.assert_called_once()

    @mock.patch("core.telegram_notify.schedule_telegram_message")
    @mock.patch(
        "chess.description_ai.generate_description_text",
        side_effect=chess.description_ai.DescriptionAIError("Нет ключа"),
    )
    def test_task_marks_failed(self, _gen, send_mock):
        game = _make_game(
            slug="task-fail",
            description_status=(
                chess.models.SpecialGame.DescriptionStatus.PENDING
            ),
        )
        chess.tasks.generate_game_description(game.pk)
        game.refresh_from_db()
        self.assertEqual(
            game.description_status,
            chess.models.SpecialGame.DescriptionStatus.FAILED,
        )
        self.assertIn("Нет ключа", game.description_error)
        send_mock.assert_called_once()
        self.assertIn("Нет ключа", send_mock.call_args.args[0])

    @mock.patch("core.telegram_notify.schedule_telegram_message")
    @mock.patch(
        "chess.description_ai.generate_description_text",
        side_effect=chess.description_ai.DescriptionAIRetryableError("busy"),
    )
    def test_retries_exhausted_sends_telegram(self, _gen, send_mock):
        game = _make_game(
            slug="task-retry-final",
            description_status=(
                chess.models.SpecialGame.DescriptionStatus.PENDING
            ),
        )
        with mock.patch.object(
            chess.tasks.generate_game_description,
            "max_retries",
            0,
        ):
            with mock.patch.object(
                chess.tasks.generate_game_description,
                "retry",
            ) as retry_mock:
                chess.tasks.generate_game_description(game.pk)

        retry_mock.assert_not_called()
        game.refresh_from_db()
        self.assertIn("после повторов", game.description_error)
        send_mock.assert_called_once()
        self.assertIn("после повторов", send_mock.call_args.args[0])


@override_settings(
    AUTHENTICATION_BACKENDS=_TEST_AUTH_BACKENDS,
    CELERY_TASK_ALWAYS_EAGER=True,
    CELERY_TASK_EAGER_PROPAGATES=True,
)
class ImportGenerateDescriptionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff_user = User.objects.create_user(
            username="ai_import_staff",
            password="pass12345",
            is_staff=True,
        )
        cls.url = reverse("api:staff-chess-game-import")

    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.description_ai.generate_description_text",
        return_value="AI текст из seed.",
    )
    def test_import_empty_description_runs_task(self, gen_mock, _pgn, _thumb):
        with self.captureOnCommitCallbacks(execute=True):
            game = chess.lichess_import.import_lichess_game(
                game_url="https://lichess.org/AbCdEfGh",
                title="AI game",
                description="",
            )

        game.refresh_from_db()
        self.assertEqual(game.description, "AI текст из seed.")
        self.assertEqual(
            game.description_status,
            chess.models.SpecialGame.DescriptionStatus.DONE,
        )
        gen_mock.assert_called_once()
        self.assertEqual(gen_mock.call_args.kwargs.get("seed"), "")

    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch("chess.tasks.generate_game_description.delay")
    def test_import_keeps_manual_description(self, delay_mock, _pgn, _thumb):
        with self.captureOnCommitCallbacks(execute=True):
            game = chess.lichess_import.import_lichess_game(
                game_url="https://lichess.org/AbCdEfGh",
                title="Manual only",
                description="Ручной текст",
                generate_description=True,
            )

        game.refresh_from_db()
        self.assertEqual(game.description, "Ручной текст")
        self.assertEqual(
            game.description_status,
            chess.models.SpecialGame.DescriptionStatus.NONE,
        )
        delay_mock.assert_not_called()

    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch("chess.tasks.generate_game_description.delay")
    def test_import_enqueues_without_seed_arg(self, delay_mock, _pgn, _thumb):
        with self.captureOnCommitCallbacks(execute=True):
            game = chess.lichess_import.import_lichess_game(
                game_url="https://lichess.org/AbCdEfGh",
                title="AI queued",
                description="",
                quota_user_id=self.staff_user.pk,
            )

        delay_mock.assert_called_once_with(
            game.pk,
            quota_user_id=self.staff_user.pk,
        )
        self.assertNotIn("seed", delay_mock.call_args.kwargs)

    @mock.patch("core.telegram_notify.schedule_telegram_message")
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.description_ai.generate_description_text",
        return_value="С API формы.",
    )
    def test_staff_api_generates_when_description_empty(
        self,
        _gen,
        _pgn,
        _thumb,
        send_mock,
    ):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                self.url,
                data={
                    "game_url": "https://lichess.org/AbCdEfGh",
                    "title": "API AI",
                },
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 201, response.content)
        payload = response.json()
        self.assertIn("description_status", payload["game"])
        game = chess.models.SpecialGame.objects.get(lichess_id="AbCdEfGh")
        self.assertEqual(game.description, "С API формы.")
        send_mock.assert_called_once()


class RetryFailedDescriptionsCommandTests(TestCase):
    @mock.patch("chess.tasks.generate_game_description.delay")
    def test_requeues_failed_games(self, delay_mock):
        game = _make_game(
            slug="retry-failed",
            description="",
            description_status=(
                chess.models.SpecialGame.DescriptionStatus.FAILED
            ),
            description_error="AI API недоступен",
        )
        with self.captureOnCommitCallbacks(execute=True):
            call_command("retry_failed_descriptions")

        delay_mock.assert_called_once()
        game.refresh_from_db()
        self.assertEqual(
            game.description_status,
            chess.models.SpecialGame.DescriptionStatus.PENDING,
        )
